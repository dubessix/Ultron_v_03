"""Bounded peer voice-call relay (experimental, local, not encrypted).

A pairing code names a room with at most two peers. The server only relays
raw audio chunks between them; it never decodes, stores or forwards them
anywhere else. This is a walkie-talkie style call between two paired browsers,
not a phone network and not end-to-end encrypted.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class _Room:
    code: str
    peers: List[object] = field(default_factory=list)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class CallRelay:
    def __init__(self, max_peers: int = 2) -> None:
        self._rooms: dict[str, _Room] = {}
        self._max_peers = max_peers

    def _room(self, code: str) -> _Room:
        room = self._rooms.get(code)
        if room is None:
            room = _Room(code=code)
            self._rooms[code] = room
        return room

    async def join(self, code: str, websocket) -> str:
        room = self._room(code)
        async with room.lock:
            if len(room.peers) >= self._max_peers:
                return "full"
            room.peers.append(websocket)
            return "joined" if len(room.peers) == 1 else "ready"

    async def leave(self, code: str, websocket) -> None:
        room = self._rooms.get(code)
        if room is None:
            return
        async with room.lock:
            if websocket in room.peers:
                room.peers.remove(websocket)
            if not room.peers:
                self._rooms.pop(code, None)

    async def relay(self, code: str, sender, message) -> bool:
        """Forward one chunk to the other peer. Returns False if none."""
        room = self._rooms.get(code)
        if room is None:
            return False
        async with room.lock:
            others = [peer for peer in room.peers if peer is not sender]
            if not others:
                return False
            for peer in others:
                try:
                    if isinstance(message, (bytes, bytearray)):
                        await peer.send_bytes(bytes(message))
                    elif isinstance(message, (dict, list)):
                        # Control frames (e.g. peer_left) must stay valid JSON.
                        await peer.send_json(message)
                    else:
                        await peer.send_text(str(message))
                except Exception:  # noqa: BLE001 - a dead peer is dropped on leave
                    pass
            return True

    def peers(self, code: str) -> int:
        room = self._rooms.get(code)
        return len(room.peers) if room else 0


relay = CallRelay()
