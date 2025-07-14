"""Database manager for CRUD operations."""

from datetime import datetime
from typing import List, Optional
from bson import ObjectId
from pymongo.database import Database
import bcrypt
from pydantic import BaseModel, Field, EmailStr
from memory.schemas.User import User
from memory.schemas.Conversation import Conversation
from memory.schemas.Message import Message
from .connection import get_database
from utils.logging_info import get_logger

logger = get_logger()

class DatabaseManager:
    """Database manager for handling all MongoDB operations."""

    def __init__(self, database: Database = None):
        self.db = get_database()
        self.users = self.db.users
        self.conversations = self.db.conversations
        self.messages = self.db.messages

        # Create indexes for better performance
        self.users.create_index("email", unique=True)
        self.users.create_index("username", unique=True)
        self.conversations.create_index("user_id")
        self.messages.create_index("conversation_id")

    def initialize(self):
        """Initialize database connection and collections."""
        if self.db is None:
            self.db = get_database()

        self.users = self.db.users
        self.conversations = self.db.conversations
        self.messages = self.db.messages

        # Create indexes for better performance
        self._create_indexes()

    def hash_password(self, password: str) -> str:
        """Hash a password for storing."""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify a stored password against provided password."""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

    # User operations
    def create_user(self, username: str, email: str, password: str) -> str:
        """Create a new user and return user_id."""
        # Hash the plain password here
        hashed_password = self.hash_password(password)
        user = User(username=username, email=email, password_hash=hashed_password)

        try:
            user_dict = user.dict(exclude={'id'})
            result = self.users.insert_one(user_dict)
            return str(result.inserted_id)
        except Exception as e:
            if "email" in str(e) and "duplicate" in str(e).lower():
                raise ValueError(f"User with email {email} already exists")
            raise e

    def authenticate_user(self, email: str, password: str) -> Optional[dict]:
        """Authenticate user and return user data."""
        try:
            user_doc = self.users.find_one({"email": email})
            if user_doc and self.verify_password(password, user_doc["password_hash"]):
                user_doc["id"] = str(user_doc["_id"])
                del user_doc["_id"]
                del user_doc["password_hash"]  # Don't return password hash
                return user_doc
            return None
        except Exception as e:
            logger.error(f"Error authenticating user: {e}")
            return None

    def get_user_by_email(self, email: str) -> Optional[dict]:
        """Get user by email."""
        try:
            user_doc = self.users.find_one({"email": email})
            if user_doc:
                user_doc["id"] = str(user_doc["_id"])
                del user_doc["_id"]
                del user_doc["password_hash"]
                return user_doc
            return None
        except Exception as e:
            logger.error(f"Error getting user: {e}")
            return None

    # Conversation operations
    def create_conversation(self, user_id: str, title: str = None) -> str:
        """Create a new conversation and return conversation_id."""
        if title is None:
            title = "New Conversation"

        conversation = Conversation(user_id=user_id, title=title)
        conv_dict = conversation.dict(exclude={'id'})
        result = self.conversations.insert_one(conv_dict)
        return str(result.inserted_id)

    def get_conversation(self, conversation_id: str, user_id: str) -> Optional[dict]:
        """Get conversation by ID."""
        try:
            conv_data = self.conversations.find_one({"_id": ObjectId(conversation_id), "user_id": user_id})

            if conv_data:
                conv_data["id"] = str(conv_data["_id"])
                del conv_data["_id"]
                return conv_data
            return None
        except Exception as e:
            logger.error(f"Error getting conversation for user {e}")
            return None

    def get_user_conversations(
        self, user_id: str
    ) -> List[dict]:
        """Get all conversations for a user, sorted by most recent."""
        try:
            conversations = (
                list(self.conversations.find({"user_id": user_id})
                .sort("created_at", -1))
            )

            for conv in conversations:
                conv["id"] = str(conv["_id"])
                del conv["_id"]
            return conversations
        except Exception as e:
            logger.error(f"Error getting conversation {e}")
            return []

    def update_conversation_title(self, conversation_id: str, user_id: str, title: str) -> bool:
        """Update conversation title."""
        try:
            result = self.conversations.update_one(
                {"_id": ObjectId(conversation_id), "user_id": user_id},
                {"$set": {"title": title}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating conversation title: {e}")
            return False
        

    def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        """Delete a conversation and all its messages."""
        try:
            conv = self.get_conversation(conversation_id, user_id)
            if not conv:
                return False
            # Delete all messages first
            self.messages.delete_many({"conversation_id": conversation_id})

            # Delete the conversation
            result = self.conversations.delete_one({"_id": ObjectId(conversation_id), "user_id": user_id})
            return result.deleted_count > 0
        except Exception:
            return False

    # Message operations
    def add_message(
        self, conversation_id: str, role: str, content: str, user_id: str = None
    ) -> str:
        """Add a message to a conversation."""

        if not self.conversations.find_one({"_id": ObjectId(conversation_id)}):
            raise ValueError(f"Conversation with ID {conversation_id} does not exist")
        
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
        )

        msg_dict = message.dict(exclude={'id'})
        result = self.messages.insert_one(msg_dict)

        self.conversations.update_one(
            {"_id": ObjectId(conversation_id)},
            {
                "$inc": {"message_count": 1},
                "$set": {"last_message_timestamp": datetime.now()}
            }
        )
        
        # Only update title for user messages and if user_id is provided
        if role == "user" and user_id:
            self._maybe_update_conversation_title(conversation_id, content, user_id)

        return str(result.inserted_id)

    def get_conversation_messages(self, conversation_id: str, user_email: str) -> List[dict]:
        """Get all messages for a conversation if user owns it."""
        try:
            # First verify user owns this conversation
            user = self.get_user_by_email(user_email)
            if not user:
                return []
            
            conversation = self.get_conversation(conversation_id, user["id"])
            if not conversation:
                return []
            
            # Get messages
            messages = list(self.messages.find(
                {"conversation_id": conversation_id}
            ).sort("timestamp", 1))
            
            for msg in messages:
                msg["id"] = str(msg["_id"])
                del msg["_id"]
            
            return messages
        except Exception as e:
            logger.error(f"Error getting messages: {e}")
            return []

    def _maybe_update_conversation_title(
        self, conversation_id: str, first_message: str, user_id: str
    ):
        """Update conversation title based on first message if title is default."""
        try:
            conversation = self.get_conversation(conversation_id, user_id)
            if conversation and conversation.get('title') in ["New Conversation", "New Chat"]:
                # Generate a simple title from the first few words of the message
                words = first_message.split()[:4]  # Take first 4 words
                new_title = ' '.join(words)
                if len(new_title) > 50:
                    new_title = new_title[:47] + "..."
                
                self.update_conversation_title(conversation_id, user_id, new_title)
        except Exception as e:
            logger.error(f"Error updating conversation title: {e}")

    def get_message_count(self, conversation_id: str) -> int:
        """Get total number of messages in a conversation."""
        return self.messages.count_documents({"conversation_id": conversation_id})
    
    # Non-authenticated operations (for no-auth API)
    def create_conversation_no_auth(self, title: str = None) -> str:
        """Create a new conversation without user authentication."""
        if title is None:
            title = "New Conversation"

        conversation_data = {
            "title": title,
            "created_at": datetime.now(),
            "message_count": 0,
            "last_message_timestamp": None
        }
        result = self.conversations.insert_one(conversation_data)
        return str(result.inserted_id)

    def get_all_conversations(self) -> List[dict]:
        """Get all conversations (no user filtering)."""
        try:
            conversations = []
            for conv in self.conversations.find():
                conv["id"] = str(conv["_id"])
                del conv["_id"]
                conversations.append(conv)
            return conversations
        except Exception as e:
            logger.error(f"Error getting conversations: {e}")
            return []

    def get_conversation_no_auth(self, conversation_id: str) -> Optional[dict]:
        """Get conversation by ID without user authentication."""
        try:
            conv_data = self.conversations.find_one({"_id": ObjectId(conversation_id)})
            if conv_data:
                conv_data["id"] = str(conv_data["_id"])
                del conv_data["_id"]
                return conv_data
            return None
        except Exception as e:
            logger.error(f"Error getting conversation: {e}")
            return None

    def delete_conversation_no_auth(self, conversation_id: str) -> bool:
        """Delete a conversation and all its messages without user authentication."""
        try:
            # Delete all messages first
            self.messages.delete_many({"conversation_id": conversation_id})
            # Delete the conversation
            result = self.conversations.delete_one({"_id": ObjectId(conversation_id)})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting conversation: {e}")
            return False

    def get_conversation_messages_no_auth(self, conversation_id: str) -> List[dict]:
        """Get all messages in a conversation without user authentication."""
        try:
            messages = []
            for msg in self.messages.find({"conversation_id": conversation_id}).sort("timestamp", 1):
                msg["id"] = str(msg["_id"])
                del msg["_id"]
                messages.append(msg)
            return messages
        except Exception as e:
            logger.error(f"Error getting messages: {e}")
            return []

    def save_message_no_auth(self, conversation_id: str, content: str, role: str = "user") -> str:
        """Save a message without user authentication."""
        try:
            message_data = {
                "conversation_id": conversation_id,
                "role": role,
                "content": content,
                "timestamp": datetime.now(),
                "message_type": "text"
            }
            result = self.messages.insert_one(message_data)
            
            # Update conversation metadata
            self.conversations.update_one(
                {"_id": ObjectId(conversation_id)},
                {
                    "$inc": {"message_count": 1},
                    "$set": {"last_message_timestamp": datetime.now()}
                }
            )
            
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Error saving message: {e}")
            raise

class ChatbotAPI:
    def __init__(self, db: DatabaseManager):
        self.db = db
    
    def login_user(self, email: str, password: str) -> dict:
        """Handle user login."""
        user = self.db.authenticate_user(email, password)
        if user:
            return {
                "success": True,
                "user": user,
                "message": "Login successful"
            }
        return {
            "success": False,
            "user": None,
            "message": "Invalid email or password"
        }
    
    def get_user_dashboard(self, email: str) -> dict:
        """Get user info and conversations for dashboard."""
        user = self.db.get_user_by_email(email)
        if not user:
            return {"success": False, "message": "User not found"}
        
        conversations = self.db.get_user_conversations(user["id"])
        
        return {
            "success": True,
            "user": user,
            "conversations": conversations
        }
    
    def load_conversation(self, conversation_id: str, user_email: str) -> dict:
        """Load a specific conversation with its messages."""
        messages = self.db.get_conversation_messages(conversation_id, user_email)
        
        if not messages and conversation_id:
            return {"success": False, "message": "Conversation not found or access denied"}
        
        return {
            "success": True,
            "conversation_id": conversation_id,
            "messages": messages
        }
    
    def create_new_chat(self, user_email: str, title: str = "New Chat") -> dict:
        """Create a new conversation for the user."""
        user = self.db.get_user_by_email(user_email)
        if not user:
            return {"success": False, "message": "User not found"}
        
        conversation_id = self.db.create_conversation(user["id"], title)
        
        if conversation_id:
            return {
                "success": True,
                "conversation_id": conversation_id,
                "message": "New conversation created"
            }
        
        return {"success": False, "message": "Failed to create conversation"}
    
    def send_message(self, conversation_id: str, user_email: str, content: str, role: str = "user") -> dict:
        """Send a message in a conversation."""
        # Verify user owns the conversation
        user = self.db.get_user_by_email(user_email)
        if not user:
            return {"success": False, "message": "User not found"}
        
        conversation = self.db.get_conversation(conversation_id, user["id"])
        if not conversation:
            return {"success": False, "message": "Conversation not found or access denied"}
        
        # Pass user_id to add_message for title updates
        message_id = self.db.add_message(conversation_id, role, content, user["id"])
        
        if message_id:
            return {
                "success": True,
                "message_id": message_id,
                "content": content,
                "message": "Message sent successfully"
            }
        
        return {"success": False, "message": "Failed to send message"}