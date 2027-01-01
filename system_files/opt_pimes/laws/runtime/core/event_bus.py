"""
Scientific EventBus — synchronous publish/subscribe for pipeline stages.

Every stage publishes events.  No stage communicates directly.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Callable

from core.runtime_event import RuntimeEvent, EventType


@dataclass
class _Subscription:
    sub_id: int
    event_type: EventType | None  # None = all
    handler: Callable[[RuntimeEvent], None]


@dataclass
class EventBus:
    """Synchronous publish/subscribe event bus.

    Features:
      - publish(event) → immediate dispatch
      - subscribe(event_type, handler) → sub_id
      - unsubscribe(sub_id)
      - history(event_type, limit) → buffered events
      - last(event_type) → most recent event
      - count(event_type) → event count
      - statistics() → published/delivered/subscribers/by_type/by_scope
    """

    _subscriptions: dict[int, _Subscription] = field(default_factory=dict)
    _buffer: deque = field(default_factory=lambda: deque(maxlen=10000))
    _next_id: int = field(default=0)
    _published: int = field(default=0)
    _delivered: int = field(default=0)

    def initialize(self) -> None:
        """No-op: EventBus requires no initialization."""
        pass

    def publish(self, event: RuntimeEvent) -> None:
        self._buffer.append(event)
        self._published += 1
        for sub in self._subscriptions.values():
            if sub.event_type is None or sub.event_type == event.event_type:
                try:
                    sub.handler(event)
                    self._delivered += 1
                except Exception:
                    pass

    def subscribe(self, event_type: EventType | None, handler: Callable) -> int:
        """Subscribe to a specific EventType, or None for all events."""
        self._next_id += 1
        sub = _Subscription(sub_id=self._next_id, event_type=event_type, handler=handler)
        self._subscriptions[self._next_id] = sub
        return self._next_id

    def unsubscribe(self, sub_id: int) -> None:
        self._subscriptions.pop(sub_id, None)

    def history(self, event_type: EventType | None = None, limit: int = 100) -> list[RuntimeEvent]:
        events = list(self._buffer)
        if event_type is not None:
            events = [e for e in events if e.event_type == event_type]
        return events[-limit:]

    def last(self, event_type: EventType | None = None) -> RuntimeEvent | None:
        events = self.history(event_type, limit=1)
        return events[0] if events else None

    def count(self, event_type: EventType | None = None) -> int:
        if event_type is None:
            return len(self._buffer)
        return sum(1 for e in self._buffer if e.event_type == event_type)

    def statistics(self) -> dict:
        by_type: dict[str, int] = {}
        by_scope: dict[str, int] = {}
        for e in self._buffer:
            t = e.event_type.value
            s = e.scope.name
            by_type[t] = by_type.get(t, 0) + 1
            by_scope[s] = by_scope.get(s, 0) + 1
        return {
            "published": self._published,
            "delivered": self._delivered,
            "subscribers": len(self._subscriptions),
            "buffer_size": len(self._buffer),
            "by_type": by_type,
            "by_scope": by_scope,
        }

    def clear_buffer(self) -> None:
        self._buffer.clear()
