from typing import List, Optional, Dict, Any
from app.db.database.managers.base_manager import BaseManager
from .interfaces.base_repo import IBaseRepository


class UserRepository(BaseManager, IBaseRepository):
    """MongoDB implementation of user repository."""
    
    def __init__(self, db=None):
        super().__init__(db)
        self.users = self.db["users"]

    # Base Repository Methods
    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Find user by ID."""
        try:
            user = self.users.find_one({"_id": entity_id})
            if user:
                user["_id"] = str(user["_id"])
            return user
        except Exception as e:
            self.logger.error(f"Error finding user by ID {entity_id}: {e}")
            return None
    
    def create(self, data: Dict[str, Any]) -> str:
        """Create new user and return ID."""
        try:
            result = self.users.insert_one(data)
            return str(result.inserted_id)
        except Exception as e:
            self.logger.error(f"Error creating user: {e}")
            return None
    
    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """Update user by ID."""
        try:
            result = self.users.update_one(
                {"_id": entity_id}, 
                {"$set": data}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating user {entity_id}: {e}")
            return False
    
    def delete(self, entity_id: str) -> bool:
        """Delete user by ID."""
        try:
            result = self.users.delete_one({"_id": entity_id})
            return result.deleted_count > 0
        except Exception as e:
            self.logger.error(f"Error deleting user {entity_id}: {e}")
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
            self.logger.error(f"Error finding user by email {email}: {e}")
            return None
    
    def find_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Find user by username."""
        try:
            user = self.users.find_one({"username": username})
            if user:
                user["_id"] = str(user["_id"])
            return user
        except Exception as e:
            self.logger.error(f"Error finding user by username {username}: {e}")
            return None
    
    def create_user(self, username: str, email: str) -> str:
        """Create new user with username and email."""
        from datetime import datetime
        try:
            # Check if user already exists
            print("finding by email")
            existing_user = self.find_by_email(email)
            print(existing_user)
            print("found by email")
            if existing_user:
                return str(existing_user["_id"])
            
            user_data = {
                "username": username,
                "email": email,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            print("yasso says hi")
            result = self.users.insert_one(user_data)
            return str(result.inserted_id)
        except Exception as e:
            self.logger.error(f"Error creating user {username}, {email}: {e}")
            return None
    
    def get_all_users(self) -> List[Dict[str, Any]]:
        """Get all users."""
        try:
            users = list(self.users.find({}))
            for user in users:
                user["_id"] = str(user["_id"])
            return users
        except Exception as e:
            self.logger.error(f"Error getting all users: {e}")
            return []
    def authenticate_user(self, email: str) -> Optional[dict]:
        """Authenticate user and return user data."""
        try:
            user_doc = self.users.find_one({"email": email})
            if user_doc:
                user_doc["_id"] = str(user_doc["_id"])
                self.logger.info(f"User authenticated: {user_doc}")
                return user_doc
            return None
        except Exception as e:
            self.logger.error(f"Error authenticating user: {e}")
            return None
    def login_user(self, email: str) -> dict:
        """Handle user login."""
        user = self.authenticate_user(email)
        if user:
            return {
                "success": True,
                "user": user,
                "message": "Login successful"
            }
        return {
            "success": False,
            "user": None,
            "message": "Invalid email "
        }
        
    