# -*- coding: utf-8 -*-
"""Mad Games Tycoon 2 .sav load/save helpers (lenient JSON + game-compatible write)."""
from __future__ import annotations

import json
import math
import re
import shutil
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


CHAR_I_STRIDE = 19
CHAR_F_STRIDE = 24
CHAR_S_STRIDE = 1
CHAR_B_STRIDE = 1
CHAR_PERK_STRIDE = 40

# characters_F offsets within each employee block
F_MOTIVATION = 3
F_SKILLS = slice(4, 12)

# Game UI typically allows a small number of perks; too many may break loading/runtime.
SAFE_PERK_LIMIT = 8

# Indices used by「全员满能力+安全特质」：通用强正面，避开职业限定/涨薪过高项。
SAFE_POSITIVE_PERKS = (2, 3, 4, 5, 10, 13, 28, 29)

SKILL_NAMES_CH = [
    "游戏设计",
    "程序",
    "图形",
    "音乐音效",
    "市场支持",
    "游戏测试",
    "硬件工程",
    "研究",
]

@dataclass(frozen=True)
class PerkDef:
    name: str
    en: str
    negative: bool
    desc: str


# characters_perks 布尔数组索引（每名员工 CHAR_PERK_STRIDE=40，实际使用 0..29）
# 名称/说明对齐游戏中文 Text_CH；正负面按游戏 BadPerk 划分。
PERK_DEFS: list[PerkDef] = [
    PerkDef("首席执行官", "CEO", False, "您的人物不会失去工作效率。"),  # 0
    PerkDef("自带流量", "Star Designer", False, "会为自己所设计的游戏制造热度。"),  # 1
    PerkDef("永动机", "Inexhaustible", False, "员工不需要休息。"),  # 2
    PerkDef("业界大牛", "Error-Free", False, "永远不会写出 bug。"),  # 3
    PerkDef("忠心耿耿", "Loyal", False, "永远不会辞职。"),  # 4
    PerkDef("学霸", "Talented", False, "员工学习更快。"),  # 5
    PerkDef("运气好", "Lucky", False, "关键性工作成果出现的频率明显增加。"),  # 6
    PerkDef("飞毛腿", "Sporty", False, "拥有较高的移动速度。"),  # 7
    PerkDef("爱干净", "Orderly", False, "不会制造污垢和垃圾。"),  # 8
    PerkDef(
        "喜欢大自然",
        "Nature Lover",
        False,
        "会在工作环境附近种植植物；给植物浇水时，工作效率会增加。",
    ),  # 9
    PerkDef("医学奇迹", "Medical Miracle", False, "免疫力强的员工永远不会生病。"),  # 10
    PerkDef("纯阳体质", "Inuit", False, "从不怕冷。"),  # 11
    PerkDef("谦虚", "Modest", False, "不需要优质的办公设备。"),  # 12
    PerkDef("坚韧不拔", "Iron Bladder", False, "这些员工可以不上卫生间。"),  # 13
    PerkDef("领导型", "Leadership", False, "担任首席开发人员将获得额外奖励。"),  # 14
    PerkDef("全能型", "All-Rounder", False, "其他能力的上限提高。"),  # 15
    PerkDef("乱七八糟", "Messy", False, "这些员工不会对工作环境感到不满意。"),  # 16
    PerkDef("瘦子", "Philanthropist", False, "这些员工不会抱怨办公室拥挤。"),  # 17
    PerkDef("贪婪", "Greedy", True, "对工资不满意，要求大幅提高工资。"),  # 18
    PerkDef("免疫力低", "Immunocompromised", True, "生病的频率提高。"),  # 19
    PerkDef("讨厌压力", "Stress-Averse", True, "无法承受高强度压力。"),  # 20
    PerkDef(
        "注意力不集中",
        "Unfocused",
        True,
        "经常性犯错，开发出现 BUG 的频率提高。",
    ),  # 21
    PerkDef("学渣", "Untalented", True, "在开发或者培训时进步较慢。"),  # 22
    PerkDef("像素画师", "Pixel Artist", False, "开发复古游戏时会产生更多图形点数。"),  # 23
    PerkDef("移植专家", "Porting Specialist", False, "进行移植工作时，会产生更高的技术点数。"),  # 24
    PerkDef(
        "奇思妙想",
        "Imaginative",
        False,
        "开发续作时会注入大量创意，产生更多点数。",
    ),  # 25
    PerkDef("引擎专家", "Engine Expert", False, "开发引擎时得心应手。"),  # 26
    PerkDef("时运不济", "Unlucky", True, "不会有重大工作成果。"),  # 27
    PerkDef("兢兢业业", "Workaholic", False, "能够快速完成合同。"),  # 28
    PerkDef("事半功倍", "Efficient", False, "进行各式工作时速度都有所提高。"),  # 29
]

PERK_NAMES_CH = [p.name for p in PERK_DEFS]
PERK_NEGATIVE_INDICES = frozenset(i for i, p in enumerate(PERK_DEFS) if p.negative)
PERK_POSITIVE_INDICES = frozenset(
    i for i in range(len(PERK_DEFS)) if i not in PERK_NEGATIVE_INDICES
)


def perk_label(index: int) -> str:
    """Display label for perk checkbox."""
    if 0 <= index < len(PERK_DEFS):
        p = PERK_DEFS[index]
        tag = "负面" if p.negative else "正面"
        return f"{index}:{p.name}（{tag}）"
    return f"{index}:未使用"


def perk_tooltip(index: int) -> str:
    """Hover text for perk checkbox."""
    if 0 <= index < len(PERK_DEFS):
        p = PERK_DEFS[index]
        tag = "负面" if p.negative else "正面"
        return f"{p.name}（{tag}）\n{p.desc}"
    return f"{index}:未使用"


