from typing import Optional
from app.db.repositories.user_repository import UserRepository

class UserManager(UserRepository):
    """User Manager for handling user-related operations."""   
    def create_user(self, username: str, email: str, user_repo: UserRepository) -> str:
        """Create a new user and return user_id."""
        # Hash the plain password here
        # hashed_password = self.hash_password(password)
        return user_repo.create_user(username, email)

    def authenticate_user(self, email: str, user_repo: UserRepository) -> Optional[dict]:
        """Authenticate user and return user data."""
        return user_repo.authenticate_user(email)

    def get_user_by_email(self, email: str, user_repo: UserRepository) -> Optional[dict]:
        """Get user by email."""
        return user_repo.find_by_email(email)
    
    def login_user(self, email: str, user_repo: UserRepository) -> dict:
        """Handle user login."""
        return user_repo.login_user(email)
    
    def get_all_users(self, user_repo: UserRepository) -> list:
        """Get all users."""
        return user_repo.get_all_users()