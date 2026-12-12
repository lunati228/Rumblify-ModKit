"""Rumblify ModKit: stdlib-only Python 3 UDP client (MIT).

Every send_* method returns True when the packet left for Rumblify's port and False otherwise (a value that is not a
number, a pick without a preset, text that cannot be UTF-8, a socket error, use after close()); it never raises into the
game's script, like the C# and C++ clients. Only the constructor raises, for an empty game id. UDP has no receipt: True
does not mean Rumblify was running.
"""

from __future__ import annotations

import json
import os
import socket
from pathlib import Path
from typing import Any

DEFAULT_PORT = 49455
MAX_MESSAGE_BYTES = 4096

# Pass SIDE_OFF for `left` or `right` in send_effect() to turn that trigger off explicitly.
SIDE_OFF = object()


def discover_udp_port() -> int:
    """Read Rumblify's active UDP port from %LocalAppData%\\Rumblify\\udp_port.txt."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return DEFAULT_PORT

    port_file = Path(local_app_data) / "Rumblify" / "udp_port.txt"
    try:
        first_line = port_file.read_text(encoding="utf-8-sig").splitlines()[0].strip()
        port = int(first_line)
        if 1 <= port <= 65535:
            return port
    except (OSError, IndexError, ValueError):
        pass
    return DEFAULT_PORT


class RumblifyClient:
    """Lightweight loopback UDP client for Rumblify Mod API v1."""

    def __init__(self, game_id: str, port: int | None = None) -> None:
        if not game_id or not game_id.strip():
            raise ValueError("game_id must be non-empty.")
        self.game_id = game_id.strip()
        self.port = int(port) if port is not None else discover_udp_port()
        self._seq = 0
        self._closed = False
        self._mod = ""
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def __enter__(self) -> RumblifyClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._closed = True
        self._sock.close()

    def refresh_port(self) -> int:
        self.port = discover_udp_port()
        return self.port

    def send_hello(self, mod_name: str, version: str) -> bool:
        return self._guarded(lambda: self._send({"pkt": "hello", "mod": str(mod_name), "version": str(version)}))

    def send_state(
        self,
        *,
        ammo: int | None = None,
        weapon_type: str | None = None,
        weapon_id: str | None = None,
        ammo_max: int | None = None,
        is_aiming: bool | None = None,
    ) -> bool:
        return self._guarded(lambda: self._state(ammo, weapon_type, weapon_id, ammo_max, is_aiming))

    def _state(self, ammo, weapon_type, weapon_id, ammo_max, is_aiming) -> bool:
        msg: dict[str, Any] = {"pkt": "state"}
        if ammo is not None:
            msg["ammo"] = int(ammo)
        elif not weapon_id and not weapon_type:
            return False
        if weapon_id:
            msg["weapon_id"] = str(weapon_id)
        if weapon_type:
            msg["weapon_type"] = str(weapon_type)
        if ammo_max is not None:
            msg["ammo_max"] = int(ammo_max)
        if is_aiming is not None:
            msg["is_aiming"] = bool(is_aiming)
        return self._send(msg)

    def send_event(
        self,
        event: str,
        *,
        ammo: int | None = None,
        weapon_type: str | None = None,
        weapon_id: str | None = None,
    ) -> bool:
        return self._guarded(lambda: self._event(event, ammo, weapon_type, weapon_id))

    def _event(self, event, ammo, weapon_type, weapon_id) -> bool:
        msg: dict[str, Any] = {"pkt": "event", "event": str(event)}
        if weapon_id:
            msg["weapon_id"] = str(weapon_id)
        if weapon_type:
            msg["weapon_type"] = str(weapon_type)
        if ammo is not None:
            msg["ammo"] = int(ammo)
        return self._send(msg)

    def send_recipe(self, recipe: str, *, duration_ms: int | None = None) -> bool:
        return self._guarded(lambda: self._recipe(recipe, duration_ms))

    def _recipe(self, recipe, duration_ms) -> bool:
        msg: dict[str, Any] = {"pkt": "effect", "recipe": str(recipe)}
        if duration_ms is not None:
            msg["duration_ms"] = int(duration_ms)
        return self._send(msg)

    def send_effect(
        self,
        *,
        left: dict[str, Any] | object | None = None,
        right: dict[str, Any] | object | None = None,
        duration_ms: int | None = None,
    ) -> bool:
        return self._guarded(lambda: self._effect(left, right, duration_ms))

    def _effect(self, left, right, duration_ms) -> bool:
        msg: dict[str, Any] = {"pkt": "effect"}
        if left is SIDE_OFF:
            msg["left"] = None
        elif isinstance(left, dict):
            msg["left"] = _normalize_pick(left)
        if right is SIDE_OFF:
            msg["right"] = None
        elif isinstance(right, dict):
            msg["right"] = _normalize_pick(right)
        if "left" not in msg and "right" not in msg:
            return False
        if duration_ms is not None:
            msg["duration_ms"] = int(duration_ms)
        return self._send(msg)

    def play(self, cue: str, *, intensity: float = 1.0, side: str = "both") -> bool:
        """Play one footstep. Call once per local footfall."""
        if cue != "footstep" or side not in ("left", "right", "both"):
            return False
        return self._haptic("play", cue, intensity=intensity, side=side)

    def set(self, cue: str, intensity: float) -> bool:
        """Update rain when it changes and once per second while active."""
        return cue == "rain" and self._haptic("set", cue, intensity=intensity)

    def stop(self, cue: str) -> bool:
        return cue == "rain" and self._haptic("stop", cue)

    def _haptic(self, action, cue, **fields) -> bool:
        if not self._mod.strip() or len(self._mod) > 64:
            return False
        if "intensity" in fields:
            value = fields["intensity"]
            if type(value) not in (int, float) or not 0 <= value <= 1:
                return False
        return self._guarded(lambda: self._send({
            "pkt": "haptic", "mod": self._mod, "action": action, "cue": cue, **fields
        }))

    def send_castoff(self) -> bool:
        return self.send_event("castoff")

    def send_off(self) -> bool:
        return self._guarded(lambda: self._send({"pkt": "off"}))

    def _guarded(self, send) -> bool:
        """A send that fails for any reason returns False."""
        if self._closed:
            return False
        try:
            return send()
        except (OSError, TypeError, ValueError, KeyError, OverflowError):
            return False

    def _send(self, fields: dict[str, Any]) -> bool:
        seq = self._seq
        self._seq = (self._seq + 1) % 4294967296
        packet: dict[str, Any] = {
            "protocol": "rumblify.modapi",
            "rumblify": 1,
            "pkt": fields["pkt"],
            "game": self.game_id,
            "seq": seq,
        }
        for key, value in fields.items():
            if key != "pkt":
                packet[key] = value

        raw = json.dumps(packet, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        if not raw or len(raw) > MAX_MESSAGE_BYTES:
            return False
        self._sock.sendto(raw, ("127.0.0.1", self.port))
        if fields["pkt"] == "hello":
            self._mod = fields["mod"]
        return True


def _normalize_pick(pick: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"preset": str(pick["preset"])}
    for key in ("strength", "start", "end"):
        if key in pick and pick[key] is not None:
            out[key] = int(pick[key])
    return out
