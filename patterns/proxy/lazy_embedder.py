"""Virtual (lazy) Proxy: load a heavy embedding model only when it's first needed.

A local embedding model can take seconds and gigabytes to load. Most
requests to a service (health checks, cached answers, requests that
never touch search) don't need it. ``LazyEmbedder`` has the same
interface as the real embedder but creates it on the first ``embed``
call, then reuses it. Callers can't tell the difference, except that
start-up is fast.

Run it:  python -m patterns.proxy.lazy_embedder
"""

from __future__ import annotations

import hashlib
import threading
from collections.abc import Callable
from typing import Protocol

Vector = list[float]


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[Vector]: ...


class LocalEmbeddingModel:
    """Stands in for a real local model: expensive to create, cheap to call."""

    loads = 0  # counts how many times the "weights" were loaded

    def __init__(self, dimensions: int = 8) -> None:
        LocalEmbeddingModel.loads += 1  # imagine several seconds and gigabytes here
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[Vector]:
        return [self._vector(text) for text in texts]

    def _vector(self, text: str) -> Vector:
        digest = hashlib.sha256(text.encode()).digest()
        return [round(b / 255, 4) for b in digest[: self.dimensions]]


class LazyEmbedder:
    """Same interface as the real embedder. Creates it on first use, exactly once."""

    def __init__(self, factory: Callable[[], Embedder]) -> None:
        self._factory = factory
        self._real: Embedder | None = None
        self._lock = threading.Lock()

    @property
    def loaded(self) -> bool:
        return self._real is not None

    def embed(self, texts: list[str]) -> list[Vector]:
        if self._real is None:
            with self._lock:  # two threads arriving at once still load only once
                if self._real is None:
                    self._real = self._factory()
        return self._real.embed(texts)


if __name__ == "__main__":
    embedder = LazyEmbedder(LocalEmbeddingModel)
    print("service started, model loaded:", embedder.loaded)
    embedder.embed(["refund policy"])
    embedder.embed(["shipping times"])
    print("after two calls, model loaded:", embedder.loaded, "| loads:", LocalEmbeddingModel.loads)