def fix_invalid_json_escapes(text: str) -> str:
    """Game localization sometimes writes invalid \\X escapes (e.g. curly quotes)."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            nxt = text[i + 1]
            if nxt in '"\\/bfnrt':
                out.append(ch)
                out.append(nxt)
                i += 2
                continue
            if (
                nxt == "u"
                and i + 5 < n
                and all(c in "0123456789abcdefABCDEF" for c in text[i + 2 : i + 6])
            ):
                out.append(text[i : i + 6])
                i += 6
                continue
            out.append(nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _normalize_for_dump(obj: Any) -> Any:
    """Make numbers serialize like the game (whole Single values without .0)."""
    if isinstance(obj, dict):
        return {k: _normalize_for_dump(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_normalize_for_dump(v) for v in obj]
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return obj
        # Keep true fractional floats; emit ints for whole numbers so JSON has `100` not `100.0`
        if abs(obj - round(obj)) < 1e-6 and abs(obj) < 2**53:
            return int(round(obj))
        return obj
    if isinstance(obj, bool) or obj is None:
        return obj
    if isinstance(obj, (int, str)):
        return obj
    return obj


def dumps_mgt2(obj: Any) -> str:
    """Compact JSON close to game style: no spaces, keep unicode, escape solidus."""
    text = json.dumps(
        _normalize_for_dump(obj),
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    # Game / Newtonsoft commonly escapes '/' as '\/'
    return text.replace("/", "\\/")


def _find_matching_brace(text: str, open_idx: int) -> int:
    """open_idx points at '{'; return index of matching '}' accounting for strings."""
    assert text[open_idx] == "{"
    depth = 0
    i = open_idx
    n = len(text)
    in_str = False
    escape = False
    while i < n:
        ch = text[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    raise ValueError("Unbalanced braces while patching save JSON")


def _replace_top_level_key(raw: str, key: str, new_obj: Any) -> str:
    """Replace `"key":{...}` object in compact save text with newly dumped object."""
    token = f'"{key}":'
    start = raw.find(token)
    if start < 0:
        raise KeyError(f"Key not found in raw save text: {key}")
    value_start = start + len(token)
    # Skip whitespace (usually none)
    while value_start < len(raw) and raw[value_start] in " \t\r\n":
        value_start += 1
    if value_start >= len(raw) or raw[value_start] != "{":
        raise ValueError(f"Expected object for key {key}")
    value_end = _find_matching_brace(raw, value_start)
    dumped = dumps_mgt2(new_obj)
    return raw[:value_start] + dumped + raw[value_end + 1 :]


@dataclass
class SaveFile:
    path: Path | None
    data: dict[str, Any]
    raw: str
    _baseline: dict[str, Any] = field(repr=False)

    @classmethod
    def load(cls, path: str | Path) -> "SaveFile":
        path = Path(path)
        raw = path.read_text(encoding="utf-8")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = json.loads(fix_invalid_json_escapes(raw))
        return cls(path=path, data=data, raw=raw, _baseline=deepcopy(data))

    def changed_keys(self) -> list[str]:
        keys = []
        for k, v in self.data.items():
            if k not in self._baseline or self._baseline[k] != v:
                keys.append(k)
        for k in self._baseline:
            if k not in self.data:
                keys.append(k)
        return keys

    def dumps_patched(self) -> str:
        """
        Patch only modified top-level keys into the original raw text.
        Preserves game quirks (invalid escapes, original float formatting, etc.).
        """
        text = self.raw
        changed = self.changed_keys()
        if not changed:
            return text
        # Replace from the end so earlier indices stay valid — keys may appear once.
        # Safer: sequential replace; each replace returns new string, search again.
        for key in changed:
            if key not in self.data:
                continue
            text = _replace_top_level_key(text, key, self.data[key])
        return text

    def save(self, path: str | Path | None = None, backup: bool = True) -> Path | None:
        path = Path(path) if path else self.path
        if path is None:
            raise ValueError("No path to save")
        backup_path = None
        if backup and path.exists():
            backup_path = path.with_suffix(path.suffix + ".bak")
            # If previous bak exists, keep a second copy once
            shutil.copy2(path, backup_path)
        text = self.dumps_patched()
        path.write_text(text, encoding="utf-8", newline="\n")
        self.path = path
        self.raw = text
        self._baseline = deepcopy(self.data)
        return backup_path


def load_save(path: str | Path) -> dict[str, Any]:
    """Backward-compatible helper — prefer SaveFile.load for saving."""
    return SaveFile.load(path).data


def save_save(
    path: str | Path,
    data: dict[str, Any],
    backup: bool = True,
    source_raw: str | None = None,
) -> Path | None:
    """
    Save data to path.
    If source_raw is provided, patch only changed keys into that raw text.
    Otherwise dump a full game-compatible JSON (may differ from original quirks).
    """
    path = Path(path)
    if source_raw is not None:
        # Rebuild baseline from raw for change detection
        try:
            baseline = json.loads(source_raw)
        except json.JSONDecodeError:
            baseline = json.loads(fix_invalid_json_escapes(source_raw))
        doc = SaveFile(path=path, data=data, raw=source_raw, _baseline=baseline)
        return doc.save(path, backup=backup)

    backup_path = None
    if backup and path.exists():
        backup_path = path.with_suffix(path.suffix + ".bak")
        shutil.copy2(path, backup_path)
    path.write_text(dumps_mgt2(data), encoding="utf-8", newline="\n")
    return backup_path


def arr(data: dict[str, Any], key: str) -> list[Any]:
    return data[key]["value"]


def set_all_bool(data: dict[str, Any], key: str, value: bool = True) -> int:
    if key not in data:
        return 0
    vals = arr(data, key)
    n = 0
    for i in range(len(vals)):
        if vals[i] != value:
            vals[i] = value
            n += 1
    return n


def set_all_number(data: dict[str, Any], key: str, value: float | int) -> int:
    if key not in data:
        return 0
    vals = arr(data, key)
    n = 0
    for i in range(len(vals)):
        if vals[i] != value:
            vals[i] = value
            n += 1
    return n


@dataclass
class Employee:
    index: int
    name: str
    motivation: float
    skills: list[float]
    perks: list[bool]


def employee_count(data: dict[str, Any]) -> int:
    raw = data.get("anzCharacter", {}).get("value", 0)
    if isinstance(raw, dict):
        raw = raw.get("value", 0)
    try:
        return int(raw)
    except Exception:
        f = arr(data, "characters_F")
        return len(f) // CHAR_F_STRIDE if f else 0


def list_employees(data: dict[str, Any]) -> list[Employee]:
    n = employee_count(data)
    f = arr(data, "characters_F")
    s = arr(data, "characters_S")
    p = arr(data, "characters_perks")
    out: list[Employee] = []
    for i in range(n):
        fb = i * CHAR_F_STRIDE
        sb = i * CHAR_S_STRIDE
        pb = i * CHAR_PERK_STRIDE
        name = s[sb] if sb < len(s) and s[sb] is not None else f"员工{i}"
        skills = list(f[fb + F_SKILLS.start : fb + F_SKILLS.stop])
        while len(skills) < 8:
            skills.append(0.0)
        perks = list(p[pb : pb + CHAR_PERK_STRIDE])
        while len(perks) < CHAR_PERK_STRIDE:
            perks.append(False)
        motivation = float(f[fb + F_MOTIVATION]) if fb + F_MOTIVATION < len(f) else 0.0
        out.append(
            Employee(
                index=i,
                name=str(name),
                motivation=motivation,
                skills=skills,
                perks=perks,
            )
        )
    return out


def _as_game_float(value: float) -> float | int:
    v = float(value)
    if abs(v - round(v)) < 1e-6 and abs(v) < 2**53:
        return int(round(v))
    return v


def write_employee(data: dict[str, Any], emp: Employee) -> None:
    i = emp.index
    f = arr(data, "characters_F")
    s = arr(data, "characters_S")
    p = arr(data, "characters_perks")
    fb = i * CHAR_F_STRIDE
    sb = i * CHAR_S_STRIDE
    pb = i * CHAR_PERK_STRIDE
    if sb < len(s):
        s[sb] = emp.name
    if fb + F_MOTIVATION < len(f):
        f[fb + F_MOTIVATION] = _as_game_float(emp.motivation)
    for j, val in enumerate(emp.skills[:8]):
        idx = fb + F_SKILLS.start + j
        if idx < len(f):
            f[idx] = _as_game_float(val)
    for j, val in enumerate(emp.perks[:CHAR_PERK_STRIDE]):
        idx = pb + j
        if idx < len(p):
            p[idx] = bool(val)


def clamp_employee_perks(emp: Employee, limit: int = SAFE_PERK_LIMIT) -> Employee:
    """Keep at most `limit` true perks (preserve earlier indices)."""
    true_idx = [i for i, v in enumerate(emp.perks) if v]
    if len(true_idx) <= limit:
        return emp
    keep = set(true_idx[:limit])
    emp.perks = [i in keep for i in range(len(emp.perks))]
    return emp


def max_all_employees(
    data: dict[str, Any],
    skill_value: float = 99.9,
    motivation: float = 100.0,
    all_perks: bool = False,
) -> int:
    emps = list_employees(data)
    for emp in emps:
        emp.motivation = motivation
        emp.skills = [skill_value] * 8
        if all_perks:
            # Enable a safe positive set rather than all flags (can break the game).
            new_perks = [False] * CHAR_PERK_STRIDE
            for idx in SAFE_POSITIVE_PERKS:
                if idx < len(new_perks):
                    new_perks[idx] = True
            # Preserve existing CEO bit
            if emp.perks and emp.perks[0]:
                new_perks[0] = True
            emp.perks = new_perks
        write_employee(data, emp)
    return len(emps)


def get_money(data: dict[str, Any]) -> int:
    return int(arr(data, "globals_long")[0])


def set_money(data: dict[str, Any], value: int) -> None:
    arr(data, "globals_long")[0] = int(value)


def get_date(data: dict[str, Any]) -> tuple[int, int, int]:
    """Return (year, month, week). Week is the in-game week-of-month, usually 1-4."""
    gi = arr(data, "globals_int")
    return int(gi[3]), int(gi[4]), int(gi[5])


def set_date(
    data: dict[str, Any],
    year: int,
    month: int,
    week: int | None = None,
) -> None:
    """Set year/month. Week is ignored on purpose — changing it can break saves."""
    gi = arr(data, "globals_int")
    gi[3] = int(year)
    gi[4] = max(1, min(12, int(month)))
    _ = week  # kept only for API compatibility; do not write globals_int[5]


def get_year_month(data: dict[str, Any]) -> tuple[int, int]:
    y, m, _ = get_date(data)
    return y, m


def set_year_month(data: dict[str, Any], year: int, month: int) -> None:
    set_date(data, year, month)


def get_company_name(data: dict[str, Any]) -> str:
    vals = arr(data, "globals_string")
    return "" if not vals or vals[0] is None else str(vals[0])


def set_company_name(data: dict[str, Any], name: str) -> None:
    arr(data, "globals_string")[0] = name


def get_studio_points(data: dict[str, Any]) -> int:
    return int(arr(data, "globals_int")[8])


def set_studio_points(data: dict[str, Any], value: int) -> None:
    arr(data, "globals_int")[8] = int(value)


def genre_rows(data: dict[str, Any]) -> list[tuple[str, int, bool]]:
    names = arr(data, "genres_NAME_CH")
    fans = arr(data, "genres_FANS")
    unlock = arr(data, "genres_UNLOCK")
    rows = []
    for i, name in enumerate(names):
        rows.append((str(name), int(fans[i]), bool(unlock[i])))
    return rows


# --- historical / studio games ---
GAME_S_STRIDE = 4
GAME_I_STRIDE = 136
GAME_F_STRIDE = 52
GAME_L_STRIDE = 64
# games_B type flags (observed):
#   2=新作  3=续作  5=DLC/附加内容  21=独立DLC  (都没有则多为衍生作)
GAME_B_STRIDE = 141
GAME_TYPE_BOOL = {
    "new": 2,
    "sequel": 3,
    "addon": 5,
    "standalone_addon": 21,
}
GAME_TYPE_LABELS = {
    "new": "新作",
    "sequel": "续作",
    "spinoff": "衍生作",
    "addon": "DLC",
    "standalone_addon": "独立DLC",
    "unknown": "未知",
}
# games_S: [0]=title, [1]=description(beschreibung), [2]=ipName, [3]=parent/IP name
# games_I: [0]=uid, [1]=publisher id, [3:8]=scores, [13]=year, [14]=month,
#          [20]=maingenre, [21]=subgenre, [22]=mainTheme, [23]=subTheme
# games_B: [1]=inDevelopment, [13]=isOnMarket
# games_L: [16]=parent game uid (addons / sequels / spin-offs)
PLAYER_PUBLISHER_FALLBACK = 100000
GAME_I_REVIEW_GAMEPLAY = 3
GAME_I_REVIEW_GRAFIK = 4
GAME_I_REVIEW_SOUND = 5
GAME_I_REVIEW_STEUERUNG = 6
GAME_I_REVIEW_TOTAL = 7
GAME_I_MAINGENRE = 20
GAME_I_SUBGENRE = 21
GAME_I_MAIN_THEME = 22
GAME_I_SUB_THEME = 23
GAME_B_IN_DEVELOPMENT = 1
GAME_B_IS_ON_MARKET = 13
GAME_REVIEW_LABELS = ("玩法", "画面", "声音", "操控", "总分")
GAME_STATUS_LABELS = {
    "dev": "开发",
    "market": "发售",
    "off": "下架",
}


@dataclass
class StudioGame:
    index: int
    name: str
    description: str
    parent: str
    parent_index: int | None
    game_type: str
    type_label: str
    year: int
    month: int
    scores: list[int]
    uid: int
    publisher_id: int = 0
    publisher_name: str = ""
    is_player: bool = False
    genre_id: int = -1
    subgenre_id: int = -1
    theme_id: int = -1
    subtheme_id: int = -1
    genre_name: str = ""
    subgenre_name: str = ""
    theme_name: str = ""
    subtheme_name: str = ""
    in_development: bool = False
    on_market: bool = False
    status: str = "off"
    status_label: str = "下架"


PUBLISHER_S_STRIDE = 8
PUBLISHER_I_STRIDE = 61

_THEME_NAME_CACHE: list[str] | None = None
_THEME_TAG_RE = re.compile(r"\s*<[^>]*>")


def game_count(data: dict[str, Any]) -> int:
    raw = data.get("anzGames", {}).get("value", 0)
    try:
        return int(raw)
    except Exception:
        return 0


def player_publisher_id(data: dict[str, Any]) -> int:
    gi = arr(data, "globals_int")
    if len(gi) > 49 and int(gi[49]) > 0:
        return int(gi[49])
    return PLAYER_PUBLISHER_FALLBACK


def publisher_count(data: dict[str, Any]) -> int:
    raw = data.get("anzPublisher", {}).get("value", 0)
    try:
        return int(raw)
    except Exception:
        return 0


def build_publisher_names(data: dict[str, Any]) -> dict[int, str]:
    """Map publisher id -> display name from publisher_I / publisher_S."""
    if "publisher_I" not in data or "publisher_S" not in data:
        return {}
    n = publisher_count(data)
    if n <= 0:
        return {}
    iarr = arr(data, "publisher_I")
    s = arr(data, "publisher_S")
    si = max(1, len(s) // n)
    ii = max(1, len(iarr) // n)
    out: dict[int, str] = {}
    for idx in range(n):
        ib = idx * ii
        sb = idx * si
        if ib >= len(iarr) or sb >= len(s):
            break
        pid = int(iarr[ib])
        name = "" if s[sb] is None else str(s[sb]).replace("\r", "").strip()
        out[pid] = name or f"#{pid}"
    return out


def genre_names(data: dict[str, Any]) -> list[str]:
    """Prefer Chinese genre names from the save; fall back to English."""
    for key in ("genres_NAME_CH", "genres_NAME_EN", "genres_NAME_GE"):
        if key in data:
            vals = arr(data, key)
            return [("" if v is None else str(v).replace("\r", "").strip()) for v in vals]
    return []


def find_game_data_dirs() -> list[Path]:
    """Likely Mad Games Tycoon 2_Data folders for theme text lookup."""
    home = Path.home()
    candidates = [
        Path(r"D:\GameProgram\Mad.Games.Tycoon.2\Mad Games Tycoon 2_Data"),
        Path(r"C:\Program Files (x86)\Steam\steamapps\common\Mad Games Tycoon 2\Mad Games Tycoon 2_Data"),
        Path(r"C:\Program Files\Steam\steamapps\common\Mad Games Tycoon 2\Mad Games Tycoon 2_Data"),
        home / "SteamLibrary" / "steamapps" / "common" / "Mad Games Tycoon 2" / "Mad Games Tycoon 2_Data",
    ]
    seen: set[Path] = set()
    out: list[Path] = []
    for p in candidates:
        try:
            rp = p.resolve()
        except Exception:
            rp = p
        if rp in seen or not p.exists():
            continue
        seen.add(rp)
        out.append(p)
    return out


def load_theme_names(force_reload: bool = False) -> list[str]:
    """Load theme names from Themes_CH.txt (fallback EN), strip markup tags."""
    global _THEME_NAME_CACHE
    if _THEME_NAME_CACHE is not None and not force_reload:
        return _THEME_NAME_CACHE
    names: list[str] = []
    for data_dir in find_game_data_dirs():
        for rel in (
            Path("RealismMod") / "Text" / "CH" / "Themes_CH.txt",
            Path("Extern") / "Text" / "CH" / "Themes_CH.txt",
            Path("RealismMod") / "Text" / "EN" / "Themes_EN.txt",
            Path("Extern") / "Text" / "EN" / "Themes_EN.txt",
        ):
            path = data_dir / rel
            if not path.exists():
                continue
            try:
                raw = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except Exception:
                continue
            cleaned = [_THEME_TAG_RE.sub("", line).strip() for line in raw]
            if cleaned:
                names = cleaned
                break
        if names:
            break
    _THEME_NAME_CACHE = names
    return names


def resolve_named_id(names: list[str], index: int, empty_label: str = "无") -> str:
    """Map genre/theme index to display name; missing/negative -> empty_label."""
    if index is None or int(index) < 0:
        return empty_label
    idx = int(index)
    if idx < len(names):
        name = names[idx].strip()
        return name if name else empty_label
    return f"#{idx}"


def _game_b_stride(data: dict[str, Any]) -> int:
    n = game_count(data)
    if n <= 0 or "games_B" not in data:
        return GAME_B_STRIDE
    return max(1, len(arr(data, "games_B")) // n)


def _game_l_stride(data: dict[str, Any]) -> int:
    n = game_count(data)
    if n <= 0 or "games_L" not in data:
        return GAME_L_STRIDE
    return max(1, len(arr(data, "games_L")) // n)


def detect_game_type(data: dict[str, Any], game_index: int) -> str:
    if "games_B" not in data:
        return "unknown"
    b = arr(data, "games_B")
    sb = _game_b_stride(data)
    base = game_index * sb
    if base + 21 >= len(b):
        return "unknown"
    if b[base + GAME_TYPE_BOOL["addon"]]:
        return "addon"
    if b[base + GAME_TYPE_BOOL["standalone_addon"]]:
        return "standalone_addon"
    if b[base + GAME_TYPE_BOOL["sequel"]]:
        return "sequel"
    if b[base + GAME_TYPE_BOOL["new"]]:
        return "new"
    return "spinoff"


def build_uid_index(data: dict[str, Any]) -> dict[int, tuple[int, str]]:
    """Map game uid -> (index, name)."""
    if "games_I" not in data or "games_S" not in data:
        return {}
    n = game_count(data)
    iarr = arr(data, "games_I")
    s = arr(data, "games_S")
    out: dict[int, tuple[int, str]] = {}
    for idx in range(n):
        ib = idx * GAME_I_STRIDE
        sb = idx * GAME_S_STRIDE
        if ib >= len(iarr) or sb >= len(s):
            break
        uid = int(iarr[ib])
        name = "" if s[sb] is None else str(s[sb]).replace("\r", "")
        out[uid] = (idx, name)
    return out


def resolve_parent_game(
    data: dict[str, Any],
    game_index: int,
    uid_index: dict[int, tuple[int, str]] | None = None,
) -> tuple[str, int | None]:
    """
    Return (parent_name, parent_index).
    Prefer games_S[3] name; fall back to games_L[16] uid lookup.
    """
    s = arr(data, "games_S")
    sb = game_index * GAME_S_STRIDE
    parent_name = ""
    if sb + 3 < len(s) and s[sb + 3] is not None:
        parent_name = str(s[sb + 3]).replace("\r", "").strip()

    parent_index = None
    if parent_name:
        # try match by exact title among all games
        n = game_count(data)
        for idx in range(n):
            name = s[idx * GAME_S_STRIDE]
            if name is not None and str(name).replace("\r", "") == parent_name:
                parent_index = idx
                break
        return parent_name, parent_index

    if "games_L" not in data or "games_I" not in data:
        return "", None
    larr = arr(data, "games_L")
    ls = _game_l_stride(data)
    lb = game_index * ls + 16
    if lb >= len(larr):
        return "", None
    uid = int(larr[lb])
    if uid in (0, -1):
        return "", None
    uid_index = uid_index or build_uid_index(data)
    hit = uid_index.get(uid)
    if not hit:
        return "", None
    return hit[1], hit[0]


def list_games(
    data: dict[str, Any],
    owner: str = "all",
) -> list[StudioGame]:
    """
    List games from the save.
    owner: "player" | "ai" | "all"
    """
    if owner not in ("player", "ai", "all"):
        raise ValueError(f"owner 无效: {owner}")
    if "games_S" not in data or "games_I" not in data:
        return []
    n = game_count(data)
    s = arr(data, "games_S")
    iarr = arr(data, "games_I")
    pub = player_publisher_id(data)
    pubs = build_publisher_names(data)
    gnames = genre_names(data)
    tnames = load_theme_names()
    uid_index = build_uid_index(data)
    out: list[StudioGame] = []
    for idx in range(n):
        ib = idx * GAME_I_STRIDE
        sb = idx * GAME_S_STRIDE
        if ib + GAME_I_SUB_THEME >= len(iarr) or sb >= len(s):
            break
        publisher_id = int(iarr[ib + 1])
        is_player = publisher_id == pub
        if owner == "player" and not is_player:
            continue
        if owner == "ai" and is_player:
            continue
        name = "" if s[sb] is None else str(s[sb])
        desc = ""
        if sb + 1 < len(s) and s[sb + 1] is not None:
            desc = str(s[sb + 1]).replace("\r", "")
        parent_name, parent_index = resolve_parent_game(data, idx, uid_index)
        gtype = detect_game_type(data, idx)
        scores = [int(x) for x in iarr[ib + 3 : ib + 8]]
        publisher_name = pubs.get(publisher_id, f"#{publisher_id}")
        if is_player and not pubs.get(publisher_id):
            publisher_name = "本公司"
        genre_id = int(iarr[ib + GAME_I_MAINGENRE])
        subgenre_id = int(iarr[ib + GAME_I_SUBGENRE])
        theme_id = int(iarr[ib + GAME_I_MAIN_THEME])
        subtheme_id = int(iarr[ib + GAME_I_SUB_THEME])
        in_dev = False
        on_market = False
        if "games_B" in data:
            barr = arr(data, "games_B")
            bstride = _game_b_stride(data)
            bb = idx * bstride
            if bb + GAME_B_IS_ON_MARKET < len(barr):
                in_dev = bool(barr[bb + GAME_B_IN_DEVELOPMENT])
                on_market = bool(barr[bb + GAME_B_IS_ON_MARKET])
        status = detect_game_status(in_dev, on_market)
        out.append(
            StudioGame(
                index=idx,
                name=name.replace("\r", ""),
                description=desc,
                parent=parent_name,
                parent_index=parent_index,
                game_type=gtype,
                type_label=GAME_TYPE_LABELS.get(gtype, gtype),
                year=int(iarr[ib + 13]),
                month=int(iarr[ib + 14]),
                scores=scores,
                uid=int(iarr[ib]),
                publisher_id=publisher_id,
                publisher_name=publisher_name,
                is_player=is_player,
                genre_id=genre_id,
                subgenre_id=subgenre_id,
                theme_id=theme_id,
                subtheme_id=subtheme_id,
                genre_name=resolve_named_id(gnames, genre_id, empty_label="无"),
                subgenre_name=resolve_named_id(gnames, subgenre_id, empty_label="无"),
                theme_name=resolve_named_id(tnames, theme_id, empty_label="无"),
                subtheme_name=resolve_named_id(tnames, subtheme_id, empty_label="无"),
                in_development=in_dev,
                on_market=on_market,
                status=status,
                status_label=GAME_STATUS_LABELS.get(status, status),
            )
        )
    return out


def detect_game_status(in_development: bool, on_market: bool) -> str:
    if in_development:
        return "dev"
    if on_market:
        return "market"
    return "off"


def list_studio_games(data: dict[str, Any]) -> list[StudioGame]:
    """List games published by the player studio."""
    return list_games(data, owner="player")


def set_game_scores(data: dict[str, Any], game_index: int, scores: list[int]) -> None:
    """
    Write review scores games_I[3:8] = 玩法/画面/声音/操控/总分.
    Each value is clamped to 0..100.
    """
    if "games_I" not in data:
        raise KeyError("存档中没有 games_I")
    n = game_count(data)
    if game_index < 0 or game_index >= n:
        raise IndexError(f"游戏索引无效: {game_index}")
    if len(scores) < 5:
        raise ValueError("需要 5 项评分：玩法/画面/声音/操控/总分")
    iarr = arr(data, "games_I")
    ib = game_index * GAME_I_STRIDE
    if ib + GAME_I_REVIEW_TOTAL >= len(iarr):
        raise IndexError("games_I 下标越界")
    for offset, raw in enumerate(scores[:5]):
        try:
            val = int(raw)
        except Exception as e:
            raise ValueError(f"评分必须是整数: {raw}") from e
        if val < 0 or val > 100:
            raise ValueError(f"{GAME_REVIEW_LABELS[offset]}须在 0~100：{val}")
        iarr[ib + GAME_I_REVIEW_GAMEPLAY + offset] = val


def set_game_status(data: dict[str, Any], game_index: int, status: str) -> None:
    """
    status: dev | market | off
    - 开发: inDevelopment=True, isOnMarket=False
    - 发售: inDevelopment=False, isOnMarket=True
    - 下架: inDevelopment=False, isOnMarket=False
    """
    if status not in GAME_STATUS_LABELS:
        raise ValueError(f"未知状态: {status}")
    if "games_B" not in data:
        raise KeyError("存档中没有 games_B")
    n = game_count(data)
    if game_index < 0 or game_index >= n:
        raise IndexError(f"游戏索引无效: {game_index}")
    barr = arr(data, "games_B")
    bb = game_index * _game_b_stride(data)
    if bb + GAME_B_IS_ON_MARKET >= len(barr):
        raise IndexError("games_B 下标越界")
    if status == "dev":
        barr[bb + GAME_B_IN_DEVELOPMENT] = True
        barr[bb + GAME_B_IS_ON_MARKET] = False
    elif status == "market":
        barr[bb + GAME_B_IN_DEVELOPMENT] = False
        barr[bb + GAME_B_IS_ON_MARKET] = True
    else:
        barr[bb + GAME_B_IN_DEVELOPMENT] = False
        barr[bb + GAME_B_IS_ON_MARKET] = False


def get_game_description(data: dict[str, Any], game_index: int) -> str:
    """Read games_S[1] description (beschreibung)."""
    s = arr(data, "games_S")
    n = game_count(data)
    if game_index < 0 or game_index >= n:
        raise IndexError(f"游戏索引无效: {game_index}")
    sb = game_index * GAME_S_STRIDE + 1
    if sb >= len(s) or s[sb] is None:
        return ""
    return str(s[sb]).replace("\r", "")


def set_game_description(data: dict[str, Any], game_index: int, description: str) -> None:
    """
    Write games_S[1] description.
    Empty string clears the description (allowed).
    """
    if "games_S" not in data:
        raise KeyError("存档中没有 games_S")
    s = arr(data, "games_S")
    n = game_count(data)
    if game_index < 0 or game_index >= n:
        raise IndexError(f"游戏索引无效: {game_index}")
    sb = game_index * GAME_S_STRIDE + 1
    if sb >= len(s):
        raise IndexError(f"games_S 下标越界: {sb}")
    # Normalize newlines; keep empty string for "no description"
    text = "" if description is None else str(description).replace("\r\n", "\n").replace("\r", "\n")
    s[sb] = text


def rename_studio_game(
    data: dict[str, Any],
    game_index: int,
    new_name: str,
    update_parent_refs: bool = True,
) -> dict[str, int]:
    """
    Rename a game title in games_S.
    If update_parent_refs, also update other games whose parent/IP field equals the old name.
    """
    new_name = new_name.strip()
    if not new_name:
        raise ValueError("新名称不能为空")
    s = arr(data, "games_S")
    n = game_count(data)
    if game_index < 0 or game_index >= n:
        raise IndexError(f"游戏索引无效: {game_index}")
    sb = game_index * GAME_S_STRIDE
    old_name = "" if s[sb] is None else str(s[sb])
    if old_name == new_name:
        return {"renamed": 0, "parent_refs": 0}
    s[sb] = new_name
    parent_refs = 0
    if update_parent_refs and old_name:
        for idx in range(n):
            pb = idx * GAME_S_STRIDE + 3
            if pb < len(s) and s[pb] is not None and str(s[pb]) == old_name:
                s[pb] = new_name
                parent_refs += 1
    return {"renamed": 1, "parent_refs": parent_refs}


def set_game_type(data: dict[str, Any], game_index: int, game_type: str) -> None:
    """Set primary release type flags. Clears competing type bits first."""
    if game_type not in ("new", "sequel", "spinoff", "addon", "standalone_addon"):
        raise ValueError(f"不支持的游戏类型: {game_type}")
    if "games_B" not in data:
        raise KeyError("存档中没有 games_B")
    b = arr(data, "games_B")
    sb = _game_b_stride(data)
    base = game_index * sb
    for bit in GAME_TYPE_BOOL.values():
        if base + bit < len(b):
            b[base + bit] = False
    if game_type in GAME_TYPE_BOOL:
        bit = GAME_TYPE_BOOL[game_type]
        if base + bit < len(b):
            b[base + bit] = True
    # spinoff = no primary type bits


def set_game_parent(
    data: dict[str, Any],
    game_index: int,
    parent_index: int | None,
    also_set_name_slot: bool = True,
) -> None:
    """
    Point this game at a parent game.
    Writes games_L[16]=parent uid, and optionally games_S[3]=parent name.
    """
    if "games_I" not in data or "games_L" not in data:
        raise KeyError("存档缺少 games_I / games_L")
    n = game_count(data)
    if game_index < 0 or game_index >= n:
        raise IndexError(f"游戏索引无效: {game_index}")
    iarr = arr(data, "games_I")
    larr = arr(data, "games_L")
    s = arr(data, "games_S")
    ls = _game_l_stride(data)
    lb = game_index * ls + 16
    sb = game_index * GAME_S_STRIDE + 3
    if parent_index is None:
        if lb < len(larr):
            larr[lb] = -1
        if also_set_name_slot and sb < len(s):
            s[sb] = ""
        return
    if parent_index < 0 or parent_index >= n:
        raise IndexError(f"母作索引无效: {parent_index}")
    parent_uid = int(iarr[parent_index * GAME_I_STRIDE])
    parent_name = s[parent_index * GAME_S_STRIDE]
    parent_name = "" if parent_name is None else str(parent_name)
    if lb < len(larr):
        larr[lb] = parent_uid
    if also_set_name_slot and sb < len(s):
        s[sb] = parent_name


# --- engines ---
# engines_S: [0]=myName, [1]=EN, [2]=GE, [3]=TU, [4]=CH, ...
# engines_I: [0]=id, [1]=spezialgenre, [2]=preis, [3]=gewinnbeteiligung,
#            [4]=year, [5]=month, [6]=ownerID (-1 NPC / 100000 player)
# engines_B: [0]=?, [1]=isUnlocked, [2]=gekauft(购买), [3]=sellEngine,
#            [4]=updating, [5]=archiv_engine
# engines_features / featuresInDev: per-engine bool[featureCount]
ENGINE_S_STRIDE = 16
ENGINE_I_STRIDE = 11
ENGINE_B_STRIDE = 6
ENGINE_OWNERSHIP_LABELS = {
    "owned_dev": "自研",
    "purchased": "已购买",
    "none": "未拥有",
}


@dataclass
class EngineInfo:
    index: int
    name: str
    name_en: str
    name_ch: str
    my_name: str
    year: int
    month: int
    owner_id: int
    is_player: bool
    purchased: bool
    unlocked: bool
    ownership: str
    ownership_label: str
    feature_count: int
    features_on: int
    features: list[bool]


def engine_count(data: dict[str, Any]) -> int:
    raw = data.get("anzEngines", {}).get("value", 0)
    try:
        return int(raw)
    except Exception:
        return 0


def _engine_stride(data: dict[str, Any], key: str, fallback: int) -> int:
    n = engine_count(data)
    if n <= 0 or key not in data:
        return fallback
    return max(1, len(arr(data, key)) // n)


def _engine_feature_stride(data: dict[str, Any]) -> int:
    if "engineFeatures_NAME_CH" in data:
        return max(1, len(arr(data, "engineFeatures_NAME_CH")))
    if "engines_features" in data:
        n = engine_count(data)
        if n > 0:
            return max(1, len(arr(data, "engines_features")) // n)
    return 91


def engine_feature_names(data: dict[str, Any]) -> list[str]:
    return _named_array(data, "engineFeatures")


def _engine_display_name(my_name: str, name_ch: str, name_en: str) -> str:
    for part in (my_name, name_ch, name_en):
        if part and part.strip():
            return part.strip()
    return "(未命名引擎)"


def _engine_ownership(owner_id: int, purchased: bool, player_pub: int) -> str:
    if owner_id == player_pub:
        return "owned_dev"
    if purchased:
        return "purchased"
    return "none"


def list_engines(data: dict[str, Any], player_only: bool = False) -> list[EngineInfo]:
    if "engines_S" not in data or "engines_I" not in data or "engines_B" not in data:
        return []
    n = engine_count(data)
    s = arr(data, "engines_S")
    iarr = arr(data, "engines_I")
    b = arr(data, "engines_B")
    feats = arr(data, "engines_features") if "engines_features" in data else []
    si = _engine_stride(data, "engines_S", ENGINE_S_STRIDE)
    ii = _engine_stride(data, "engines_I", ENGINE_I_STRIDE)
    bi = _engine_stride(data, "engines_B", ENGINE_B_STRIDE)
    fs = _engine_feature_stride(data)
    pub = player_publisher_id(data)
    out: list[EngineInfo] = []
    for idx in range(n):
        sb = idx * si
        ib = idx * ii
        bb = idx * bi
        fb = idx * fs
        if ib + 6 >= len(iarr) or sb >= len(s) or bb + 2 >= len(b):
            break
        my_name = "" if s[sb] is None else str(s[sb]).replace("\r", "")
        name_en = ""
        name_ch = ""
        if sb + 1 < len(s) and s[sb + 1] is not None:
            name_en = str(s[sb + 1]).replace("\r", "")
        if sb + 4 < len(s) and s[sb + 4] is not None:
            name_ch = str(s[sb + 4]).replace("\r", "")
        owner_id = int(iarr[ib + 6])
        purchased = bool(b[bb + 2])
        unlocked = bool(b[bb + 1]) if bb + 1 < len(b) else False
        is_player = owner_id == pub
        if player_only and not (is_player or purchased):
            continue
        feature_flags: list[bool] = []
        for fi in range(fs):
            if fb + fi < len(feats):
                feature_flags.append(bool(feats[fb + fi]))
            else:
                feature_flags.append(False)
        ownership = _engine_ownership(owner_id, purchased, pub)
        out.append(
            EngineInfo(
                index=idx,
                name=_engine_display_name(my_name, name_ch, name_en),
                name_en=name_en,
                name_ch=name_ch,
                my_name=my_name,
                year=int(iarr[ib + 4]),
                month=int(iarr[ib + 5]),
                owner_id=owner_id,
                is_player=is_player,
                purchased=purchased,
                unlocked=unlocked,
                ownership=ownership,
                ownership_label=ENGINE_OWNERSHIP_LABELS.get(ownership, ownership),
                feature_count=fs,
                features_on=sum(1 for x in feature_flags if x),
                features=feature_flags,
            )
        )
    return out


def rename_engine(data: dict[str, Any], engine_index: int, new_name: str) -> None:
    """Set engine myName + CH/EN localized slots so UI shows the new name."""
    new_name = new_name.strip()
    if not new_name:
        raise ValueError("引擎名不能为空")
    if "engines_S" not in data:
        raise KeyError("存档中没有 engines_S")
    n = engine_count(data)
    if engine_index < 0 or engine_index >= n:
        raise IndexError(f"引擎索引无效: {engine_index}")
    s = arr(data, "engines_S")
    si = _engine_stride(data, "engines_S", ENGINE_S_STRIDE)
    sb = engine_index * si
    if sb >= len(s):
        raise IndexError(f"engines_S 下标越界: {sb}")
    s[sb] = new_name  # myName
    if sb + 1 < len(s):
        s[sb + 1] = new_name  # name_EN
    if sb + 4 < len(s):
        s[sb + 4] = new_name  # name_CH


def set_engine_ownership(data: dict[str, Any], engine_index: int, ownership: str) -> None:
    """
    ownership: owned_dev | purchased | none
    - 自研: ownerID=player, gekauft=False
    - 已购买: gekauft=True（保留原 owner，若原是自研则改为 -1）
    - 未拥有: gekauft=False；若原属玩家则 owner=-1
    """
    if ownership not in ENGINE_OWNERSHIP_LABELS:
        raise ValueError(f"未知拥有状态: {ownership}")
    if "engines_I" not in data or "engines_B" not in data:
        raise KeyError("存档缺少 engines_I / engines_B")
    n = engine_count(data)
    if engine_index < 0 or engine_index >= n:
        raise IndexError(f"引擎索引无效: {engine_index}")
    iarr = arr(data, "engines_I")
    b = arr(data, "engines_B")
    ii = _engine_stride(data, "engines_I", ENGINE_I_STRIDE)
    bi = _engine_stride(data, "engines_B", ENGINE_B_STRIDE)
    ib = engine_index * ii
    bb = engine_index * bi
    pub = player_publisher_id(data)
    if ownership == "owned_dev":
        iarr[ib + 6] = pub
        b[bb + 2] = False
        if bb + 1 < len(b):
            b[bb + 1] = True  # unlocked
    elif ownership == "purchased":
        b[bb + 2] = True
        if bb + 1 < len(b):
            b[bb + 1] = True
        if int(iarr[ib + 6]) == pub:
            iarr[ib + 6] = -1
    else:  # none
        b[bb + 2] = False
        if int(iarr[ib + 6]) == pub:
            iarr[ib + 6] = -1


def set_engine_features(
    data: dict[str, Any],
    engine_index: int,
    features: list[bool],
) -> None:
    """Write installed feature flags; clear in-dev bits for enabled features."""
    if "engines_features" not in data:
        raise KeyError("存档中没有 engines_features")
    n = engine_count(data)
    if engine_index < 0 or engine_index >= n:
        raise IndexError(f"引擎索引无效: {engine_index}")
    feats = arr(data, "engines_features")
    fs = _engine_feature_stride(data)
    fb = engine_index * fs
    if fb + fs > len(feats):
        raise IndexError("engines_features 长度不足")
    for i in range(fs):
        val = bool(features[i]) if i < len(features) else False
        feats[fb + i] = val
    if "engines_featuresInDev" in data:
        indev = arr(data, "engines_featuresInDev")
        if fb + fs <= len(indev):
            for i in range(fs):
                if feats[fb + i]:
                    indev[fb + i] = False


# --- platforms / consoles ---
PLATFORM_S_STRIDE = 40
PLATFORM_I_STRIDE = 20
# platform_S: [0]=name (stock), [2]=manufacturer, [16]=custom/player display name
# platform_I: [0]=id, [1]=release year, [2]=release month, [17]=typ, [18]=owner publisher
# typ: 0=PC, 1=游戏主机, 2=游戏掌机, 3=手机, 4=街机系统主板
PLATFORM_TYPE_LABELS = {
    0: "电脑（PC）",
    1: "游戏主机",
    2: "游戏掌机",
    3: "手机",
    4: "街机系统主板",
}


@dataclass
class PlatformInfo:
    index: int
    name: str
    manufacturer: str
    year: int
    month: int
    owner_id: int
    is_player: bool
    name_slot: int  # which platform_S slot currently holds the display name
    typ: int = 1
    type_label: str = "游戏主机"


def platform_count(data: dict[str, Any]) -> int:
    raw = data.get("anzPlatforms", {}).get("value", 0)
    try:
        return int(raw)
    except Exception:
        return 0


def platform_type_label(typ: int) -> str:
    return PLATFORM_TYPE_LABELS.get(int(typ), f"未知({typ})")


def list_platforms(data: dict[str, Any], player_only: bool = False) -> list[PlatformInfo]:
    if "platform_S" not in data or "platform_I" not in data:
        return []
    n = platform_count(data)
    s = arr(data, "platform_S")
    iarr = arr(data, "platform_I")
    pub = player_publisher_id(data)
    out: list[PlatformInfo] = []
    for idx in range(n):
        ib = idx * PLATFORM_I_STRIDE
        sb = idx * PLATFORM_S_STRIDE
        if ib + 18 >= len(iarr) or sb >= len(s):
            break
        owner = int(iarr[ib + 18])
        is_player = owner == pub
        if player_only and not is_player:
            continue
        stock = "" if s[sb] is None else str(s[sb])
        custom = ""
        if sb + 16 < len(s) and s[sb + 16] is not None:
            custom = str(s[sb + 16])
        manuf = ""
        if sb + 2 < len(s) and s[sb + 2] is not None:
            manuf = str(s[sb + 2])
        # Player consoles often keep slot0 empty and put the name in slot16.
        if stock.strip():
            name, name_slot = stock, 0
        elif custom.strip():
            name, name_slot = custom, 16
        else:
            name, name_slot = "", 0 if not is_player else 16
        typ = int(iarr[ib + 17])
        out.append(
            PlatformInfo(
                index=idx,
                name=name.replace("\r", ""),
                manufacturer=manuf.replace("\r", ""),
                year=int(iarr[ib + 1]),
                month=int(iarr[ib + 2]),
                owner_id=owner,
                is_player=is_player,
                name_slot=name_slot,
                typ=typ,
                type_label=platform_type_label(typ),
            )
        )
    return out


def rename_platform(data: dict[str, Any], platform_index: int, new_name: str) -> dict[str, int]:
    new_name = new_name.strip()
    if not new_name:
        raise ValueError("新名称不能为空")
    s = arr(data, "platform_S")
    iarr = arr(data, "platform_I")
    n = platform_count(data)
    if platform_index < 0 or platform_index >= n:
        raise IndexError(f"主机索引无效: {platform_index}")
    sb = platform_index * PLATFORM_S_STRIDE
    ib = platform_index * PLATFORM_I_STRIDE
    pub = player_publisher_id(data)
    is_player = int(iarr[ib + 18]) == pub
    stock = "" if s[sb] is None else str(s[sb])
    custom = ""
    if sb + 16 < len(s) and s[sb + 16] is not None:
        custom = str(s[sb + 16])
    if stock.strip():
        slot = 0
        old = stock
    elif custom.strip() or is_player:
        slot = 16
        old = custom
    else:
        slot = 0
        old = stock
    if old == new_name:
        return {"renamed": 0}
    s[sb + slot] = new_name
    return {"renamed": 1, "slot": slot}


def set_genre_fans(data: dict[str, Any], index: int, fans: int) -> None:
    arr(data, "genres_FANS")[index] = int(fans)


def set_all_genre_fans(data: dict[str, Any], fans: int) -> None:
    vals = arr(data, "genres_FANS")
    for i in range(len(vals)):
        vals[i] = int(fans)


# --- research / unlock catalog ---
# forschungSonstiges.GetName() text IDs (Text_CH.txt 0-based), order = fS->RES_POINTS_LEFT index
MISC_RESEARCH_TEXT_IDS = (
    330, 331, 332, 333,
    571, 572, 573, 574, 575, 576,
    577, 578, 579, 580, 581, 582,
    583, 584, 585, 586, 587, 588,
    589, 590, 591, 592, 593, 594,
    21, 25, 24, 22, 23, 32, 31,
    344, 353, 381, 1508, 26, 2193,
)

UNLOCK_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("genres", "类型"),
    ("themes", "主题"),
    ("engine", "引擎功能"),
    ("gameplay", "游戏功能"),
    ("hardware", "硬件设备"),
    ("hardfeat", "游戏机功能"),
    ("misc", "杂项"),
)

_TEXT_CH_CACHE: list[str] | None = None


@dataclass
class UnlockItem:
    category: str
    category_label: str
    index: int
    name: str
    unlocked: bool


def load_text_ch(force_reload: bool = False) -> list[str]:
    """Load Text_CH.txt for misc research names."""
    global _TEXT_CH_CACHE
    if _TEXT_CH_CACHE is not None and not force_reload:
        return _TEXT_CH_CACHE
    lines: list[str] = []
    for data_dir in find_game_data_dirs():
        for rel in (
            Path("RealismMod") / "Text" / "CH" / "Text_CH.txt",
            Path("Extern") / "Text" / "CH" / "Text_CH.txt",
        ):
            path = data_dir / rel
            if not path.exists():
                continue
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except Exception:
                continue
            if lines:
                break
        if lines:
            break
    _TEXT_CH_CACHE = lines
    return lines


def _named_array(data: dict[str, Any], prefix: str) -> list[str]:
    for key in (f"{prefix}_NAME_CH", f"{prefix}_NAME_EN", f"{prefix}_NAME_GE"):
        if key in data:
            vals = arr(data, key)
            return [("" if v is None else str(v).replace("\r", "").strip()) for v in vals]
    return []


def _is_researched(left_val: Any) -> bool:
    try:
        return float(left_val) <= 0
    except Exception:
        return False


def _ensure_level_at_least(data: dict[str, Any], key: str, index: int, minimum: int = 1) -> None:
    if key not in data:
        return
    vals = arr(data, key)
    if index < 0 or index >= len(vals):
        return
    try:
        cur = int(vals[index])
    except Exception:
        cur = 0
    if cur < minimum:
        vals[index] = minimum


def _set_points_left(data: dict[str, Any], key: str, index: int, value: float = 0) -> None:
    if key not in data:
        return
    vals = arr(data, key)
    if 0 <= index < len(vals):
        vals[index] = value


def list_unlock_items(data: dict[str, Any], category: str) -> list[UnlockItem]:
    """List unlock/research items for one category."""
    labels = dict(UNLOCK_CATEGORIES)
    if category not in labels:
        raise ValueError(f"未知分类: {category}")
    label = labels[category]
    out: list[UnlockItem] = []

    if category == "genres":
        names = genre_names(data)
        unlock = arr(data, "genres_UNLOCK") if "genres_UNLOCK" in data else []
        for i, name in enumerate(names):
            unlocked = bool(unlock[i]) if i < len(unlock) else False
            out.append(UnlockItem(category, label, i, name or f"#{i}", unlocked))
        return out

    if category == "themes":
        names = load_theme_names()
        left = arr(data, "themes_RES_POINTS_LEFT") if "themes_RES_POINTS_LEFT" in data else []
        n = max(len(names), len(left))
        for i in range(n):
            name = names[i] if i < len(names) and names[i] else f"#{i}"
            unlocked = _is_researched(left[i]) if i < len(left) else False
            out.append(UnlockItem(category, label, i, name, unlocked))
        return out

    if category == "engine":
        names = _named_array(data, "engineFeatures")
        unlock = arr(data, "engineFeatures_UNLOCK") if "engineFeatures_UNLOCK" in data else []
        for i, name in enumerate(names):
            unlocked = bool(unlock[i]) if i < len(unlock) else False
            out.append(UnlockItem(category, label, i, name or f"#{i}", unlocked))
        return out

    if category == "gameplay":
        names = _named_array(data, "gameplayFeatures")
        unlock = arr(data, "gameplayFeatures_UNLOCK") if "gameplayFeatures_UNLOCK" in data else []
        for i, name in enumerate(names):
            unlocked = bool(unlock[i]) if i < len(unlock) else False
            out.append(UnlockItem(category, label, i, name or f"#{i}", unlocked))
        return out

    if category == "hardware":
        names = _named_array(data, "hardware")
        unlock = arr(data, "hardware_UNLOCK") if "hardware_UNLOCK" in data else []
        for i, name in enumerate(names):
            unlocked = bool(unlock[i]) if i < len(unlock) else False
            out.append(UnlockItem(category, label, i, name or f"#{i}", unlocked))
        return out

    if category == "hardfeat":
        names = _named_array(data, "hardFeat")
        unlock = arr(data, "hardFeat_UNLOCK") if "hardFeat_UNLOCK" in data else []
        for i, name in enumerate(names):
            unlocked = bool(unlock[i]) if i < len(unlock) else False
            out.append(UnlockItem(category, label, i, name or f"#{i}", unlocked))
        return out

    # misc
    text = load_text_ch()
    left = arr(data, "fS->RES_POINTS_LEFT") if "fS->RES_POINTS_LEFT" in data else []
    n = max(len(MISC_RESEARCH_TEXT_IDS), len(left))
    for i in range(n):
        name = f"#{i}"
        if i < len(MISC_RESEARCH_TEXT_IDS):
            tid = MISC_RESEARCH_TEXT_IDS[i]
            if 0 <= tid < len(text) and text[tid].strip():
                name = text[tid].strip()
        unlocked = _is_researched(left[i]) if i < len(left) else False
        out.append(UnlockItem(category, label, i, name, unlocked))
    return out


def unlock_item(data: dict[str, Any], category: str, index: int) -> None:
    """Unlock one research/content item and finish its research points."""
    if category == "genres":
        if "genres_UNLOCK" in data:
            vals = arr(data, "genres_UNLOCK")
            if 0 <= index < len(vals):
                vals[index] = True
        _set_points_left(data, "genres_RES_POINTS_LEFT", index, 0)
        _ensure_level_at_least(data, "genres_LEVEL", index, 1)
        return
    if category == "themes":
        _set_points_left(data, "themes_RES_POINTS_LEFT", index, 0)
        _ensure_level_at_least(data, "themes_LEVEL", index, 1)
        return
    if category == "engine":
        if "engineFeatures_UNLOCK" in data:
            vals = arr(data, "engineFeatures_UNLOCK")
            if 0 <= index < len(vals):
                vals[index] = True
        _set_points_left(data, "engineFeatures_RES_POINTS_LEFT", index, 0)
        _ensure_level_at_least(data, "engineFeatures_LEVEL", index, 1)
        return
    if category == "gameplay":
        if "gameplayFeatures_UNLOCK" in data:
            vals = arr(data, "gameplayFeatures_UNLOCK")
            if 0 <= index < len(vals):
                vals[index] = True
        _set_points_left(data, "gameplayFeatures_RES_POINTS_LEFT", index, 0)
        _ensure_level_at_least(data, "gameplayFeatures_LEVEL", index, 1)
        return
    if category == "hardware":
        if "hardware_UNLOCK" in data:
            vals = arr(data, "hardware_UNLOCK")
            if 0 <= index < len(vals):
                vals[index] = True
        _set_points_left(data, "hardware_RES_POINTS_LEFT", index, 0)
        return
    if category == "hardfeat":
        if "hardFeat_UNLOCK" in data:
            vals = arr(data, "hardFeat_UNLOCK")
            if 0 <= index < len(vals):
                vals[index] = True
        _set_points_left(data, "hardFeat_RES_POINTS_LEFT", index, 0)
        return
    if category == "misc":
        _set_points_left(data, "fS->RES_POINTS_LEFT", index, 0)
        return
    raise ValueError(f"未知分类: {category}")


def unlock_category(data: dict[str, Any], category: str) -> int:
    """Unlock all locked items in one category. Returns count newly unlocked."""
    items = list_unlock_items(data, category)
    n = 0
    for item in items:
        if item.unlocked:
            continue
        unlock_item(data, category, item.index)
        n += 1
    return n


def unlock_all_content(data: dict[str, Any]) -> dict[str, int]:
    report: dict[str, int] = {}
    report["genres_UNLOCK"] = set_all_bool(data, "genres_UNLOCK", True)
    report["gameplayFeatures_UNLOCK"] = set_all_bool(data, "gameplayFeatures_UNLOCK", True)
    report["engineFeatures_UNLOCK"] = set_all_bool(data, "engineFeatures_UNLOCK", True)
    report["hardware_UNLOCK"] = set_all_bool(data, "hardware_UNLOCK", True)
    report["hardFeat_UNLOCK"] = set_all_bool(data, "hardFeat_UNLOCK", True)
    report["buildings"] = set_all_bool(data, "buildings", True)
    report["achivements"] = set_all_bool(data, "achivements", True)

    for key in (
        "themes_RES_POINTS_LEFT",
        "genres_RES_POINTS_LEFT",
        "gameplayFeatures_RES_POINTS_LEFT",
        "engineFeatures_RES_POINTS_LEFT",
        "hardware_RES_POINTS_LEFT",
        "hardFeat_RES_POINTS_LEFT",
        "fS->RES_POINTS_LEFT",
    ):
        report[key] = set_all_number(data, key, 0)

    for key in ("themes_LEVEL", "genres_LEVEL", "gameplayFeatures_LEVEL", "engineFeatures_LEVEL"):
        if key in data:
            vals = arr(data, key)
            changed = 0
            for i, v in enumerate(vals):
                if isinstance(v, (int, float)) and v < 1:
                    vals[i] = 1
                    changed += 1
            report[key] = changed
    return report


def default_save_dir() -> Path:
    home = Path.home()
    return home / "AppData" / "LocalLow" / "Eggcode" / "Mad Games Tycoon 2"


def find_saves(directory: str | Path | None = None) -> list[Path]:
    d = Path(directory) if directory else default_save_dir()
    if not d.exists():
        return []
    files = list(d.glob("savegame*.sav")) + list(d.glob("savegame*.txt"))
    return sorted(set(files), key=lambda p: p.name.lower())


def clone(data: dict[str, Any]) -> dict[str, Any]:
    return deepcopy(data)


def repair_overpatched_save(path: str | Path, out_path: str | Path | None = None) -> Path:
    """
    Repair a save that was fully rewritten by an older editor version:
    - clamp excessive employee perks
    - rewrite with game-compatible number/slash formatting
    """
    path = Path(path)
    doc = SaveFile.load(path)
    for emp in list_employees(doc.data):
        if sum(1 for v in emp.perks if v) > SAFE_PERK_LIMIT:
            clamp_employee_perks(emp, SAFE_PERK_LIMIT)
            write_employee(doc.data, emp)
    target = Path(out_path) if out_path else path
    # Full compatible dump (original raw already lost game-incompatible rewrite)
    text = dumps_mgt2(doc.data)
    # Try to restore invalid escapes are impossible; compatible dump should load.
    if target.exists():
        shutil.copy2(target, target.with_suffix(target.suffix + ".bak"))
    target.write_text(text, encoding="utf-8", newline="\n")
    return target
