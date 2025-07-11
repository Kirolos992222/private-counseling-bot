from fastapi import FastAPI, HTTPException, Depends, status, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta
from typing import Optional, List
import jwt
import os
import secrets

# Import your database classes (assuming they're in a file called chatbot_db.py)
from memory.database.manager import DatabaseManager, ChatbotAPI

app = FastAPI(
    title="Chatbot API",
    description="A chatbot API with user authentication and conversation management",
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

# Security
security = HTTPBearer(auto_error=False)
SECRET_KEY = os.getenv('SECRET_KEY', secrets.token_hex(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Initialize database
db = DatabaseManager()
api = ChatbotAPI(db)

# Pydantic models for request/response
class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: Optional[str] = None

class ConversationCreate(BaseModel):
    title: str = "New Chat"

class MessageCreate(BaseModel):
    content: str
    role: str = "user"

class Token(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    created_at: datetime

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

# JWT token functions
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            return None
        return email
    except jwt.PyJWTError:
        return None

# Dependency to get current user
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    email = verify_token(credentials.credentials)
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = db.get_user_by_email(email)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user

# Optional authentication (for endpoints that work with or without auth)
async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        return None
    
    email = verify_token(credentials.credentials)
    if email is None:
        return None
    
    return db.get_user_by_email(email)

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
async def register(user_data: UserRegister):
    try:
        if not user_data.password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password is required"
            )

        # Pass the plain password to DatabaseManager - it will handle hashing
        user_id = db.create_user(
            username=user_data.username,
            email=user_data.email,
            password=user_data.password  # <- Pass plain password, not hashed
        )

        if user_id:
            return StandardResponse(
                success=True,
                message="User created successfully",
                data={"user_id": user_id}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already exists or error occurred"
            )

    except ValueError as e:
        # Handle specific database errors (like duplicate email)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@app.post("/api/login", response_model=dict)
async def login(user_data: UserLogin):
    try:
        if not user_data.password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password is required"
            )

        result = api.login_user(user_data.email, user_data.password)
        
        if result['success']:
            access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
            access_token = create_access_token(
                data={"sub": user_data.email}, 
                expires_delta=access_token_expires
            )
            
            return {
                "success": True,
                "user": result['user'],
                "access_token": access_token,
                "token_type": "bearer",
                "message": "Login successful"
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@app.post("/api/logout", response_model=StandardResponse)
async def logout():
    # In JWT, logout is handled client-side by removing the token
    return StandardResponse(
        success=True,
        message="Logged out successfully"
    )

@app.get("/api/user/profile", response_model=dict)
async def get_profile(current_user: dict = Depends(get_current_user)):
    try:
        dashboard = api.get_user_dashboard(current_user['email'])
        return dashboard
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

# Conversation endpoints
@app.get("/api/conversations", response_model=dict)
async def get_conversations(current_user: dict = Depends(get_current_user)):
    try:
        conversations = db.get_user_conversations(current_user['id'])
        return {
            'success': True,
            'conversations': conversations
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@app.post("/api/conversations", response_model=StandardResponse)
async def create_conversation(
    conversation_data: ConversationCreate,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = api.create_new_chat(current_user['email'], conversation_data.title)
        return StandardResponse(
            success=result['success'],
            message=result['message'],
            data={"conversation_id": result.get('conversation_id')} if result['success'] else None
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@app.get("/api/conversations/{conversation_id}", response_model=dict)
async def get_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = api.load_conversation(conversation_id, current_user['email'])
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@app.delete("/api/conversations/{conversation_id}", response_model=StandardResponse)
async def delete_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        success = db.delete_conversation(conversation_id, current_user['id'])
        
        if success:
            return StandardResponse(
                success=True,
                message="Conversation deleted"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to delete conversation"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

# Message endpoints
@app.get("/api/conversations/{conversation_id}/messages", response_model=dict)
async def get_messages(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    try:
        messages = db.get_conversation_messages(conversation_id, current_user['email'])
        return {
            'success': True,
            'messages': messages
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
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
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message content required"
            )
        
        result = api.send_message(
            conversation_id, 
            current_user['email'], 
            message_data.content, 
            message_data.role
        )
        
        # If user message was sent successfully, generate AI response
        if result['success'] and message_data.role == 'user':
            ai_response = generate_ai_response(message_data.content)
            ai_result = api.send_message(
                conversation_id, 
                current_user['email'], 
                ai_response, 
                'assistant'
            )
            
            return {
                'success': True,
                'user_message': result,
                'ai_response': ai_result
            }
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy", 
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }