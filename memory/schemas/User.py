"""User schema definition."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, EmailStr


class User(BaseModel):
    """User model for storing user information."""
    
    id: Optional[str] = None
    username: str = Field(..., min_length=1, max_length=50)
    email: EmailStr
    password_hash: str = Field(..., description="Hashed password")
    created_at: datetime = Field(default_factory=datetime.now)
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'User':
        """Create User instance from MongoDB document."""
        if '_id' in data:
            data['id'] = str(data['_id'])
            del data['_id']
        return cls(**data)