from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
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
class ConversationCreate(BaseModel):
    title: str = "New Chat"

class MessageCreate(BaseModel):
    content: str
    role: str = "user"

class ConversationResponse(BaseModel):
    id: str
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

# Conversation endpoints
@app.get("/api/conversations", response_model=dict)
async def get_conversations():
    try:
        # Get all conversations since we removed user authentication
        conversations = db.get_all_conversations()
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
async def create_conversation(conversation_data: ConversationCreate):
    try:
        # Create conversation without user association
        conversation_id = db.create_conversation_no_auth(title=conversation_data.title)
        return StandardResponse(
            success=True,
            message="Conversation created successfully",
            data={"conversation_id": conversation_id}
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.get("/api/conversations/{conversation_id}", response_model=dict)
async def get_conversation(conversation_id: str):
    try:
        conversation = db.get_conversation_no_auth(conversation_id)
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
async def delete_conversation(conversation_id: str):
    try:
        success = db.delete_conversation_no_auth(conversation_id)
        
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
async def get_messages(conversation_id: str):
    try:
        messages = db.get_conversation_messages_no_auth(conversation_id)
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
    message_data: MessageCreate
):
    try:
        if not message_data.content:
            raise HTTPException(
                status_code=400,
                detail="Message content required"
            )
        
        # Save user message
        user_message_id = db.save_message_no_auth(
            conversation_id=conversation_id,
            content=message_data.content,
            role=message_data.role
        )
        
        # If user message was sent successfully, generate AI response
        if message_data.role == 'user':
            ai_response = generate_ai_response(message_data.content)
            ai_message_id = db.save_message_no_auth(
                conversation_id=conversation_id,
                content=ai_response,
                role='assistant'
            )
            
            return {
                'success': True,
                'user_message_id': user_message_id,
                'ai_message_id': ai_message_id,
                'ai_response': ai_response
            }
        
        return {
            'success': True,
            'message_id': user_message_id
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