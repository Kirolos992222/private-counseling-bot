from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

class UserRegister(BaseModel):
    username: str
    email: EmailStr


class UserLogin(BaseModel):
    username: str
    email: EmailStr


class UserResponse(BaseModel):
    id: str
    username: str
    email: EmailStr
    created_at: datetime


class ConversationCreate(BaseModel):
    title: str = "New Chat"
    email: Optional[EmailStr] = None


class MessageCreate(BaseModel):
    content: str
    role: str = "user"
    email: Optional[EmailStr] = None


class ConversationResponse(BaseModel):
    id: str
    user_id: str
    title: str
    created_at: datetime
    message_count: int
    last_message_at: Optional[datetime]


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    timestamp: datetime
    message_type: Optional[str]
    langsmith_run_id: Optional[str] = None
    workflow_metadata: Optional[dict] = None


class StandardResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None


# class FeedbackCreate(BaseModel):
#     rating: int = Field(..., ge=1, le=5, description="Rating from 1 (Very Poor) to 5 (Excellent)")
#     comment: Optional[str] = Field(None, description="Optional feedback comment")
#     user_name: str = Field(..., description="Name of the user providing feedback")
#     conversation_id: str = Field(..., description="ID of the conversation being rated")
#     message_id: Optional[str] = Field(None, description="ID of the specific message being rated")


class FeedbackRequest(BaseModel):
    """Feedback request for a chat message."""
    run_id: Optional[str] = None
    score: int  # 1-5 star rating
    comment: Optional[str] = None
    message_id: Optional[str] = None  # Alternative identifier if run_id not available
    
    class Config:
        json_schema_extra = {
            "example": {
                "run_id": "abc123-def456-ghi789",
                "score": 4,
                "comment": "Very helpful response!"
            }
        }

class FeedbackResponse(BaseModel):
    """Feedback submission response."""
    success: bool
    message: str
    run_id: str