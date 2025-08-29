from typing import List, Optional, Dict, Any
from app.db.database.managers.base_manager import BaseManager
from .interfaces.base_repo import IBaseRepository
from datetime import datetime, timezone
from bson import ObjectId
from app.db.schemas import User


class UserRepository(BaseManager, IBaseRepository):
    """MongoDB implementation of user repository."""
    
    def __init__(self, db=None):
        super().__init__(db)
        self.users = self.db["users"]

    # Base Repository Methods
    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Find user by ID."""
        try:
            user = self.users.find_one({"_id": ObjectId(entity_id)})
            if user:
                user["_id"] = str(user["_id"])
                return dict(user)
            return None
        
        except Exception as e:
            self.logger.error(f"[DATABASE] Error finding user by ID {entity_id}: {e}")
            return None
    
    def create(self, data: Dict[str, Any]) -> str:
        """Create new user and return ID."""
        try:
            user = User(username = data.get("username"),
                        email = data.get("email"),
                        created_at = datetime.now(timezone.utc))
            
            result = self.users.insert_one(dict(user))
            return str(result.inserted_id)
        except Exception as e:
            self.logger.error(f"[DATABASE] Error creating user: {e}")
            return None
    
    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """Update user by ID."""
        try:
            result = self.users.update_one(
                {"_id": ObjectId(entity_id)}, 
                {"$set": data}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"[DATABASE] Error updating user {entity_id}: {e}")
            return False
    
    def delete(self, entity_id: str) -> bool:
        """Delete user by ID."""
        try:
            result = self.users.delete_one({"_id": ObjectId(entity_id)})
            return result.deleted_count > 0
        except Exception as e:
            self.logger.error(f"[DATABASE] Error deleting user {entity_id}: {e}")
            return False
    
    # User-specific Methods
    def find_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Find user by email."""
        try:
            user = self.users.find_one({"email": email})
            if user:
                user["_id"] = str(user["_id"])
            return user
        except Exception as e:
            self.logger.error(f"[DATABASE] Error finding user by email {email}: {e}")
            return None
    
    def find_all(self):
        pass
