# -*- coding: utf-8 -*-
"""Standalone memory backend for BloonsTD6.exe (no MelonLoader / Mods)."""
from __future__ import annotations

import ctypes
import json
import struct
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from game_detect import find_game_processes

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_OPERATION = 0x0008
PROCESS_ALL = PROCESS_QUERY_INFORMATION | PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION

MEM_COMMIT = 0x1000
PAGE_READABLE = {
    0x02,
    0x04,
    0x08,
    0x20,
    0x40,
    0x80,
}

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wintypes.DWORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wintypes.DWORD),
        ("Protect", wintypes.DWORD),
        ("Type", wintypes.DWORD),
    ]


kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.ReadProcessMemory.argtypes = [
    wintypes.HANDLE,
    wintypes.LPCVOID,
    wintypes.LPVOID,
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
kernel32.ReadProcessMemory.restype = wintypes.BOOL
kernel32.WriteProcessMemory.argtypes = [
    wintypes.HANDLE,
    wintypes.LPVOID,
    wintypes.LPCVOID,
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
kernel32.WriteProcessMemory.restype = wintypes.BOOL
kernel32.VirtualQueryEx.argtypes = [
    wintypes.HANDLE,
    wintypes.LPCVOID,
    ctypes.POINTER(MEMORY_BASIC_INFORMATION),
    ctypes.c_size_t,
]
kernel32.VirtualQueryEx.restype = ctypes.c_size_t


@dataclass
class MemStatus:
    ok: bool
    game_running: bool = False
    pid: int | None = None
    cash: float | None = None
    address: int | None = None
    lock_enabled: bool = False
    lock_amount: float | None = None
    message: str = ""
    locating: bool = False
    candidates: int = 0


class MemoryBackend:
    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path
        self._handle: int | None = None
        self._pid: int | None = None
        self._cash_addr: int | None = None
        self._lock_enabled = False
        self._lock_amount = 999999.0
        self._scan_candidates: list[int] = []
        self._watch_snapshot: dict[int, float] = {}
        self._locating = False
        self._load_config()

    @property
    def has_address(self) -> bool:
        return self._cash_addr is not None

    @property
    def locating(self) -> bool:
        return self._locating

    def close(self) -> None:
        if self._handle:
            kernel32.CloseHandle(self._handle)
        self._handle = None
        self._pid = None
        self._locating = False
        self._watch_snapshot = {}

    def clear_address(self) -> None:
        self._cash_addr = None
        self._locating = False
        self._scan_candidates = []
        self._watch_snapshot = {}
        self._save_config()

    def _load_config(self) -> None:
        if not self.config_path.exists():
            self._save_config()
            return
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        # Do not restore absolute addresses across runs — they go stale.
        # Keep only lock preference.
        if "lock_amount" in data:
            try:
                self._lock_amount = float(data["lock_amount"])
            except (TypeError, ValueError):
                pass

    def _save_config(self) -> None:
        payload = {
            "lock_amount": self._lock_amount,
            "note": "现金地址每局都会变，不持久化；本局内定位一次即可连点使用。",
        }
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def ensure_process(self) -> MemStatus:
        procs = find_game_processes()
        if not procs:
            self.close()
            self._cash_addr = None
            return MemStatus(ok=False, game_running=False, message="游戏未运行")

        pid = procs[0].pid
        if self._handle and self._pid == pid:
            return MemStatus(ok=True, game_running=True, pid=pid, address=self._cash_addr)

        # New process instance — old address is useless.
        self.close()
        self._cash_addr = None
        handle = kernel32.OpenProcess(PROCESS_ALL, False, pid)
        if not handle:
            return MemStatus(
                ok=False,
                game_running=True,
                pid=pid,
                message="无法打开进程（请右键「以管理员身份运行」）",
            )
        self._handle = int(handle)
        self._pid = pid
        return MemStatus(ok=True, game_running=True, pid=pid, address=self._cash_addr)

    def status(self) -> MemStatus:
        base = self.ensure_process()
        if not base.ok:
            return MemStatus(
                ok=False,
                game_running=base.game_running,
                pid=base.pid,
                message=base.message,
                locating=self._locating,
                candidates=len(self._scan_candidates),
            )

        cash = None
        if self._cash_addr:
            cash = self.read_cash()
            if cash is None:
                # Address died (left match / GC) — force re-locate next action.
                self._cash_addr = None
            elif self._lock_enabled:
                self.write_cash(self._lock_amount)
                cash = self._lock_amount

        return MemStatus(
            ok=True,
            game_running=True,
            pid=self._pid,
            cash=cash,
            address=self._cash_addr,
            lock_enabled=self._lock_enabled,
            lock_amount=self._lock_amount,
            message="定位中…" if self._locating else ("ok" if cash is not None else "待定位"),
            locating=self._locating,
            candidates=len(self._scan_candidates),
        )

    def read_cash(self) -> float | None:
        if not self._handle or not self._cash_addr:
            return None
        raw = self._read(self._cash_addr, 8)
        if raw is None:
            return None
        try:
            value = struct.unpack("<d", raw)[0]
        except struct.error:
            return None
        if value != value or value < 0 or value > 1e15:  # NaN / nonsense
            return None
        return value

    def write_cash(self, amount: float) -> bool:
        if not self._handle or not self._cash_addr:
            return False
        return self._write(self._cash_addr, struct.pack("<d", float(amount)))

    def add_cash(self, amount: float) -> MemStatus:
        st = self.ensure_process()
        if not st.ok:
            return st
        if not self._cash_addr:
            return MemStatus(ok=False, game_running=True, pid=self._pid, message="need_locate")
        cur = self.read_cash()
        if cur is None:
            self._cash_addr = None
            return MemStatus(ok=False, game_running=True, pid=self._pid, message="need_locate")
        if not self.write_cash(cur + float(amount)):
            return MemStatus(ok=False, game_running=True, pid=self._pid, address=self._cash_addr, message="写入失败")
        return _with_msg(self.status(), "已加钱")

    def set_cash(self, amount: float) -> MemStatus:
        st = self.ensure_process()
        if not st.ok:
            return st
        if not self._cash_addr:
            return MemStatus(ok=False, game_running=True, pid=self._pid, message="need_locate")
        if not self.write_cash(float(amount)):
            self._cash_addr = None
            return MemStatus(ok=False, game_running=True, pid=self._pid, message="need_locate")
        if self._lock_enabled:
            self._lock_amount = float(amount)
            self._save_config()
        return _with_msg(self.status(), "已设钱")

    def set_lock(self, enabled: bool, amount: float | None = None) -> MemStatus:
        st = self.ensure_process()
        if not st.ok:
            return st
        if enabled and not self._cash_addr:
            return MemStatus(ok=False, game_running=True, pid=self._pid, message="need_locate")
        self._lock_enabled = bool(enabled)
        if amount is not None:
            self._lock_amount = float(amount)
        elif enabled:
            cur = self.read_cash()
            if cur is not None:
                self._lock_amount = cur
        if enabled:
            self.write_cash(self._lock_amount)
        self._save_config()
        return _with_msg(self.status(), "锁钱已开" if enabled else "锁钱已关")

    def start_auto_locate(self, current_cash: float, max_hits: int = 12000) -> MemStatus:
        """One-shot start: scan once, then auto-filter when in-game cash changes."""
        st = self.ensure_process()
        if not st.ok or not self._handle:
            return st

        hits = list(self._scan_exact(struct.pack("<d", float(current_cash)), max_hits=max_hits))
        self._scan_candidates = hits
        if not hits:
            self._locating = False
            self._watch_snapshot = {}
            return MemStatus(
                ok=False,
                game_running=True,
                pid=self._pid,
                message="没扫到，确认已进关卡且现金数字填对",
                locating=False,
                candidates=0,
            )

        if len(hits) == 1:
            self._cash_addr = hits[0]
            self._locating = False
            self._watch_snapshot = {}
            return MemStatus(
                ok=True,
                game_running=True,
                pid=self._pid,
                address=self._cash_addr,
                cash=current_cash,
                message="已定位",
                locating=False,
                candidates=1,
            )

        self._cash_addr = None
        self._locating = True
        self._watch_snapshot = {addr: float(current_cash) for addr in hits}
        return MemStatus(
            ok=True,
            game_running=True,
            pid=self._pid,
            message="请在游戏里放个塔或升级一次，我会自动完成定位",
            locating=True,
            candidates=len(hits),
        )

    def tick_auto_locate(self) -> MemStatus | None:
        """Call periodically while locating. Returns status when finished/failed, else None."""
        if not self._locating or not self._handle:
            return None

        changed: list[int] = []
        for addr in list(self._scan_candidates):
            raw = self._read(addr, 8)
            if raw is None:
                continue
            try:
                value = struct.unpack("<d", raw)[0]
            except struct.error:
                continue
            old = self._watch_snapshot.get(addr)
            if old is None:
                continue
            if abs(value - old) > 0.01:
                changed.append(addr)

        if not changed:
            return None

        self._scan_candidates = changed
        if len(changed) == 1:
            self._cash_addr = changed[0]
            self._locating = False
            self._watch_snapshot = {}
            return MemStatus(
                ok=True,
                game_running=True,
                pid=self._pid,
                address=self._cash_addr,
                cash=self.read_cash(),
                message="已自动定位",
                locating=False,
                candidates=1,
            )

        # Still multiple — keep watching the ones that moved.
        self._watch_snapshot = {}
        for addr in changed:
            raw = self._read(addr, 8)
            if raw is None:
                continue
            self._watch_snapshot[addr] = struct.unpack("<d", raw)[0]
        return MemStatus(
            ok=True,
            game_running=True,
            pid=self._pid,
            message="还在收窄，请再花/赚一点钱",
            locating=True,
            candidates=len(changed),
        )

    def cancel_locate(self) -> None:
        self._locating = False
        self._watch_snapshot = {}
        self._scan_candidates = []

    def _read(self, address: int, size: int) -> bytes | None:
        buf = (ctypes.c_char * size)()
        read = ctypes.c_size_t(0)
        ok = kernel32.ReadProcessMemory(
            self._handle, ctypes.c_void_p(address), buf, size, ctypes.byref(read)
        )
        if not ok or read.value != size:
            return None
        return bytes(buf)

    def _write(self, address: int, data: bytes) -> bool:
        buf = (ctypes.c_char * len(data)).from_buffer_copy(data)
        written = ctypes.c_size_t(0)
        ok = kernel32.WriteProcessMemory(
            self._handle, ctypes.c_void_p(address), buf, len(data), ctypes.byref(written)
        )
        return bool(ok and written.value == len(data))

    def _scan_exact(self, pattern: bytes, max_hits: int) -> Iterable[int]:
        assert self._handle
        address = 0
        mbi = MEMORY_BASIC_INFORMATION()
        hits = 0
        while hits < max_hits:
            got = kernel32.VirtualQueryEx(
                self._handle, ctypes.c_void_p(address), ctypes.byref(mbi), ctypes.sizeof(mbi)
            )
            if not got:
                break
            base = int(mbi.BaseAddress or 0)
            size = int(mbi.RegionSize or 0)
            protect = int(mbi.Protect or 0) & 0xFF
            if (
                mbi.State == MEM_COMMIT
                and size > 0
                and protect in PAGE_READABLE
                and size <= 64 * 1024 * 1024
            ):
                data = self._read(base, size)
                if data:
                    start = 0
                    while hits < max_hits:
                        idx = data.find(pattern, start)
                        if idx < 0:
                            break
                        if idx % 8 == 0:
                            yield base + idx
                            hits += 1
                        start = idx + 8
            next_addr = base + size
            if next_addr <= address:
                break
            address = next_addr


def _with_msg(st: MemStatus, message: str) -> MemStatus:
    return MemStatus(
        ok=st.ok,
        game_running=st.game_running,
        pid=st.pid,
        cash=st.cash,
        address=st.address,
        lock_enabled=st.lock_enabled,
        lock_amount=st.lock_amount,
        message=message,
        locating=st.locating,
        candidates=st.candidates,
    )
