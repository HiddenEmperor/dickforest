from __future__ import annotations

from abc import ABC, abstractmethod


class DatabaseBackend(ABC):
    @abstractmethod
    def connect(self):
        raise NotImplementedError

    @abstractmethod
    def init_schema(self) -> None:
        raise NotImplementedError
