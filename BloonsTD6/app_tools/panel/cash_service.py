# -*- coding: utf-8 -*-
"""Prefer in-game MelonLoader bridge; memory backend is fallback only."""
from __future__ import annotations

from dataclasses import dataclass

from bridge_client import BridgeClient, BridgeStatus
from memory_backend import MemoryBackend, MemStatus


@dataclass
class CashState:
    ok: bool
    mode: str  # bridge | memory | none
    game_running: bool = False
    in_game: bool = False
    cash: float | None = None
    lock_enabled: bool = False
    lock_amount: float | None = None
    message: str = ""
    ready: bool = False


class CashService:
    def __init__(self, memory: MemoryBackend) -> None:
        self.bridge = BridgeClient()
        self.memory = memory
        self.mode = "none"

    def close(self) -> None:
        self.memory.close()

    def status(self) -> CashState:
        from game_detect import is_game_running

        if not is_game_running():
            self.mode = "none"
            return CashState(ok=False, mode="none", message="游戏未运行")

        br = self.bridge.status()
        if br.connected:
            self.mode = "bridge"
            return CashState(
                ok=True,
                mode="bridge",
                game_running=True,
                in_game=br.in_game,
                cash=br.cash,
                lock_enabled=br.lock_enabled,
                lock_amount=br.lock_amount,
                message=br.message or ("对局中" if br.in_game else "请先进入关卡"),
                ready=bool(br.in_game),
            )

        self.mode = "waiting_bridge"
        return CashState(
            ok=False,
            mode="waiting_bridge",
            game_running=True,
            message="已检测到游戏，但桥接未加载。请先完全关闭游戏再开一次（MelonLoader 首次需生成文件）",
            ready=False,
        )

    def add_cash(self, amount: float) -> CashState:
        st = self.status()
        if st.mode != "bridge":
            return st
        br = self.bridge.add_cash(amount)
        return self._from_bridge(br)

    def set_cash(self, amount: float) -> CashState:
        st = self.status()
        if st.mode != "bridge":
            return st
        br = self.bridge.set_cash(amount)
        return self._from_bridge(br)

    def set_lock(self, enabled: bool, amount: float | None = None) -> CashState:
        st = self.status()
        if st.mode != "bridge":
            return st
        br = self.bridge.set_lock(enabled, amount)
        return self._from_bridge(br)

    def _from_bridge(self, br: BridgeStatus) -> CashState:
        return CashState(
            ok=br.connected and not (br.message or "").startswith("加钱失败"),
            mode="bridge",
            game_running=True,
            in_game=br.in_game,
            cash=br.cash,
            lock_enabled=br.lock_enabled,
            lock_amount=br.lock_amount,
            message=br.message,
            ready=br.in_game,
        )
