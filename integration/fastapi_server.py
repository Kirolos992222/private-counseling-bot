from fastapi import FastAPI, HTTPException, Request, Response,  status, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List
import os

# Import your database classes (assuming they're in a file called chatbot_db.py)
from memory.database.manager import DatabaseManager, ChatbotAPI

app = FastAPI(
    title="Chatbot API",
    description="A chatbot API with conversation management",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000", 
        "http://localhost:8000", 
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
db = DatabaseManager()
api = ChatbotAPI(db)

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

class MessageCreate(BaseModel):
    content: str
    role: str = "user"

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

async def get_current_user(email: EmailStr):
    user = db.get_user_by_email(email)

    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

def generate_ai_response(user_message: str) -> str:
    """Simple AI response generator - replace with your actual AI model"""
    responses = [
        f"I understand you said: '{user_message}'. How can I help you further?",
        "That's an interesting point. Let me think about that...",
        "Thanks for sharing that with me. What would you like to know more about?",
        "I see what you mean. Here's my perspective on that topic.",
        "That's a great question! Let me provide you with some insights."
    ]
    return responses[hash(user_message) % len(responses)]

@app.post("/api/register", response_model=StandardResponse)
async def register(
    user_data:UserRegister
    ):
    user_id = db.create_user(
        user_data.username, 
        user_data.email
        )
    if user_id:
        return StandardResponse(
            success=True,
            message="User Created successfully",
            data={
                "user_id":user_id
            }
        )
    else:
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already exists or error occurred"
        )

@app.post("/api/login", response_model=dict)
async def login(user_data: UserLogin):
    result = api.login_user(
        user_data.email
    )
    if result['success']:
        return{
            "success": True,
            "user":result['user'],
            "message":"Login successful"
        }
    else:
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED
        )

@app.get("/api/user/profile", response_model=dict)
async def get_profile(current_user: dict = Depends(get_current_user)):
    user = db.get_user_by_email(current_user['email'])

    dashboard = api.get_user_dashboard(user['email'])

    return dashboard

# Conversation endpoints
@app.get("/api/conversations", response_model=dict)
async def get_conversations(current_user: dict = Depends(get_current_user)):
    try:
        # Get all conversations since we removed user authentication
        conversations = db.get_user_conversations(current_user['id'])
        return {
            'success': True,
            'conversations': conversations
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.post("/api/conversations", response_model=StandardResponse)
async def create_conversation(
    conversation_data: ConversationCreate,
    current_user: dict = Depends(get_current_user)
    ):
    try:
        result = api.create_new_chat(current_user['email'], conversation_data.title)
        # Create conversation without user association
        return StandardResponse(
            success=result['success'],
            message=result['message'],
            data={"conversation_id": result['conversation_id']}
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.get("/api/conversations/{conversation_id}", response_model=dict)
async def get_conversation(conversation_id: str, current_user: str = Depends(get_current_user)):
    try:
        conversation = api.load_conversation(conversation_id, current_user['email'])
        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )
        return {
            'success': True,
            'conversation': conversation
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.delete("/api/conversations/{conversation_id}", response_model=StandardResponse)
async def delete_conversation(conversation_id: str, current_user: dict = Depends(get_current_user)):
    try:
        success = db.delete_conversation(conversation_id, current_user['id'])
        
        if success:
            return StandardResponse(
                success=True,
                message="Conversation deleted"
            )
        else:
            raise HTTPException(
                status_code=400,
                detail="Failed to delete conversation"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

# Message endpoints
@app.get("/api/conversations/{conversation_id}/messages", response_model=dict)
async def get_messages(conversation_id: str, current_user:dict = Depends(get_current_user)):
    try:
        messages = db.get_conversation_messages(conversation_id, current_user['email'])
        return {
            'success': True,
            'messages': messages
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.post("/api/conversations/{conversation_id}/messages", response_model=dict)
async def send_message(
    conversation_id: str,
    message_data: MessageCreate,
    current_user: dict = Depends(get_current_user)
):
    try:
        if not message_data.content:
            raise HTTPException(
                status_code=400,
                detail="Message content required"
            )
        
        # Save user message
        result = api.send_message(
            conversation_id=conversation_id,
            user_email=current_user['email'],
            content=message_data.content,
            role=message_data.role
        )
        
        # If user message was sent successfully, generate AI response
        if message_data.role == 'user':
            ai_response = generate_ai_response(message_data.content)
            ai_result = api.send_message(
                conversation_id=conversation_id,
                user_email=current_user['email'],
                content=ai_response,
                role='assistant'
            )
            
            return {
                'success': True,
                'user_message': result,
                'ai_message': ai_response,
                'ai_response': ai_response
            }
        
        return {
            'success': True,
            'message_id': result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

# Serve static files and HTML
@app.get("/")
async def read_root():
    """Serve the main chat interface"""
    return FileResponse("integration/simple_chat.html")

@app.get("/chat")
async def chat_interface():
    """Alternative route for chat interface"""
    return FileResponse("integration/simple_chat.html")

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy", 
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }