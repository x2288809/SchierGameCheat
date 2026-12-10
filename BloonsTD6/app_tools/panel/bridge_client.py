# -*- coding: utf-8 -*-
"""Named-pipe client talking to the in-game MelonLoader bridge."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any

PIPE_NAME = r"\\.\pipe\SchierBTD6"
DEFAULT_TIMEOUT_SEC = 0.35


@dataclass
class BridgeStatus:
    connected: bool
    in_game: bool = False
    cash: float | None = None
    lock_enabled: bool = False
    lock_amount: float | None = None
    message: str = ""


class BridgeClient:
    """Line-oriented JSON over a Windows named pipe."""

    def __init__(self, pipe_name: str = PIPE_NAME, timeout_sec: float = DEFAULT_TIMEOUT_SEC) -> None:
        self.pipe_name = pipe_name
        self.timeout_sec = timeout_sec

    def _request(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        try:
            with open(self.pipe_name, "r+b", buffering=0) as pipe:
                raw = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
                pipe.write(raw)
                deadline = time.monotonic() + self.timeout_sec
                buf = bytearray()
                while time.monotonic() < deadline:
                    chunk = pipe.read(1)
                    if not chunk:
                        time.sleep(0.01)
                        continue
                    if chunk == b"\n":
                        break
                    buf.extend(chunk)
                if not buf:
                    return None
                return json.loads(buf.decode("utf-8"))
        except OSError:
            return None
        except (json.JSONDecodeError, UnicodeError, ValueError):
            return None

    def ping(self) -> bool:
        resp = self._request({"cmd": "ping"})
        return bool(resp and resp.get("ok") and resp.get("pong"))

    def status(self) -> BridgeStatus:
        resp = self._request({"cmd": "status"})
        if not resp or not resp.get("ok"):
            return BridgeStatus(connected=False, message="桥接未连接（需启动游戏并加载 SchierBTD6Bridge）")
        return BridgeStatus(
            connected=True,
            in_game=bool(resp.get("in_game")),
            cash=_as_float(resp.get("cash")),
            lock_enabled=bool(resp.get("lock_enabled")),
            lock_amount=_as_float(resp.get("lock_amount")),
            message=str(resp.get("message") or ""),
        )

    def add_cash(self, amount: float) -> BridgeStatus:
        resp = self._request({"cmd": "add_cash", "amount": float(amount)})
        return self._result(resp, fail="加钱失败")

    def set_cash(self, amount: float) -> BridgeStatus:
        resp = self._request({"cmd": "set_cash", "amount": float(amount)})
        return self._result(resp, fail="设钱失败")

    def set_lock(self, enabled: bool, amount: float | None = None) -> BridgeStatus:
        payload: dict[str, Any] = {"cmd": "set_lock", "enabled": bool(enabled)}
        if amount is not None:
            payload["amount"] = float(amount)
        resp = self._request(payload)
        return self._result(resp, fail="锁钱失败")

    def _result(self, resp: dict[str, Any] | None, fail: str) -> BridgeStatus:
        if not resp or not resp.get("ok"):
            msg = fail
            if resp and resp.get("error"):
                msg = f"{fail}: {resp.get('error')}"
            return BridgeStatus(connected=bool(resp), message=msg)
        return BridgeStatus(
            connected=True,
            in_game=bool(resp.get("in_game")),
            cash=_as_float(resp.get("cash")),
            lock_enabled=bool(resp.get("lock_enabled")),
            lock_amount=_as_float(resp.get("lock_amount")),
            message=str(resp.get("message") or "完成"),
        )


def _as_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
