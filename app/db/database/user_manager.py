from .base_manager import BaseManager
from app.db.schemas.User import User
from utils.logging_info import get_logger
from typing import Optional

class UserManager(BaseManager):
    """User Manager for handling user-related operations."""
    def __init__(self, db = None):
        super().__init__(db)
        self.users = self.db.users
        self._create_indexes()

    def _create_indexes(self):
        """Create user-specific indexes."""
        try:
            self.users.create_index("email", unique=True)
            self.users.create_index("username", unique=True)
            self.logger.info("User indexes created successfully")  # Add this
        except Exception as e:
            self.logger.error(f"Error creating user indexes: {e}")

    def create_user(self, username: str, email: str) -> str:
        """Create a new user and return user_id."""
        # Hash the plain password here
        # hashed_password = self.hash_password(password)
        user = User(username=username, email=email)
        try:
            user_dict = dict(user)
            self.logger.info(f"Creating user: {user_dict}")
            result = self.users.insert_one(user_dict)
            return str(result.inserted_id)
        except Exception as e:
            if "email" in str(e) and "duplicate" in str(e).lower():
                raise ValueError(f"User with email {email} already exists")
            raise e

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

    def get_user_by_email(self, email: str) -> Optional[dict]:
        """Get user by email."""
        try:
            user_doc = self.users.find_one({"email": email})
            if user_doc:
                user_doc["_id"] = str(user_doc["_id"])
                return user_doc
            return None
        except Exception as e:
            self.logger.error(f"Error getting user: {e}")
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