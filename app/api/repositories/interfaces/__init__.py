# app/api/repositories/interfaces/__init__.py

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime


# Base Repository Interface
class IBaseRepository(ABC):
    """Base repository interface for common operations."""
    
    @abstractmethod
    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Find entity by ID."""
        pass
    
    @abstractmethod
    def create(self, data: Dict[str, Any]) -> str:
        """Create new entity and return ID."""
        pass
    
    @abstractmethod
    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """Update entity by ID."""
        pass
    
    @abstractmethod
    def delete(self, entity_id: str) -> bool:
        """Delete entity by ID."""
        pass
