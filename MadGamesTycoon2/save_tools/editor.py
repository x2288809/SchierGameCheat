# -*- coding: utf-8 -*-
"""Mad Games Tycoon 2 存档修改器 — 适配当前 .sav (JSON) 格式。"""
from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any

import mgt2_save as mgt2

APP_TITLE = "MGT2v4.2.0 JeffreySchier存档修改器 v1.0 "


def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


HERE = _app_dir()


class HoverTip:
    """简单悬停提示；兼容 ttk 控件。"""

    def __init__(self, widget: tk.Widget, text: str, delay_ms: int = 350) -> None:
        self.widget = widget
        self.text = text
        self.delay_ms = delay_ms
        self._after_id: str | None = None
        self._tip: tk.Toplevel | None = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event: tk.Event | None = None) -> None:
        self._cancel()
        self._after_id = self.widget.after(self.delay_ms, self._show)

    def _cancel(self) -> None:
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _hide(self, _event: tk.Event | None = None) -> None:
        self._cancel()
        if self._tip is not None:
            try:
                self._tip.destroy()
            except Exception:
                pass
            self._tip = None

    def _show(self) -> None:
        self._after_id = None
        if self._tip is not None or not self.text:
            return
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tip.wm_attributes("-topmost", True)
        try:
            tip.wm_attributes("-alpha", 0.96)
        except Exception:
            pass
        frame = ttk.Frame(tip, padding=6)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.text, justify="left", wraplength=320).pack()
        tip.update_idletasks()
        x = self.widget.winfo_pointerx() + 14
        y = self.widget.winfo_pointery() + 16
        tip.geometry(f"+{x}+{y}")
        self._tip = tip


class SaveEditorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("980x720")
        self.minsize(880, 600)

        self.path: Path | None = None
        self.doc: mgt2.SaveFile | None = None
        self.emp_vars: dict[str, Any] = {}
        self._employees: list[mgt2.Employee] = []
        self._selected_emp_index: int | None = None

        self._build_ui()
        self._try_autoload()

    @property
    def data(self) -> dict[str, Any] | None:
        return None if self.doc is None else self.doc.data

    def _build_ui(self) -> None:
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")

        ttk.Button(top, text="打开存档…", command=self.open_save).pack(side="left")
        ttk.Button(top, text="打开游戏存档目录", command=self.open_game_dir).pack(side="left", padx=(6, 0))
        ttk.Button(top, text="保存", command=self.save_current).pack(side="left", padx=(6, 0))
        ttk.Button(top, text="另存为…", command=self.save_as).pack(side="left", padx=(6, 0))
        ttk.Button(top, text="修复当前存档", command=self.repair_current).pack(side="left", padx=(6, 0))

        self.path_var = tk.StringVar(value="未打开存档")
        ttk.Label(top, textvariable=self.path_var).pack(side="left", padx=12)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.tab_basic = ttk.Frame(self.nb, padding=10)
        self.tab_fans = ttk.Frame(self.nb, padding=10)
        self.tab_emp = ttk.Frame(self.nb, padding=10)
        self.tab_games = ttk.Frame(self.nb, padding=10)
        self.tab_platforms = ttk.Frame(self.nb, padding=10)
        self.tab_engines = ttk.Frame(self.nb, padding=10)
        self.tab_unlock = ttk.Frame(self.nb, padding=10)
        self.nb.add(self.tab_basic, text="基础")
        self.nb.add(self.tab_fans, text="粉丝 / 类型")
        self.nb.add(self.tab_emp, text="员工")
        self.nb.add(self.tab_games, text="游戏")
        self.nb.add(self.tab_platforms, text="主机")
        self.nb.add(self.tab_engines, text="引擎")
        self.nb.add(self.tab_unlock, text="研究")

        self._build_basic()
        self._build_fans()
        self._build_emp()
        self._build_games()
        self._build_platforms()
        self._build_engines()
        self._build_unlock()

        status = ttk.Frame(self, padding=(8, 0, 8, 8))
        status.pack(fill="x")
        self.status_var = tk.StringVar(
            value="提示：请先关闭游戏再改存档。保存时会自动生成 .bak 备份。"
        )
        ttk.Label(status, textvariable=self.status_var).pack(anchor="w")

    def _build_basic(self) -> None:
        f = self.tab_basic
        self.money_var = tk.StringVar()
        self.year_var = tk.StringVar()
        self.month_var = tk.StringVar()
        self.company_var = tk.StringVar()
        self.studio_var = tk.StringVar()

        grid = ttk.Frame(f)
        grid.pack(anchor="nw")

        rows = [
            ("公司名", self.company_var),
            ("金钱 (globals_long[0])", self.money_var),
            ("年份", self.year_var),
            ("月份 (1-12)", self.month_var),
            ("工作室声望点数 (globals_int[8])", self.studio_var),
        ]
        for r, (label, var) in enumerate(rows):
            ttk.Label(grid, text=label).grid(row=r, column=0, sticky="w", pady=4)
            ttk.Entry(grid, textvariable=var, width=36).grid(row=r, column=1, sticky="w", padx=8)

        tip = (
            "声望点数参考：\n"
            "31 车库 / 151 独立 / 301 小型 / 601 普通 / 801 知名工作室\n"
            "1001 名望 / 1501 流行 / 2001 著名 / 3001 影响力 / 4001 传奇"
        )
        ttk.Label(f, text=tip, justify="left").pack(anchor="w", pady=(16, 0))

        btns = ttk.Frame(f)
        btns.pack(anchor="w", pady=12)
        ttk.Button(btns, text="金钱 +1亿", command=lambda: self._bump_money(100_000_000)).pack(
            side="left"
        )
        ttk.Button(btns, text="金钱设为 999999999", command=lambda: self.money_var.set("999999999")).pack(
            side="left", padx=6
        )
        ttk.Button(btns, text="声望设为传奇(4001)", command=lambda: self.studio_var.set("4001")).pack(
            side="left"
        )

    def _build_fans(self) -> None:
        f = self.tab_fans
        bar = ttk.Frame(f)
        bar.pack(fill="x")
        ttk.Label(bar, text="统一设置粉丝数：").pack(side="left")
        self.all_fans_var = tk.StringVar(value="100000")
        ttk.Entry(bar, textvariable=self.all_fans_var, width=12).pack(side="left", padx=4)
        ttk.Button(bar, text="应用到全部类型", command=self.apply_all_fans).pack(side="left", padx=4)
        ttk.Button(bar, text="解锁全部类型", command=self.unlock_all_genres).pack(side="left", padx=4)

        cols = ("idx", "name", "fans", "unlock")
        self.fans_tree = ttk.Treeview(f, columns=cols, show="headings", height=18)
        self.fans_tree.heading("idx", text="#")
        self.fans_tree.heading("name", text="类型")
        self.fans_tree.heading("fans", text="粉丝")
        self.fans_tree.heading("unlock", text="已解锁")
        self.fans_tree.column("idx", width=40, anchor="center")
        self.fans_tree.column("name", width=160)
        self.fans_tree.column("fans", width=100, anchor="e")
        self.fans_tree.column("unlock", width=70, anchor="center")
        self.fans_tree.pack(fill="both", expand=True, pady=8)
        self.fans_tree.bind("<Double-1>", self._edit_fans_row)

        ttk.Label(f, text="双击一行可修改该类型粉丝数。").pack(anchor="w")

    def _build_emp(self) -> None:
        f = self.tab_emp
        left = ttk.Frame(f)
        left.pack(side="left", fill="y")
        right = ttk.Frame(f)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        ttk.Label(left, text="员工列表").pack(anchor="w")
        self.emp_list = tk.Listbox(left, width=22, height=22)
        self.emp_list.pack(fill="y", expand=True)
        self.emp_list.bind("<<ListboxSelect>>", self._on_emp_select)

        quick = ttk.Frame(left)
        quick.pack(fill="x", pady=6)
        ttk.Button(quick, text="全员满能力", command=self.max_employees).pack(fill="x")
        ttk.Button(quick, text="全员满能力+安全特质", command=self.max_employees_perks).pack(
            fill="x", pady=4
        )

        form = ttk.Frame(right)
        form.pack(anchor="nw")
        self.emp_name_var = tk.StringVar()
        self.emp_mot_var = tk.StringVar()
        ttk.Label(form, text="名字").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.emp_name_var, width=28).grid(row=0, column=1, sticky="w", padx=6)
        ttk.Label(form, text="动力").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(form, textvariable=self.emp_mot_var, width=12).grid(row=1, column=1, sticky="w", padx=6)

        self.skill_vars: list[tk.StringVar] = []
        for i, name in enumerate(mgt2.SKILL_NAMES_CH):
            var = tk.StringVar()
            self.skill_vars.append(var)
            ttk.Label(form, text=name).grid(row=2 + i, column=0, sticky="w", pady=2)
            ttk.Entry(form, textvariable=var, width=12).grid(row=2 + i, column=1, sticky="w", padx=6)

        perk_wrap = ttk.LabelFrame(
            right,
            text=f"员工特质 / 天赋（建议最多 {mgt2.SAFE_PERK_LIMIT} 个；勾太多可能导致存档无法读取）",
            padding=6,
        )
        perk_wrap.pack(anchor="nw", pady=10, fill="both", expand=True)

        # Scrollable area：正面 / 负面分区
        perk_canvas = tk.Canvas(perk_wrap, highlightthickness=0, height=260)
        perk_scroll = ttk.Scrollbar(perk_wrap, orient="vertical", command=perk_canvas.yview)
        perk_inner = ttk.Frame(perk_canvas)
        perk_inner.bind(
            "<Configure>",
            lambda e: perk_canvas.configure(scrollregion=perk_canvas.bbox("all")),
        )
        perk_canvas.create_window((0, 0), window=perk_inner, anchor="nw")
        perk_canvas.configure(yscrollcommand=perk_scroll.set)
        perk_canvas.pack(side="left", fill="both", expand=True)
        perk_scroll.pack(side="right", fill="y")

        def _wheel(event: tk.Event) -> None:
            perk_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        perk_canvas.bind("<Enter>", lambda _e: perk_canvas.bind_all("<MouseWheel>", _wheel))
        perk_canvas.bind("<Leave>", lambda _e: perk_canvas.unbind_all("<MouseWheel>"))

        self.perk_vars: list[tk.BooleanVar] = [
            tk.BooleanVar(value=False) for _ in range(mgt2.CHAR_PERK_STRIDE)
        ]

        pos_frame = ttk.LabelFrame(perk_inner, text="正面特质", padding=4)
        pos_frame.pack(fill="x", pady=(0, 6))
        neg_frame = ttk.LabelFrame(perk_inner, text="负面特质", padding=4)
        neg_frame.pack(fill="x")

        pos_i = 0
        neg_i = 0
        for i, perk in enumerate(mgt2.PERK_DEFS):
            parent = neg_frame if perk.negative else pos_frame
            slot = neg_i if perk.negative else pos_i
            cb = ttk.Checkbutton(
                parent,
                text=f"{i}:{perk.name}",
                variable=self.perk_vars[i],
            )
            cb.grid(row=slot // 4, column=slot % 4, sticky="w", padx=4, pady=2)
            HoverTip(cb, mgt2.perk_tooltip(i))
            if perk.negative:
                neg_i += 1
            else:
                pos_i += 1

        # 30..39 槽位游戏未使用，不展示；写回时仍按 CHAR_PERK_STRIDE 补齐 False

        ttk.Button(right, text="写回当前员工", command=self.apply_employee).pack(anchor="w")
        ttk.Label(
            right,
            text="保存时只会局部改动原文件字段，避免整文件重写导致游戏读档失败。",
        ).pack(anchor="w", pady=(8, 0))

    def _build_games(self) -> None:
        f = self.tab_games
        bar = ttk.Frame(f)
        bar.pack(fill="x")
        ttk.Label(bar, text="搜索：").pack(side="left")
        self.games_search_var = tk.StringVar()
        search_entry = ttk.Entry(bar, textvariable=self.games_search_var, width=22)
        search_entry.pack(side="left", padx=(0, 8))
        self.games_search_var.trace_add("write", lambda *_: self._refresh_games())
        self.games_owner_var = tk.StringVar(value="player")
        owner_box = ttk.Frame(bar)
        owner_box.pack(side="left", padx=(4, 0))
        for value, label in (
            ("player", "本公司"),
            ("ai", "AI公司"),
            ("all", "全部"),
        ):
            ttk.Radiobutton(
                owner_box,
                text=label,
                value=value,
                variable=self.games_owner_var,
                command=self._refresh_games,
            ).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="刷新", command=self._refresh_games).pack(side="right")
        ttk.Button(bar, text="编辑…", command=self.edit_selected_game).pack(
            side="right", padx=(0, 6)
        )

        body = ttk.Frame(f)
        body.pack(fill="both", expand=True, pady=8)

        cols = ("idx", "year", "month", "status", "publisher", "type", "name", "parent", "score")
        self.games_tree = ttk.Treeview(body, columns=cols, show="headings", height=20)
        self.games_tree.heading("idx", text="#")
        self.games_tree.heading("year", text="年")
        self.games_tree.heading("month", text="月")
        self.games_tree.heading("status", text="状态")
        self.games_tree.heading("publisher", text="发行商")
        self.games_tree.heading("type", text="类型")
        self.games_tree.heading("name", text="游戏名")
        self.games_tree.heading("parent", text="母作")
        self.games_tree.heading("score", text="评分摘要")
        self.games_tree.column("idx", width=40, anchor="center")
        self.games_tree.column("year", width=45, anchor="center")
        self.games_tree.column("month", width=30, anchor="center")
        self.games_tree.column("status", width=50, anchor="center")
        self.games_tree.column("publisher", width=100)
        self.games_tree.column("type", width=60, anchor="center")
        self.games_tree.column("name", width=170)
        self.games_tree.column("parent", width=120)
        self.games_tree.column("score", width=110, anchor="center")

        scroll = ttk.Scrollbar(body, orient="vertical", command=self.games_tree.yview)
        self.games_tree.configure(yscrollcommand=scroll.set)
        self.games_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.games_tree.bind("<Double-1>", lambda _e: self.edit_selected_game())

        self.update_parent_refs_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            f,
            text="改名时同步更新其他游戏的「系列/母作」名称引用",
            variable=self.update_parent_refs_var,
        ).pack(anchor="w")
        ttk.Label(
            f,
            text="作品类型：新作 / 续作 / 衍生作 / DLC / 独立DLC。母作对 DLC、续作、衍生作有意义。简介仅供查看。",
        ).pack(anchor="w")

    def _build_platforms(self) -> None:
        f = self.tab_platforms
        bar = ttk.Frame(f)
        bar.pack(fill="x")
        ttk.Label(bar, text="双击或点「改名」修改主机名称。").pack(side="left")
        self.platform_player_only_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            bar,
            text="仅本公司主机",
            variable=self.platform_player_only_var,
            command=self._refresh_platforms,
        ).pack(side="left", padx=10)
        ttk.Button(bar, text="刷新", command=self._refresh_platforms).pack(side="right")
        ttk.Button(bar, text="改名…", command=self.rename_selected_platform).pack(
            side="right", padx=(0, 6)
        )

        body = ttk.Frame(f)
        body.pack(fill="both", expand=True, pady=8)

        cols = ("idx", "year", "month", "type", "name", "manuf", "owner")
        self.platforms_tree = ttk.Treeview(body, columns=cols, show="headings", height=20)
        self.platforms_tree.heading("idx", text="#")
        self.platforms_tree.heading("year", text="年")
        self.platforms_tree.heading("month", text="月")
        self.platforms_tree.heading("type", text="类型")
        self.platforms_tree.heading("name", text="主机名")
        self.platforms_tree.heading("manuf", text="厂商")
        self.platforms_tree.heading("owner", text="归属")
        self.platforms_tree.column("idx", width=45, anchor="center")
        self.platforms_tree.column("year", width=50, anchor="center")
        self.platforms_tree.column("month", width=35, anchor="center")
        self.platforms_tree.column("type", width=100, anchor="center")
        self.platforms_tree.column("name", width=220)
        self.platforms_tree.column("manuf", width=140)
        self.platforms_tree.column("owner", width=80, anchor="center")

        scroll = ttk.Scrollbar(body, orient="vertical", command=self.platforms_tree.yview)
        self.platforms_tree.configure(yscrollcommand=scroll.set)
        self.platforms_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.platforms_tree.bind("<Double-1>", lambda _e: self.rename_selected_platform())

        ttk.Label(
            f,
            text="提示：本公司自制主机名称通常存在特殊字段；改名不会改主机 ID，一般不影响已发行游戏关联。",
        ).pack(anchor="w")

    def _build_engines(self) -> None:
        f = self.tab_engines
        bar = ttk.Frame(f)
        bar.pack(fill="x")
        ttk.Label(bar, text="双击或点「编辑」可改引擎名、拥有状态、已装特性。").pack(
            side="left"
        )
        self.engine_player_only_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            bar,
            text="仅自研/已购",
            variable=self.engine_player_only_var,
            command=self._refresh_engines,
        ).pack(side="left", padx=10)
        ttk.Button(bar, text="刷新", command=self._refresh_engines).pack(side="right")
        ttk.Button(bar, text="编辑…", command=self.edit_selected_engine).pack(
            side="right", padx=(0, 6)
        )

        body = ttk.Frame(f)
        body.pack(fill="both", expand=True, pady=8)

        cols = ("idx", "year", "month", "ownership", "features", "name")
        self.engines_tree = ttk.Treeview(body, columns=cols, show="headings", height=20)
        self.engines_tree.heading("idx", text="#")
        self.engines_tree.heading("year", text="年")
        self.engines_tree.heading("month", text="月")
        self.engines_tree.heading("ownership", text="状态")
        self.engines_tree.heading("features", text="特性")
        self.engines_tree.heading("name", text="引擎名")
        self.engines_tree.column("idx", width=45, anchor="center")
        self.engines_tree.column("year", width=55, anchor="center")
        self.engines_tree.column("month", width=40, anchor="center")
        self.engines_tree.column("ownership", width=70, anchor="center")
        self.engines_tree.column("features", width=70, anchor="center")
        self.engines_tree.column("name", width=320)

        scroll = ttk.Scrollbar(body, orient="vertical", command=self.engines_tree.yview)
        self.engines_tree.configure(yscrollcommand=scroll.set)
        self.engines_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.engines_tree.bind("<Double-1>", lambda _e: self.edit_selected_engine())

        ttk.Label(
            f,
            text="自研=本公司开发；已购买=市场引擎已买入；未拥有=尚未获得。改名会同步写入中/英名称槽。",
        ).pack(anchor="w")

    def _build_unlock(self) -> None:
        f = self.tab_unlock
        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(
            top,
            text="按研究分类查看已解锁/未解锁；双击或点「解锁选中」逐项解锁。",
        ).pack(side="left")
        ttk.Button(top, text="刷新", command=self._refresh_unlock_list).pack(side="right")

        bulk = ttk.Frame(f)
        bulk.pack(fill="x", pady=(8, 4))
        ttk.Button(bulk, text="一键全解锁 + 完成研究", command=self.do_unlock_all).pack(
            side="left"
        )
        ttk.Button(bulk, text="仅完成所有研究点数", command=self.do_finish_research).pack(
            side="left", padx=(6, 0)
        )
        ttk.Button(bulk, text="解锁全部建筑", command=self.do_unlock_buildings).pack(
            side="left", padx=(6, 0)
        )
        ttk.Button(bulk, text="解锁本分类全部", command=self.unlock_current_category).pack(
            side="left", padx=(6, 0)
        )

        body = ttk.Frame(f)
        body.pack(fill="both", expand=True, pady=8)

        left = ttk.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 8))
        ttk.Label(left, text="分类").pack(anchor="w")
        self.unlock_cat_list = tk.Listbox(left, height=12, exportselection=False, width=14)
        self.unlock_cat_list.pack(fill="y", expand=True)
        self._unlock_cat_keys = [k for k, _ in mgt2.UNLOCK_CATEGORIES]
        for _, label in mgt2.UNLOCK_CATEGORIES:
            self.unlock_cat_list.insert("end", label)
        self.unlock_cat_list.selection_set(0)
        self.unlock_cat_list.bind("<<ListboxSelect>>", lambda _e: self._refresh_unlock_list())

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        filter_bar = ttk.Frame(right)
        filter_bar.pack(fill="x")
        self.unlock_filter_var = tk.StringVar(value="all")
        for value, text in (("all", "全部"), ("locked", "未解锁"), ("unlocked", "已解锁")):
            ttk.Radiobutton(
                filter_bar,
                text=text,
                value=value,
                variable=self.unlock_filter_var,
                command=self._refresh_unlock_list,
            ).pack(side="left", padx=(0, 8))
        ttk.Button(filter_bar, text="解锁选中", command=self.unlock_selected_items).pack(
            side="right"
        )
        self.unlock_count_var = tk.StringVar(value="")
        ttk.Label(filter_bar, textvariable=self.unlock_count_var).pack(side="right", padx=8)

        cols = ("idx", "name", "status")
        self.unlock_tree = ttk.Treeview(right, columns=cols, show="headings", height=16)
        self.unlock_tree.heading("idx", text="#")
        self.unlock_tree.heading("name", text="名称")
        self.unlock_tree.heading("status", text="状态")
        self.unlock_tree.column("idx", width=50, anchor="center")
        self.unlock_tree.column("name", width=320)
        self.unlock_tree.column("status", width=80, anchor="center")
        scroll = ttk.Scrollbar(right, orient="vertical", command=self.unlock_tree.yview)
        self.unlock_tree.configure(yscrollcommand=scroll.set)
        self.unlock_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.unlock_tree.bind("<Double-1>", lambda _e: self.unlock_selected_items())

        self.unlock_log = tk.Text(f, height=6, wrap="word")
        self.unlock_log.pack(fill="x", pady=(4, 0))
        self._unlock_items: list[mgt2.UnlockItem] = []

    # ----- IO -----
    def _try_autoload(self) -> None:
        candidates = [
            HERE / "save" / "savegame0.sav",
            mgt2.default_save_dir() / "savegame0.sav",
        ]
        for p in candidates:
            if p.exists():
                try:
                    self._load_path(p)
                    return
                except Exception:
                    continue

    def open_game_dir(self) -> None:
        d = mgt2.default_save_dir()
        if not d.exists():
            messagebox.showwarning(APP_TITLE, f"未找到目录：\n{d}")
            return
        path = filedialog.askopenfilename(
            title="选择存档",
            initialdir=str(d),
            filetypes=[("MGT2 Save", "*.sav *.txt"), ("All", "*.*")],
        )
        if path:
            self._load_path(Path(path))

    def open_save(self) -> None:
        initial = str(mgt2.default_save_dir() if mgt2.default_save_dir().exists() else HERE)
        path = filedialog.askopenfilename(
            title="选择存档",
            initialdir=initial,
            filetypes=[("MGT2 Save", "*.sav *.txt"), ("All", "*.*")],
        )
        if path:
            self._load_path(Path(path))

    def _load_path(self, path: Path) -> None:
        doc = mgt2.SaveFile.load(path)
        self.path = path
        self.doc = doc
        self.path_var.set(str(path))
        self._refresh_all()
        self.status_var.set(f"已加载：{path.name}（字段 {len(doc.data)}）")

    def _collect_basic(self) -> None:
        assert self.doc is not None
        data = self.doc.data
        mgt2.set_company_name(data, self.company_var.get().strip())
        mgt2.set_money(data, int(float(self.money_var.get().replace(",", "").strip() or "0")))
        year = int(self.year_var.get().strip() or "1976")
        month = int(self.month_var.get().strip() or "1")
        mgt2.set_year_month(data, year, month)
        mgt2.set_studio_points(data, int(float(self.studio_var.get().strip() or "0")))

    def save_current(self) -> None:
        if not self.path or self.doc is None:
            messagebox.showinfo(APP_TITLE, "请先打开存档")
            return
        try:
            self._collect_basic()
            bak = self.doc.save(self.path, backup=True)
            msg = f"已保存：{self.path}"
            if bak:
                msg += f"\n备份：{bak}"
            self.status_var.set(msg.replace("\n", " | "))
            messagebox.showinfo(APP_TITLE, msg)
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"保存失败：{e}")

    def save_as(self) -> None:
        if self.doc is None:
            messagebox.showinfo(APP_TITLE, "请先打开存档")
            return
        initial = str(self.path.parent if self.path else HERE)
        path = filedialog.asksaveasfilename(
            title="另存为",
            initialdir=initial,
            defaultextension=".sav",
            filetypes=[("MGT2 Save", "*.sav"), ("Text", "*.txt"), ("All", "*.*")],
        )
        if not path:
            return
        try:
            self._collect_basic()
            self.doc.save(path, backup=False)
            self.path = Path(path)
            self.path_var.set(str(self.path))
            self.status_var.set(f"已另存为：{self.path.name}")
            messagebox.showinfo(APP_TITLE, f"已另存为：\n{self.path}")
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"保存失败：{e}")

    def repair_current(self) -> None:
        if self.doc is None or self.path is None:
            messagebox.showinfo(APP_TITLE, "请先打开需要修复的存档")
            return
        if not messagebox.askyesno(
            APP_TITLE,
            "将限制过量特质，并按游戏兼容格式重写当前存档（会生成 .bak）。\n"
            "若你有改坏前的备份（例如 savegame3.sav / .bak），优先用备份恢复。\n\n继续修复？",
        ):
            return
        try:
            repaired = mgt2.repair_overpatched_save(self.path)
            self._load_path(repaired)
            messagebox.showinfo(APP_TITLE, f"已修复并重新加载：\n{repaired}")
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"修复失败：{e}")

    # ----- refresh -----
    def _refresh_all(self) -> None:
        assert self.data is not None
        self.company_var.set(mgt2.get_company_name(self.data))
        self.money_var.set(str(mgt2.get_money(self.data)))
        y, m = mgt2.get_year_month(self.data)
        self.year_var.set(str(y))
        self.month_var.set(str(m))
        self.studio_var.set(str(mgt2.get_studio_points(self.data)))
        self._refresh_fans()
        self._refresh_employees()
        self._refresh_games()
        self._refresh_platforms()
        self._refresh_engines()
        self._refresh_unlock_list()
        self.unlock_log.delete("1.0", "end")

    def _refresh_fans(self) -> None:
        assert self.data is not None
        for item in self.fans_tree.get_children():
            self.fans_tree.delete(item)
        for i, (name, fans, unlocked) in enumerate(mgt2.genre_rows(self.data)):
            self.fans_tree.insert(
                "",
                "end",
                iid=str(i),
                values=(i, name, fans, "是" if unlocked else "否"),
            )

    def _games_owner_filter(self) -> str:
        value = getattr(self, "games_owner_var", None)
        if value is None:
            return "player"
        owner = value.get()
        return owner if owner in ("player", "ai", "all") else "player"

    def _refresh_games(self) -> None:
        if self.data is None:
            return
        if not hasattr(self, "games_tree"):
            return
        for item in self.games_tree.get_children():
            self.games_tree.delete(item)
        owner = self._games_owner_filter()
        all_games = mgt2.list_games(self.data, owner=owner)
        query = ""
        if getattr(self, "games_search_var", None) is not None:
            query = self.games_search_var.get().strip().lower()
        if query:
            self._listed_games = [
                g
                for g in all_games
                if query in (g.name or "").lower()
                or query in (g.parent or "").lower()
                or query in (g.publisher_name or "").lower()
            ]
        else:
            self._listed_games = all_games
        for g in self._listed_games:
            score = "/".join(str(x) for x in g.scores) if g.scores else ""
            self.games_tree.insert(
                "",
                "end",
                iid=str(g.index),
                values=(
                    g.index,
                    g.year,
                    g.month,
                    g.status_label,
                    g.publisher_name or "—",
                    g.type_label,
                    g.name,
                    g.parent or "—",
                    score,
                ),
            )
        label = {"player": "本公司", "ai": "AI公司", "all": "全部"}.get(owner, owner)
        if query:
            self.status_var.set(
                f"{label}游戏：显示 {len(self._listed_games)} / {len(all_games)} 款"
            )
        else:
            self.status_var.set(f"{label}游戏：{len(self._listed_games)} 款")

    def edit_selected_game(self) -> None:
        if self.data is None:
            return
        sel = self.games_tree.selection()
        if not sel:
            messagebox.showinfo(APP_TITLE, "请先选择一款游戏")
            return
        idx = int(sel[0])
        games = getattr(self, "_listed_games", None) or mgt2.list_games(
            self.data, owner=self._games_owner_filter()
        )
        current = next((g for g in games if g.index == idx), None)
        if current is None:
            messagebox.showerror(APP_TITLE, "未找到该游戏")
            return

        win = tk.Toplevel(self)
        win.title("编辑游戏")
        win.transient(self)
        win.grab_set()

        form = ttk.Frame(win, padding=12)
        form.pack(fill="both", expand=True)

        ttk.Label(form, text="发行商").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Label(form, text=current.publisher_name or "—").grid(
            row=0, column=1, sticky="w", pady=4
        )

        ttk.Label(form, text="游戏名").grid(row=1, column=0, sticky="w", pady=4)
        name_var = tk.StringVar(value=current.name)
        name_entry = ttk.Entry(form, textvariable=name_var, width=42)
        name_entry.grid(row=1, column=1, sticky="we", pady=4)
        name_entry.focus_set()
        name_entry.selection_range(0, "end")

        ttk.Label(form, text="类型").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Label(form, text=current.genre_name or "无").grid(
            row=2, column=1, sticky="w", pady=4
        )
        ttk.Label(form, text="子类型").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Label(form, text=current.subgenre_name or "无").grid(
            row=3, column=1, sticky="w", pady=4
        )
        ttk.Label(form, text="主题").grid(row=4, column=0, sticky="w", pady=4)
        ttk.Label(form, text=current.theme_name or "无").grid(
            row=4, column=1, sticky="w", pady=4
        )
        ttk.Label(form, text="副主题").grid(row=5, column=0, sticky="w", pady=4)
        ttk.Label(form, text=current.subtheme_name or "无").grid(
            row=5, column=1, sticky="w", pady=4
        )

        ttk.Label(form, text="状态").grid(row=6, column=0, sticky="w", pady=4)
        status_keys = ["dev", "market", "off"]
        status_labels = [mgt2.GAME_STATUS_LABELS[k] for k in status_keys]
        status_var = tk.StringVar(
            value=mgt2.GAME_STATUS_LABELS.get(current.status, "下架")
        )
        status_box = ttk.Combobox(
            form, textvariable=status_var, values=status_labels, state="readonly", width=16
        )
        status_box.grid(row=6, column=1, sticky="w", pady=4)

        ttk.Label(form, text="评分").grid(row=7, column=0, sticky="nw", pady=4)
        score_frame = ttk.Frame(form)
        score_frame.grid(row=7, column=1, sticky="w", pady=4)
        score_vars: list[tk.StringVar] = []
        cur_scores = list(current.scores) + [0] * 5
        for i, label in enumerate(mgt2.GAME_REVIEW_LABELS):
            ttk.Label(score_frame, text=label).grid(row=0, column=i, padx=(0, 8))
            var = tk.StringVar(value=str(int(cur_scores[i])))
            score_vars.append(var)
            ttk.Entry(score_frame, textvariable=var, width=5).grid(
                row=1, column=i, padx=(0, 8), sticky="w"
            )
        ttk.Label(score_frame, text="每项 0~100").grid(
            row=2, column=0, columnspan=5, sticky="w", pady=(4, 0)
        )

        ttk.Label(form, text="作品类型").grid(row=8, column=0, sticky="w", pady=4)
        type_keys = ["new", "sequel", "spinoff", "addon", "standalone_addon"]
        type_labels = [mgt2.GAME_TYPE_LABELS[k] for k in type_keys]
        type_var = tk.StringVar(value=mgt2.GAME_TYPE_LABELS.get(current.game_type, "新作"))
        type_box = ttk.Combobox(
            form, textvariable=type_var, values=type_labels, state="readonly", width=20
        )
        type_box.grid(row=8, column=1, sticky="w", pady=4)

        # Parent choices: all games in save (AI sequels often point at AI parents)
        all_games = mgt2.list_games(self.data, owner="all")
        parent_choices = [("（无）", None)]
        for g in all_games:
            if g.index == idx:
                continue
            tag = g.publisher_name or "?"
            parent_choices.append((f"[{g.index}] {g.name} ({tag})", g.index))
        parent_labels = [c[0] for c in parent_choices]
        parent_var = tk.StringVar(value="（无）")
        if current.parent_index is not None:
            for label, pidx in parent_choices:
                if pidx == current.parent_index:
                    parent_var.set(label)
                    break
        elif current.parent:
            # name known but index unresolved — keep textual hint
            parent_var.set(f"（当前：{current.parent}）")
            parent_labels = [parent_var.get()] + parent_labels

        ttk.Label(form, text="母作").grid(row=9, column=0, sticky="w", pady=4)
        parent_box = ttk.Combobox(
            form, textvariable=parent_var, values=parent_labels, state="readonly", width=40
        )
        parent_box.grid(row=9, column=1, sticky="we", pady=4)

        ttk.Label(form, text="简介").grid(row=10, column=0, sticky="nw", pady=4)
        ttk.Label(
            form,
            text=(current.description.strip() if current.description else "（无）"),
            wraplength=420,
            justify="left",
        ).grid(row=10, column=1, sticky="w", pady=4)

        tip = ttk.Label(
            form,
            text="DLC / 独立DLC / 续作 / 衍生作 建议指定母作；新作可留空。类型/主题/简介仅显示，不可改。",
            wraplength=420,
        )
        tip.grid(row=11, column=0, columnspan=2, sticky="w", pady=(8, 0))
        form.columnconfigure(1, weight=1)

        def ok() -> None:
            new_name = name_var.get().strip()
            if not new_name:
                messagebox.showerror(APP_TITLE, "新名称不能为空", parent=win)
                return
            label_to_key = {mgt2.GAME_TYPE_LABELS[k]: k for k in type_keys}
            new_type = label_to_key.get(type_var.get())
            if not new_type:
                messagebox.showerror(APP_TITLE, "请选择有效类型", parent=win)
                return
            status_to_key = {mgt2.GAME_STATUS_LABELS[k]: k for k in status_keys}
            new_status = status_to_key.get(status_var.get())
            if not new_status:
                messagebox.showerror(APP_TITLE, "请选择有效状态", parent=win)
                return
            try:
                new_scores = [int(float(v.get().strip())) for v in score_vars]
            except ValueError:
                messagebox.showerror(APP_TITLE, "评分请输入 0~100 的整数", parent=win)
                return
            selected_parent = None
            for label, pidx in parent_choices:
                if label == parent_var.get():
                    selected_parent = pidx
                    break
            # If user kept unresolved textual current parent and didn't pick, leave parent as-is
            leave_parent = parent_var.get().startswith("（当前：")
            try:
                if new_name != current.name:
                    mgt2.rename_studio_game(
                        self.data,
                        idx,
                        new_name,
                        update_parent_refs=bool(self.update_parent_refs_var.get()),
                    )
                if new_type != current.game_type:
                    mgt2.set_game_type(self.data, idx, new_type)
                if new_type == "new":
                    mgt2.set_game_parent(self.data, idx, None)
                elif not leave_parent:
                    mgt2.set_game_parent(self.data, idx, selected_parent)
                if new_scores != list(current.scores):
                    mgt2.set_game_scores(self.data, idx, new_scores)
                if new_status != current.status:
                    mgt2.set_game_status(self.data, idx, new_status)
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"保存失败：{e}", parent=win)
                return
            self._refresh_games()
            if self.games_tree.exists(str(idx)):
                self.games_tree.selection_set(str(idx))
                self.games_tree.see(str(idx))
            self.status_var.set(
                f"已更新游戏：{new_name}（{mgt2.GAME_STATUS_LABELS[new_status]} / "
                f"{mgt2.GAME_TYPE_LABELS[new_type]}）"
            )
            win.destroy()

        btns = ttk.Frame(form)
        btns.grid(row=12, column=0, columnspan=2, pady=12)
        ttk.Button(btns, text="确定", command=ok).pack(side="left", padx=6)
        ttk.Button(btns, text="取消", command=win.destroy).pack(side="left", padx=6)
        win.bind("<Escape>", lambda _e: win.destroy())
        win.minsize(560, 560)

    def _refresh_platforms(self) -> None:
        if self.data is None:
            return
        for item in self.platforms_tree.get_children():
            self.platforms_tree.delete(item)
        player_only = bool(self.platform_player_only_var.get())
        platforms = mgt2.list_platforms(self.data, player_only=player_only)
        for p in platforms:
            owner = "本公司" if p.is_player else str(p.owner_id)
            self.platforms_tree.insert(
                "",
                "end",
                iid=str(p.index),
                values=(
                    p.index,
                    p.year,
                    p.month,
                    p.type_label,
                    p.name,
                    p.manufacturer,
                    owner,
                ),
            )
        self.status_var.set(f"主机列表：{len(platforms)} 台")

    def _refresh_engines(self) -> None:
        if self.data is None:
            return
        for item in self.engines_tree.get_children():
            self.engines_tree.delete(item)
        player_only = bool(self.engine_player_only_var.get())
        self._listed_engines = mgt2.list_engines(self.data, player_only=player_only)
        for e in self._listed_engines:
            self.engines_tree.insert(
                "",
                "end",
                iid=str(e.index),
                values=(
                    e.index,
                    e.year,
                    e.month,
                    e.ownership_label,
                    f"{e.features_on}/{e.feature_count}",
                    e.name,
                ),
            )
        self.status_var.set(f"引擎：{len(self._listed_engines)} 个")

    def edit_selected_engine(self) -> None:
        if self.data is None:
            return
        sel = self.engines_tree.selection()
        if not sel:
            messagebox.showinfo(APP_TITLE, "请先选择一个引擎")
            return
        idx = int(sel[0])
        engines = getattr(self, "_listed_engines", None) or mgt2.list_engines(self.data)
        current = next((e for e in engines if e.index == idx), None)
        if current is None:
            # may be filtered out; reload full list lookup
            current = next(
                (e for e in mgt2.list_engines(self.data, player_only=False) if e.index == idx),
                None,
            )
        if current is None:
            messagebox.showerror(APP_TITLE, "未找到该引擎")
            return

        win = tk.Toplevel(self)
        win.title("编辑引擎")
        win.transient(self)
        win.grab_set()
        win.minsize(560, 520)

        form = ttk.Frame(win, padding=12)
        form.pack(fill="both", expand=True)

        ttk.Label(form, text="引擎名").grid(row=0, column=0, sticky="w", pady=4)
        name_var = tk.StringVar(value=current.name)
        name_entry = ttk.Entry(form, textvariable=name_var, width=42)
        name_entry.grid(row=0, column=1, sticky="we", pady=4)
        name_entry.focus_set()
        name_entry.selection_range(0, "end")

        ttk.Label(form, text="拥有状态").grid(row=1, column=0, sticky="w", pady=4)
        own_keys = ["owned_dev", "purchased", "none"]
        own_labels = [mgt2.ENGINE_OWNERSHIP_LABELS[k] for k in own_keys]
        own_var = tk.StringVar(
            value=mgt2.ENGINE_OWNERSHIP_LABELS.get(current.ownership, "未拥有")
        )
        own_box = ttk.Combobox(
            form, textvariable=own_var, values=own_labels, state="readonly", width=16
        )
        own_box.grid(row=1, column=1, sticky="w", pady=4)

        ttk.Label(form, text="已装特性").grid(row=2, column=0, sticky="nw", pady=4)
        feat_wrap = ttk.Frame(form)
        feat_wrap.grid(row=2, column=1, sticky="nsew", pady=4)
        feat_canvas = tk.Canvas(feat_wrap, highlightthickness=0, height=280)
        feat_scroll = ttk.Scrollbar(feat_wrap, orient="vertical", command=feat_canvas.yview)
        feat_inner = ttk.Frame(feat_canvas)
        feat_inner.bind(
            "<Configure>",
            lambda e: feat_canvas.configure(scrollregion=feat_canvas.bbox("all")),
        )
        feat_canvas.create_window((0, 0), window=feat_inner, anchor="nw")
        feat_canvas.configure(yscrollcommand=feat_scroll.set)
        feat_canvas.pack(side="left", fill="both", expand=True)
        feat_scroll.pack(side="right", fill="y")

        def _wheel(event: tk.Event) -> None:
            feat_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        feat_canvas.bind("<Enter>", lambda _e: feat_canvas.bind_all("<MouseWheel>", _wheel))
        feat_canvas.bind("<Leave>", lambda _e: feat_canvas.unbind_all("<MouseWheel>"))

        feature_names = mgt2.engine_feature_names(self.data)
        feature_vars: list[tk.BooleanVar] = []
        for i, enabled in enumerate(current.features):
            label = feature_names[i] if i < len(feature_names) and feature_names[i] else f"#{i}"
            var = tk.BooleanVar(value=bool(enabled))
            feature_vars.append(var)
            ttk.Checkbutton(feat_inner, text=f"[{i}] {label}", variable=var).pack(
                anchor="w"
            )

        feat_btns = ttk.Frame(form)
        feat_btns.grid(row=3, column=1, sticky="w")

        def select_all_feats(value: bool) -> None:
            for v in feature_vars:
                v.set(value)

        ttk.Button(feat_btns, text="全选", command=lambda: select_all_feats(True)).pack(
            side="left"
        )
        ttk.Button(feat_btns, text="全不选", command=lambda: select_all_feats(False)).pack(
            side="left", padx=(6, 0)
        )

        tip = ttk.Label(
            form,
            text="保存后特性开发中标记会被清掉（已勾选的项）。请先关闭游戏再写档。",
            wraplength=420,
        )
        tip.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        form.columnconfigure(1, weight=1)
        form.rowconfigure(2, weight=1)

        def ok() -> None:
            new_name = name_var.get().strip()
            if not new_name:
                messagebox.showerror(APP_TITLE, "引擎名不能为空", parent=win)
                return
            label_to_key = {mgt2.ENGINE_OWNERSHIP_LABELS[k]: k for k in own_keys}
            ownership = label_to_key.get(own_var.get())
            if not ownership:
                messagebox.showerror(APP_TITLE, "请选择拥有状态", parent=win)
                return
            features = [bool(v.get()) for v in feature_vars]
            try:
                if new_name != current.name:
                    mgt2.rename_engine(self.data, idx, new_name)
                if ownership != current.ownership:
                    mgt2.set_engine_ownership(self.data, idx, ownership)
                if features != list(current.features):
                    mgt2.set_engine_features(self.data, idx, features)
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"保存失败：{e}", parent=win)
                return
            self._refresh_engines()
            if self.engines_tree.exists(str(idx)):
                self.engines_tree.selection_set(str(idx))
                self.engines_tree.see(str(idx))
            self.status_var.set(
                f"已更新引擎：{new_name}（{mgt2.ENGINE_OWNERSHIP_LABELS[ownership]}）"
            )
            win.destroy()

        btns = ttk.Frame(form)
        btns.grid(row=5, column=0, columnspan=2, pady=12)
        ttk.Button(btns, text="确定", command=ok).pack(side="left", padx=6)
        ttk.Button(btns, text="取消", command=win.destroy).pack(side="left", padx=6)
        win.bind("<Escape>", lambda _e: win.destroy())

    def rename_selected_platform(self) -> None:
        if self.data is None:
            return
        sel = self.platforms_tree.selection()
        if not sel:
            messagebox.showinfo(APP_TITLE, "请先选择一台主机")
            return
        idx = int(sel[0])
        old_name = str(self.platforms_tree.set(sel[0], "name"))
        win = tk.Toplevel(self)
        win.title("修改主机名")
        win.transient(self)
        win.grab_set()
        ttk.Label(win, text=f"原名称：{old_name}").pack(padx=12, pady=(12, 4), anchor="w")
        var = tk.StringVar(value=old_name)
        entry = ttk.Entry(win, textvariable=var, width=40)
        entry.pack(padx=12, pady=4)
        entry.focus_set()
        entry.selection_range(0, "end")

        def ok() -> None:
            new_name = var.get().strip()
            if not new_name:
                messagebox.showerror(APP_TITLE, "新名称不能为空", parent=win)
                return
            if new_name == old_name:
                win.destroy()
                return
            try:
                report = mgt2.rename_platform(self.data, idx, new_name)
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"改名失败：{e}", parent=win)
                return
            self._refresh_platforms()
            if self.platforms_tree.exists(str(idx)):
                self.platforms_tree.selection_set(str(idx))
                self.platforms_tree.see(str(idx))
            self.status_var.set(
                f"主机已改名：{old_name} → {new_name}（写入槽位 {report.get('slot', '?')}）"
            )
            win.destroy()

        btns = ttk.Frame(win)
        btns.pack(pady=12)
        ttk.Button(btns, text="确定", command=ok).pack(side="left", padx=6)
        ttk.Button(btns, text="取消", command=win.destroy).pack(side="left", padx=6)
        win.bind("<Return>", lambda _e: ok())
        win.bind("<Escape>", lambda _e: win.destroy())

    def _refresh_employees(self) -> None:
        assert self.data is not None
        keep = self._selected_emp_index
        self.emp_list.delete(0, "end")
        self._employees = mgt2.list_employees(self.data)
        for emp in self._employees:
            self.emp_list.insert("end", f"[{emp.index}] {emp.name}")
        if not self._employees:
            self._selected_emp_index = None
            return
        idx = keep if keep is not None and 0 <= keep < len(self._employees) else 0
        self.emp_list.selection_clear(0, "end")
        self.emp_list.selection_set(idx)
        self.emp_list.activate(idx)
        self.emp_list.see(idx)
        self._show_employee(idx)

    def _show_employee(self, index: int) -> None:
        if index < 0 or index >= len(self._employees):
            self._selected_emp_index = None
            return
        self._selected_emp_index = index
        emp = self._employees[index]
        self.emp_name_var.set(emp.name)
        self.emp_mot_var.set(str(emp.motivation))
        for i, var in enumerate(self.skill_vars):
            var.set(str(emp.skills[i] if i < len(emp.skills) else 0))
        for i, var in enumerate(self.perk_vars):
            var.set(bool(emp.perks[i]) if i < len(emp.perks) else False)

    def _on_emp_select(self, _evt=None) -> None:
        sel = self.emp_list.curselection()
        if not sel:
            return
        self._show_employee(int(sel[0]))

    def _current_emp_index(self) -> int | None:
        sel = self.emp_list.curselection()
        if sel:
            self._selected_emp_index = int(sel[0])
            return self._selected_emp_index
        if self._selected_emp_index is not None and 0 <= self._selected_emp_index < len(
            self._employees
        ):
            return self._selected_emp_index
        return None

    # ----- actions -----
    def _bump_money(self, delta: int) -> None:
        try:
            cur = int(float(self.money_var.get().replace(",", "").strip() or "0"))
        except ValueError:
            cur = 0
        self.money_var.set(str(cur + delta))

    def apply_all_fans(self) -> None:
        if self.data is None:
            return
        try:
            fans = int(float(self.all_fans_var.get().strip()))
        except ValueError:
            messagebox.showerror(APP_TITLE, "粉丝数无效")
            return
        mgt2.set_all_genre_fans(self.data, fans)
        self._refresh_fans()
        self.status_var.set(f"已将全部类型粉丝设为 {fans}")

    def unlock_all_genres(self) -> None:
        if self.data is None:
            return
        n = mgt2.set_all_bool(self.data, "genres_UNLOCK", True)
        self._refresh_fans()
        self.status_var.set(f"已解锁类型，变更 {n} 项")

    def _edit_fans_row(self, _evt=None) -> None:
        if self.data is None:
            return
        sel = self.fans_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        name, fans, _ = mgt2.genre_rows(self.data)[idx]
        win = tk.Toplevel(self)
        win.title(f"修改粉丝 — {name}")
        win.transient(self)
        var = tk.StringVar(value=str(fans))
        ttk.Label(win, text=f"{name} 粉丝数").pack(padx=12, pady=(12, 4))
        ttk.Entry(win, textvariable=var, width=16).pack(padx=12)
        def ok():
            try:
                mgt2.set_genre_fans(self.data, idx, int(float(var.get().strip())))
            except ValueError:
                messagebox.showerror(APP_TITLE, "请输入数字", parent=win)
                return
            self._refresh_fans()
            win.destroy()
        ttk.Button(win, text="确定", command=ok).pack(pady=12)

    def apply_employee(self) -> None:
        if self.data is None:
            return
        idx = self._current_emp_index()
        if idx is None:
            messagebox.showinfo(APP_TITLE, "请先选择员工")
            return
        try:
            skills = [float(v.get()) for v in self.skill_vars]
            mot = float(self.emp_mot_var.get())
        except ValueError:
            messagebox.showerror(APP_TITLE, "动力/能力请输入数字")
            return
        perks = [bool(v.get()) for v in self.perk_vars]
        # pad to full perk stride
        while len(perks) < mgt2.CHAR_PERK_STRIDE:
            perks.append(False)
        emp = mgt2.Employee(
            index=idx,
            name=self.emp_name_var.get(),
            motivation=mot,
            skills=skills,
            perks=perks,
        )
        true_n = sum(1 for v in emp.perks if v)
        if true_n > mgt2.SAFE_PERK_LIMIT:
            if messagebox.askyesno(
                APP_TITLE,
                f"当前勾选了 {true_n} 个特质，建议不超过 {mgt2.SAFE_PERK_LIMIT} 个。\n"
                f"是否自动只保留前 {mgt2.SAFE_PERK_LIMIT} 个？\n"
                "选“否”将按你勾选的全部写入（可能有风险）。",
            ):
                mgt2.clamp_employee_perks(emp, mgt2.SAFE_PERK_LIMIT)
        mgt2.write_employee(self.data, emp)
        self._selected_emp_index = idx
        self._refresh_employees()
        self.status_var.set(f"已写回员工：{emp.name}")

    def max_employees(self) -> None:
        if self.data is None:
            return
        n = mgt2.max_all_employees(self.data, all_perks=False)
        self._refresh_employees()
        self.status_var.set(f"已强化 {n} 名员工能力")

    def max_employees_perks(self) -> None:
        if self.data is None:
            return
        n = mgt2.max_all_employees(self.data, all_perks=True)
        self._refresh_employees()
        self.status_var.set(f"已强化 {n} 名员工能力与特质")

    def _current_unlock_category(self) -> str:
        keys = getattr(self, "_unlock_cat_keys", [])
        if not keys:
            return "genres"
        sel = self.unlock_cat_list.curselection()
        idx = int(sel[0]) if sel else 0
        if idx < 0 or idx >= len(keys):
            idx = 0
        return keys[idx]

    def _refresh_unlock_list(self) -> None:
        if not hasattr(self, "unlock_tree"):
            return
        for item in self.unlock_tree.get_children():
            self.unlock_tree.delete(item)
        self._unlock_items = []
        if self.data is None:
            self.unlock_count_var.set("")
            return
        category = self._current_unlock_category()
        try:
            items = mgt2.list_unlock_items(self.data, category)
        except Exception as e:
            self.unlock_count_var.set("")
            self.status_var.set(f"读取解锁列表失败：{e}")
            return
        filt = self.unlock_filter_var.get()
        unlocked_n = sum(1 for x in items if x.unlocked)
        locked_n = len(items) - unlocked_n
        shown = 0
        for item in items:
            if filt == "locked" and item.unlocked:
                continue
            if filt == "unlocked" and not item.unlocked:
                continue
            status = "已解锁" if item.unlocked else "未解锁"
            self.unlock_tree.insert(
                "",
                "end",
                iid=f"{item.category}:{item.index}",
                values=(item.index, item.name, status),
            )
            self._unlock_items.append(item)
            shown += 1
        label = dict(mgt2.UNLOCK_CATEGORIES).get(category, category)
        self.unlock_count_var.set(f"{label}：已解锁 {unlocked_n} / 未解锁 {locked_n}（显示 {shown}）")

    def unlock_selected_items(self) -> None:
        if self.data is None:
            return
        sel = self.unlock_tree.selection()
        if not sel:
            messagebox.showinfo(APP_TITLE, "请先选择要解锁的项")
            return
        changed = 0
        names: list[str] = []
        for iid in sel:
            try:
                category, idx_s = iid.split(":", 1)
                idx = int(idx_s)
            except Exception:
                continue
            before = next(
                (x for x in self._unlock_items if x.category == category and x.index == idx),
                None,
            )
            if before is not None and before.unlocked:
                continue
            try:
                mgt2.unlock_item(self.data, category, idx)
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"解锁失败：{e}")
                return
            changed += 1
            if before is not None:
                names.append(before.name)
        self._refresh_unlock_list()
        self._refresh_fans()
        if changed:
            shown = "、".join(names[:3])
            if len(names) > 3:
                shown += f" 等 {changed} 项"
            self._log_report("逐项解锁", {"count": changed})
            self.status_var.set(f"已解锁：{shown}" if shown else f"已解锁 {changed} 项")
        else:
            self.status_var.set("选中项均已解锁")

    def unlock_current_category(self) -> None:
        if self.data is None:
            return
        category = self._current_unlock_category()
        label = dict(mgt2.UNLOCK_CATEGORIES).get(category, category)
        n = mgt2.unlock_category(self.data, category)
        self._refresh_unlock_list()
        self._refresh_fans()
        self._log_report(f"解锁分类 {label}", {"unlocked": n})
        self.status_var.set(f"已解锁「{label}」中的 {n} 项")

    def do_unlock_all(self) -> None:
        if self.data is None:
            return
        report = mgt2.unlock_all_content(self.data)
        self._refresh_fans()
        self._refresh_unlock_list()
        self._log_report("一键全解锁", report)
        self.status_var.set("已执行一键全解锁 + 完成研究")

    def do_finish_research(self) -> None:
        if self.data is None:
            return
        report = {}
        for key in (
            "themes_RES_POINTS_LEFT",
            "genres_RES_POINTS_LEFT",
            "gameplayFeatures_RES_POINTS_LEFT",
            "engineFeatures_RES_POINTS_LEFT",
            "hardware_RES_POINTS_LEFT",
            "hardFeat_RES_POINTS_LEFT",
            "fS->RES_POINTS_LEFT",
        ):
            report[key] = mgt2.set_all_number(self.data, key, 0)
        self._refresh_unlock_list()
        self._log_report("完成研究", report)
        self.status_var.set("已清零全部研究剩余点数")

    def do_unlock_buildings(self) -> None:
        if self.data is None:
            return
        n = mgt2.set_all_bool(self.data, "buildings", True)
        self._log_report("解锁建筑", {"buildings": n})
        self.status_var.set(f"已解锁建筑，变更 {n} 项")

    def _log_report(self, title: str, report: dict[str, int]) -> None:
        if not hasattr(self, "unlock_log"):
            return
        self.unlock_log.insert("end", f"=== {title} ===\n")
        for k, v in report.items():
            self.unlock_log.insert("end", f"  {k}: {v}\n")
        self.unlock_log.insert("end", "\n")
        self.unlock_log.see("end")


def main() -> None:
    app = SaveEditorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
