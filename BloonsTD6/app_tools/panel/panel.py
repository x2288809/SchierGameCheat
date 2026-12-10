# -*- coding: utf-8 -*-
"""BTD6 修改器面板：通过游戏内桥接加钱/锁钱（开箱式操作）。"""
from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from ctypes import wintypes
from pathlib import Path
from tkinter import ttk

from cash_service import CashService
from memory_backend import MemoryBackend

APP_TITLE = "BTD6 Schier 修改器 v0.4"
POLL_MS = 600
HOTKEY_ID = 0x5342
MOD_NOREPEAT = 0x4000
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
VK_T = 0x54
WM_HOTKEY = 0x0312


def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL
user32.GetParent.argtypes = [wintypes.HWND]
user32.GetParent.restype = wintypes.HWND
user32.PeekMessageW.argtypes = [
    ctypes.POINTER(wintypes.MSG),
    wintypes.HWND,
    wintypes.UINT,
    wintypes.UINT,
    wintypes.UINT,
]
user32.PeekMessageW.restype = wintypes.BOOL


class ModifierApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("420x360+120+120")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.lift()
        self.focus_force()

        self.service = CashService(MemoryBackend(_app_dir() / "pointers.json"))
        self._topmost = True
        self._hwnd: int | None = None

        self._build_ui()
        self.btn_top.configure(text="置顶：开")
        self.after(50, self._setup_hotkey)
        self.after(200, self._poll)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=14)
        root.pack(fill="both", expand=True)

        status = ttk.LabelFrame(root, text="状态", padding=10)
        status.pack(fill="x", pady=(0, 10))
        self.lbl_game = ttk.Label(status, text="游戏：检测中…")
        self.lbl_game.pack(anchor="w")
        self.lbl_mode = ttk.Label(status, text="通道：—")
        self.lbl_mode.pack(anchor="w", pady=(4, 0))
        self.lbl_cash = ttk.Label(status, text="现金：—")
        self.lbl_cash.pack(anchor="w", pady=(4, 0))
        self.lbl_tip = ttk.Label(
            status,
            text="纯改内存对 BTD6 无效；需安装桥接后进关卡使用",
            foreground="#555",
            wraplength=380,
        )
        self.lbl_tip.pack(anchor="w", pady=(8, 0))

        money = ttk.LabelFrame(root, text="金钱", padding=10)
        money.pack(fill="x", pady=(0, 10))
        row = ttk.Frame(money)
        row.pack(fill="x")
        ttk.Label(row, text="金额").pack(side="left")
        self.var_amount = tk.StringVar(value="999999")
        ttk.Entry(row, textvariable=self.var_amount, width=14).pack(side="left", padx=(8, 8))
        ttk.Button(row, text="设为该金额", command=self._on_set, width=12).pack(side="left")

        row2 = ttk.Frame(money)
        row2.pack(fill="x", pady=(10, 0))
        ttk.Button(row2, text="加 100000", command=lambda: self._on_add(100000), width=12).pack(
            side="left"
        )
        ttk.Button(row2, text="加金额框", command=self._on_add_box, width=12).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(row2, text="一键满钱", command=lambda: self._run_set(999999), width=12).pack(
            side="left", padx=(8, 0)
        )

        lock = ttk.LabelFrame(root, text="锁定", padding=10)
        lock.pack(fill="x", pady=(0, 10))
        self.var_lock = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            lock,
            text="锁定金钱（买塔不掉钱）",
            variable=self.var_lock,
            command=self._on_lock_toggle,
        ).pack(anchor="w")

        foot = ttk.Frame(root)
        foot.pack(fill="x")
        self.btn_top = ttk.Button(foot, text="置顶：关", command=self.toggle_topmost, width=10)
        self.btn_top.pack(side="left")
        ttk.Label(foot, text="Ctrl+Shift+T", foreground="#888").pack(side="left", padx=(8, 0))
        self.lbl_msg = ttk.Label(foot, text="", foreground="#0a6")
        self.lbl_msg.pack(side="right")

    def _setup_hotkey(self) -> None:
        self.update_idletasks()
        hwnd = int(self.winfo_id())
        parent = user32.GetParent(hwnd)
        while parent:
            hwnd = int(parent)
            parent = user32.GetParent(hwnd)
        self._hwnd = hwnd
        if user32.RegisterHotKey(self._hwnd, HOTKEY_ID, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, VK_T):
            self._pump_hotkey()

    def _pump_hotkey(self) -> None:
        msg = wintypes.MSG()
        while user32.PeekMessageW(ctypes.byref(msg), self._hwnd, WM_HOTKEY, WM_HOTKEY, 0x0001):
            if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                self.toggle_topmost()
        self.after(80, self._pump_hotkey)

    def toggle_topmost(self) -> None:
        self._topmost = not self._topmost
        self.attributes("-topmost", self._topmost)
        self.btn_top.configure(text=f"置顶：{'开' if self._topmost else '关'}")

    def _poll(self) -> None:
        try:
            self._refresh()
        finally:
            self.after(POLL_MS, self._poll)

    def _refresh(self) -> None:
        st = self.service.status()
        if not st.game_running and st.mode == "none":
            self.lbl_game.configure(text="游戏：未运行")
            self.lbl_mode.configure(text="通道：—")
            self.lbl_cash.configure(text="现金：—")
            self.lbl_tip.configure(text="先启动游戏；若未装桥接，先运行「安装桥接.bat」")
            return

        self.lbl_game.configure(text="游戏：已运行")
        if st.mode == "bridge":
            self.lbl_mode.configure(text="通道：桥接（可用）")
            if st.cash is not None:
                self.lbl_cash.configure(
                    text=f"现金：{st.cash:,.0f}　锁钱：{'开' if st.lock_enabled else '关'}"
                )
            else:
                self.lbl_cash.configure(text="现金：—（进入关卡后显示）")
            self.lbl_tip.configure(
                text="已连接。进入关卡后可直接加钱 / 锁钱" if not st.in_game else "对局中，可直接操作"
            )
        else:
            self.lbl_mode.configure(text="通道：未连接桥接")
            self.lbl_cash.configure(text="现金：—")
            self.lbl_tip.configure(text=st.message)

        if bool(self.var_lock.get()) != st.lock_enabled and st.mode == "bridge":
            if self.focus_get() is None or str(self.focus_get()) == ".":
                self.var_lock.set(st.lock_enabled)

    def _parse_amount(self) -> float | None:
        text = (self.var_amount.get() or "").strip().replace(",", "")
        try:
            value = float(text)
        except ValueError:
            self.lbl_msg.configure(text="金额无效")
            return None
        if value < 0:
            self.lbl_msg.configure(text="金额不能为负")
            return None
        return value

    def _require_bridge(self) -> bool:
        st = self.service.status()
        if st.mode != "bridge":
            self.lbl_msg.configure(text="桥接未连接")
            self.lbl_tip.configure(
                text="请关闭游戏 → 运行 app_tools\\安装桥接.bat → 再开游戏进关卡"
            )
            return False
        if not st.in_game:
            self.lbl_msg.configure(text="请先进入关卡")
            return False
        return True

    def _on_add_box(self) -> None:
        amount = self._parse_amount()
        if amount is None:
            return
        self._on_add(amount)

    def _on_add(self, amount: float) -> None:
        if not self._require_bridge():
            return
        st = self.service.add_cash(amount)
        self.lbl_msg.configure(text=st.message or ("完成" if st.ok else "失败"))

    def _on_set(self) -> None:
        amount = self._parse_amount()
        if amount is None:
            return
        self._run_set(amount)

    def _run_set(self, amount: float) -> None:
        self.var_amount.set(f"{amount:.0f}")
        if not self._require_bridge():
            return
        st = self.service.set_cash(amount)
        self.lbl_msg.configure(text=st.message or ("完成" if st.ok else "失败"))

    def _on_lock_toggle(self) -> None:
        enabled = bool(self.var_lock.get())
        amount = self._parse_amount()
        if amount is None:
            amount = 999999.0
        if not enabled:
            if self.service.status().mode == "bridge":
                st = self.service.set_lock(False)
                self.lbl_msg.configure(text=st.message or "锁钱已关")
            return
        if not self._require_bridge():
            self.var_lock.set(False)
            return
        st = self.service.set_lock(True, amount)
        if not st.ok:
            self.var_lock.set(False)
        self.lbl_msg.configure(text=st.message or "")

    def _on_close(self) -> None:
        if self._hwnd:
            try:
                user32.UnregisterHotKey(self._hwnd, HOTKEY_ID)
            except Exception:
                pass
        self.service.close()
        self.destroy()


def main() -> None:
    app = ModifierApp()
    app.mainloop()


if __name__ == "__main__":
    sys.path.insert(0, str(_app_dir()))
    main()
