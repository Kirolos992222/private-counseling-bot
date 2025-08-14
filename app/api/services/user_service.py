from typing import Optional, Dict, Any, List
from app.db.database.database_facade import database_facade
from utils.logging_info import get_logger


class UserService:
    """Service layer for user operations."""
    
    def __init__(self):
        self.db_facade = database_facade
        self.logger = get_logger()
    
    def create_user(self, username: str, email: str) -> Dict[str, Any]:
        """Create a new user or return existing user."""
        try:
            # Check if user already exists
            existing_user = self.db_facade.get_user_by_email(email)
            if existing_user:
                return {
                    "success": True,
                    "user": existing_user,
                    "message": "User already exists"
                }
            
            user_id = self.db_facade.create_user(username, email)
            if user_id:
                user = self.db_facade.get_user_by_email(email)
                return {
                    "success": True,
                    "user": user,
                    "message": "User created successfully"
                }
            
            return {
                "success": False,
                "message": "Failed to create user"
            }
        except Exception as e:
            self.logger.error(f"Error in create_user service: {e}")
            return {
                "success": False,
                "message": "Internal server error"
            }
    
    def login_user(self, email: str) -> Dict[str, Any]:
        """Login user by email."""
        try:
            result = self.db_facade.login_user(email)
            return result
        except Exception as e:
            self.logger.error(f"Error in login_user service: {e}")
            return {
                "success": False,
                "message": "Internal server error"
            }
    
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email."""
        try:
            return self.db_facade.get_user_by_email(email)
        except Exception as e:
            self.logger.error(f"Error in get_user_by_email service: {e}")
            return None
    
    # def get_all_users(self) -> List[Dict[str, Any]]:
    #     """Get all users."""
    #     try:
    #         # Note: DatabaseFacade doesn't have get_all_users method
    #         # We'll need to access the user_manager directly for now
    #         return self.db_facade.user_manager.get_all_users()
    #     except Exception as e:
    #         self.logger.error(f"Error in get_all_users service: {e}")
    #         return []
