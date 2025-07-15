from fastapi import FastAPI, HTTPException, Request, status, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List, Dict, Any

from memory.database.manager import DatabaseManager, ChatbotAPI
from src.workflow import WorkFlow

app = FastAPI(
    title="Chatbot API",
    description="A chatbot API with conversation management",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
db = DatabaseManager()
api = ChatbotAPI(db)
bot = WorkFlow()


# Pydantic models for request/response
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


class StandardResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None


async def get_current_user(email: Optional[EmailStr] = Query(None)):
    """Get current user from email parameter"""
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email parameter required for authentication",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.get_user_by_email(email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_user_from_body(request: Request):
    """Get user email from request body for POST/PUT/DELETE requests"""
    try:
        body = await request.json()
        email = body.get("email")
        if not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email required in request body",
            )

        user = db.get_user_by_email(email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        return user, body
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid request body",
        )


def get_chat_history(conversation_id: str, user_email: EmailStr):
    "Get chat history for a user"

    hist = db.get_conversation_messages(conversation_id, user_email)

    history = []
    for msg in hist:
        history.append({"role": msg["role"], "content": msg["content"]})
    return history


def process_message_with_workflow(
    user_message: str,
    conversation_id: str,
    user_id: str,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """
    Process user message through the workflow and return the final response.
    This collects all chunks and returns the final AI response.
    """
    conversation_history = conversation_history or []

    final_response = ""
    for chunk in bot.process_message_with_graph(
        user_message=user_message,
        conversation_history=conversation_history,
        conversation_id=conversation_id,
        user_id=user_id,
    ):
        if isinstance(chunk, dict):
            if "general_question" in chunk:
                final_response = chunk["general_question"]["response"]
            elif "sg_bot" in chunk:
                final_response = chunk["sg_bot"]["response"]

    return (
        final_response
        or "I apologize, but I couldn't generate a response at this time."
    )


@app.post("/api/register", response_model=StandardResponse)
async def register(user_data: UserRegister):
    """Register a new user"""
    try:
        user_id = db.create_user(user_data.username, user_data.email)
        if user_id:
            return StandardResponse(
                success=True,
                message="User created successfully",
                data={"user_id": user_id},
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already exists or error occurred",
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@app.post("/api/login", response_model=dict)
async def login(user_data: UserLogin):
    """Login a user"""
    try:
        result = api.login_user(user_data.email)
        if result["success"]:
            return {
                "success": True,
                "user": result["user"],
                "message": "Login successful",
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@app.get("/api/user/profile", response_model=dict)
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get user profile and dashboard"""
    try:
        dashboard = api.get_user_dashboard(current_user["email"])
        return dashboard
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@app.post("/api/conversations", response_model=StandardResponse)
async def create_conversation(request: Request):
    """Create a new conversation"""
    try:
        current_user, body = await get_user_from_body(request)
        title = body.get("title", "New Chat")

        result = api.create_new_chat(current_user["email"], title)

        return StandardResponse(
            success=result["success"],
            message=result["message"],
            data={"conversation_id": result["conversation_id"]},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@app.get("/api/conversations", response_model=dict)
async def get_conversations(current_user: dict = Depends(get_current_user)):
    """Get all conversations for the current user"""
    try:
        conversations = db.get_user_conversations(current_user["id"])
        return {"success": True, "conversations": conversations}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@app.delete("/api/conversations/{conversation_id}", response_model=StandardResponse)
async def delete_conversation(conversation_id: str, request: Request):
    """Delete a conversation"""
    try:
        current_user, body = await get_user_from_body(request)

        success = db.delete_conversation(conversation_id, current_user["id"])

        if success:
            return StandardResponse(success=True, message="Conversation deleted")
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to delete conversation",
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@app.get("/api/conversations/{conversation_id}", response_model=dict)
async def get_conversation(
    conversation_id: str, current_user: dict = Depends(get_current_user)
):
    """Get a specific conversation"""
    try:
        conversation = api.load_conversation(conversation_id, current_user["email"])
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )
        return {"success": True, "conversation": conversation}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@app.post("/api/conversations/{conversation_id}/messages", response_model=dict)
async def send_message(conversation_id: str, request: Request):
    """Send a message to a conversation"""
    try:
        current_user, body = await get_user_from_body(request)

        content = body.get("content")
        role = body.get("role", "user")

        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message content required",
            )

        # Save user message
        result = api.send_message(
            conversation_id=conversation_id,
            user_email=current_user["email"],
            content=content,
            role=role,
        )

        # If user message was sent successfully, generate AI response
        if role == "user":
            conversation_hist = get_chat_history(conversation_id, current_user["email"])

            ai_response = process_message_with_workflow(
                user_message=content,
                conversation_id=conversation_id,
                user_id=current_user["id"],
                conversation_history=conversation_hist,
            )

            ai_result = api.send_message(
                conversation_id=conversation_id,
                user_email=current_user["email"],
                content=ai_response,
                role="assistant",
            )

            return {
                "success": True,
                "user_message": result,
                "ai_message": ai_result,
                "ai_response": ai_response,
            }

        return {"success": True, "message_id": result}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@app.get("/api/conversations/{conversation_id}/messages", response_model=dict)
async def get_messages(
    conversation_id: str, current_user: dict = Depends(get_current_user)
):
    """Get all messages for a conversation"""
    try:
        messages = db.get_conversation_messages(conversation_id, current_user["email"])
        return {"success": True, "messages": messages}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now()}


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Chatbot API is running", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
