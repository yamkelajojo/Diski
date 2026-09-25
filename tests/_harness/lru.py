"""Minimal LRU cache used to verify generic runtime-store contracts.

The engine's runtime stores (input state, perception, replay, object-pool
caches) must behave with bounded memory and strict eviction. This reference
implementation defines the contract P-009 / PERF-RT-* tests assert against.
"""

from __future__ import annotations

from collections import OrderedDict


class LRUCache:
    """Bounded least-recently-used key/value store."""

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.data: "OrderedDict" = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return None
        value = self.data.pop(key)
        self.data[key] = value  # re-insert as most-recently-used
        return value

    def put(self, key, value) -> None:
        if key in self.data:
            self.data.pop(key)
        elif len(self.data) >= self.capacity:
            self.data.popitem(last=False)  # evict least-recently-used
        self.data[key] = value

    def evict(self, key) -> bool:
        """Explicit eviction returns True if the key was present."""
        if key in self.data:
            del self.data[key]
            return True
        return False

    def __len__(self) -> int:
        return len(self.data)

    def __contains__(self, key) -> bool:
        return key in self.data

    def ages(self) -> list:
        """Return keys in least-recently-used -> most-recently-used order."""
        return list(self.data.keys())
