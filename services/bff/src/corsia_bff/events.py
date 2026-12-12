"""In-process event bus and its Server-Sent Events stream.

Event types: ``agent.run``, ``action.proposed``, ``action.decided``, ``ai.disagreement``. Each event carries
the patient it is about; the stream only delivers events for patients the subscriber may read
(corsia_agents.policy), so SSE can never leak another team's or another ward's activity.
Payloads hold ids and short titles only.

Sync route handlers publish from worker threads, so the bus is a lock-protected ring buffer with a
monotonically increasing id; subscribers poll it. Good enough for one dev process; production would use
the event backbone (plan/04 §3).
"""

from __future__ import annotations

import asyncio
import json
import threading
import time
from collections import deque
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

EVENT_TYPES = ("agent.run", "action.proposed", "action.decided", "ai.disagreement")


@dataclass(frozen=True)
class Event:
    id: int
    type: str
    patient_key: str | None
    data: dict[str, Any]
    at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def sse(self) -> str:
        body = {"type": self.type, "patient_key": self.patient_key, "at": self.at.isoformat(), **self.data}
        return f"id: {self.id}\nevent: {self.type}\ndata: {json.dumps(body, default=str)}\n\n"


class EventBus:
    def __init__(self, capacity: int = 1000) -> None:
        self._lock = threading.Lock()
        self._events: deque[Event] = deque(maxlen=capacity)
        self._next_id = 1

    def publish(self, type_: str, data: dict[str, Any], *, patient_key: str | None) -> Event:
        if type_ not in EVENT_TYPES:
            raise ValueError(f"unknown event type {type_!r}")
        with self._lock:
            event = Event(self._next_id, type_, patient_key, dict(data))
            self._next_id += 1
            self._events.append(event)
            return event

    def after(self, last_id: int) -> list[Event]:
        with self._lock:
            return [e for e in self._events if e.id > last_id]

    @property
    def last_id(self) -> int:
        with self._lock:
            return self._next_id - 1

    async def stream(
        self,
        *,
        visible: Callable[[Event], bool],
        last_id: int,
        max_events: int | None = None,
        idle_timeout: float | None = None,
        heartbeat: float = 15.0,
        is_disconnected: Callable[[], Any] | None = None,
        poll: float = 0.2,
    ) -> AsyncIterator[str]:
        """Replay events after `last_id`, then follow new ones.

        Ends after `max_events` delivered, after `idle_timeout` seconds without a delivered event, or when
        the client disconnects. Sends a comment line every `heartbeat` seconds to keep proxies open.
        """
        sent = 0
        last_activity = last_beat = time.monotonic()
        yield "retry: 3000\n\n"
        while True:
            for event in self.after(last_id):
                last_id = event.id
                if not visible(event):
                    continue
                yield event.sse()
                sent += 1
                last_activity = time.monotonic()
                if max_events is not None and sent >= max_events:
                    return
            now = time.monotonic()
            if idle_timeout is not None and now - last_activity >= idle_timeout:
                return
            if now - last_beat >= heartbeat:
                last_beat = now
                yield ": keep-alive\n\n"
            if is_disconnected is not None and await is_disconnected():
                return
            await asyncio.sleep(poll)
