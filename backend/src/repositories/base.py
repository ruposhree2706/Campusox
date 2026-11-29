"""Generic Repository Interface inspired by Smart Campus Connect."""

from abc import ABC, abstractmethod
from typing import Generic, List, Optional, TypeVar

T = TypeVar("T")
ID = TypeVar("ID")


class Repository(ABC, Generic[T, ID]):
    """Abstract CRUD repository interface."""

    @abstractmethod
    def save(self, entity: T) -> T:
        """Persist a new or updated entity."""
        raise NotImplementedError

    @abstractmethod
    def find_by_id(self, entity_id: ID) -> Optional[T]:
        """Find entity by ID."""
        raise NotImplementedError

    @abstractmethod
    def find_all(self) -> List[T]:
        """List all entities."""
        raise NotImplementedError
