"""Database manager for CRUD operations."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from bson import ObjectId
from pymongo.database import Database
from app.db.schemas.User import User
from app.db.schemas.Conversation import Conversation
from app.db.schemas.Message import Message
from app.db.schemas.feedback import FeedbackSchema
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
        self.feedback = self.db.feedback

        # Create indexes for better performance
        self.users.create_index("email", unique=True)
        self.users.create_index("username", unique=True)
        self.conversations.create_index("user_id")
        self.messages.create_index("conversation_id")
        self.feedback.create_index("conversation_id")
        self.feedback.create_index("user_id")


    def initialize(self):
        """Initialize database connection and collections."""
        if self.db is None:
            self.db = get_database()

        self.users = self.db.users
        self.conversations = self.db.conversations
        self.messages = self.db.messages
        self.feedback = self.db.feedback

        # Create indexes for better performance
        self._create_indexes()

    def _create_indexes(self):
        """Create database indexes for better performance."""
        try:
            self.users.create_index("email", unique=True)
            self.users.create_index("username", unique=True)
            self.conversations.create_index("user_id")
            self.messages.create_index("conversation_id")
            self.feedback.create_index("conversation_id")
            self.feedback.create_index("user_id")
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")


    # User operations
    def create_user(self, username: str, email: str) -> str:
        """Create a new user and return user_id."""
        # Hash the plain password here
        # hashed_password = self.hash_password(password)
        user = User(username=username, email=email)

        try:
            user_dict = user.dict(exclude={'id'})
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
                user_doc["id"] = str(user_doc["_id"])
                del user_doc["_id"]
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
            # Check if conversation exists and belongs to user first
            conv = self.get_conversation(conversation_id, user_id)
            if not conv:
                print(f"❌ Conversation {conversation_id} not found for user {user_id}")
                return False
            
            print(f"🗑️  Deleting conversation {conversation_id} for user {user_id}")
            
            # Delete all messages first
            message_result = self.messages.delete_many({"conversation_id": conversation_id})
            print(f"🗑️  Deleted {message_result.deleted_count} messages")

            # Delete the conversation
            result = self.conversations.delete_one({
                "_id": ObjectId(conversation_id), 
                "user_id": user_id
            })
            
            print(f"🗑️  Conversation deletion result: {result.deleted_count}")
            success = result.deleted_count > 0
            
            if success:
                print(f"✅ Successfully deleted conversation {conversation_id}")
            else:
                print(f"❌ Failed to delete conversation {conversation_id}")
                
            return success
        except Exception as e:
            print(f"❌ Error deleting conversation {conversation_id}: {e}")
            import traceback
            traceback.print_exc()
            return False

    # Message operations
    def add_message(
        self, 
        conversation_id: str, 
        role: str, 
        content: str, 
        user_id: str = None,
        langsmith_run_id: str = None,
        workflow_metadata: dict = None,
        summary: str = None
    ) -> str:
        """Add a message to a conversation."""

        if not self.conversations.find_one({"_id": ObjectId(conversation_id)}):
            raise ValueError(f"Conversation with ID {conversation_id} does not exist")
        
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            langsmith_run_id=langsmith_run_id,
            workflow_metadata=workflow_metadata,
            summary=summary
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

    def update_message_summary(self, message_id: str, summary: str) -> bool:
        """Update a message with its summary."""
        try:
            result = self.messages.update_one(
                {"_id": ObjectId(message_id)},
                {"$set": {"summary": summary, "updated_at": datetime.utcnow()}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating message summary: {e}")
            return False
    
    # Feedback operations
    def create_feedback(
        self,
        user_id: str,
        conversation_id: str,
        rating: int,
        user_name: str,
        comment: Optional[str] = None,
        message_id: Optional[str] = None,
        langsmith_feedback_id: Optional[str] = None,
        langsmith_run_id: Optional[str] = None
    ) -> str:
        """Create a new feedback record."""
        try:
            # Validate that conversation exists and belongs to user
            conversation = self.get_conversation(conversation_id, user_id)
            if not conversation:
                raise ValueError("Conversation not found or access denied")
            
            # Validate rating range
            if not (1 <= rating <= 5):
                raise ValueError("Rating must be between 1 and 5")
            
            feedback_doc = FeedbackSchema.create_document(
                user_id=user_id,
                conversation_id=conversation_id,
                rating=rating,
                user_name=user_name,
                comment=comment,
                message_id=message_id,
                langsmith_feedback_id=langsmith_feedback_id,
                langsmith_run_id=langsmith_run_id
            )
            
            result = self.feedback.insert_one(feedback_doc)
            return str(result.inserted_id)
            
        except Exception as e:
            logger.error(f"Error creating feedback: {e}")
            raise e
    
    def get_feedback(self, feedback_id: str, user_id: str) -> Optional[dict]:
        """Get feedback by ID if user owns it."""
        try:
            feedback_doc = self.feedback.find_one({
                "_id": ObjectId(feedback_id),
                "user_id": user_id
            })
            
            if feedback_doc:
                return FeedbackSchema.to_response_format(feedback_doc)
            return None
            
        except Exception as e:
            logger.error(f"Error getting feedback: {e}")
            return None
    
    def get_conversation_feedback(self, conversation_id: str, user_id: str) -> List[dict]:
        """Get all feedback for a conversation if user owns it."""
        try:
            # Verify user owns the conversation
            conversation = self.get_conversation(conversation_id, user_id)
            if not conversation:
                return []
            
            feedback_docs = list(self.feedback.find({
                "conversation_id": conversation_id
            }).sort("created_at", -1))
            
            return [FeedbackSchema.to_response_format(doc) for doc in feedback_docs]
            
        except Exception as e:
            logger.error(f"Error getting conversation feedback: {e}")
            return []
    
    def get_user_feedback(self, user_id: str, limit: int = 50) -> List[dict]:
        """Get all feedback by a user."""
        try:
            feedback_docs = list(self.feedback.find({
                "user_id": user_id
            }).sort("created_at", -1).limit(limit))
            
            return [FeedbackSchema.to_response_format(doc) for doc in feedback_docs]
            
        except Exception as e:
            logger.error(f"Error getting user feedback: {e}")
            return []
    
    def update_feedback_langsmith_id(
        self,
        feedback_id: str,
        user_id: str,
        langsmith_feedback_id: str
    ) -> bool:
        """Update feedback with LangSmith feedback ID."""
        try:
            result = self.feedback.update_one(
                {"_id": ObjectId(feedback_id), "user_id": user_id},
                {
                    "$set": {
                        "langsmith_feedback_id": langsmith_feedback_id,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error updating feedback LangSmith ID: {e}")
            return False


class ChatbotAPI:
    def __init__(self, db: DatabaseManager):
        self.db = db
    
    def login_user(self, email: str) -> dict:
        """Handle user login."""
        user = self.db.authenticate_user(email)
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
    
    def send_message(
        self, 
        conversation_id: str, 
        user_email: str, 
        content: str, 
        role: str = "user",
        langsmith_run_id: str = None,
        workflow_metadata: dict = None,
        summary: str = None
    ) -> dict:
        """Send a message in a conversation."""
        # Verify user owns the conversation
        user = self.db.get_user_by_email(user_email)
        if not user:
            return {"success": False, "message": "User not found"}
        
        conversation = self.db.get_conversation(conversation_id, user["id"])
        if not conversation:
            return {"success": False, "message": "Conversation not found or access denied"}
        
        # Pass user_id and additional metadata to add_message
        message_id = self.db.add_message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            user_id=user["id"],
            langsmith_run_id=langsmith_run_id,
            workflow_metadata=workflow_metadata,
            summary=summary
        )
        
        if message_id:
            return {
                "success": True,
                "message_id": message_id,
                "content": content,
                "message": "Message sent successfully"
            }
        
        return {"success": False, "message": "Failed to send message"}

    def update_message_summary(self, message_id: str, summary: str) -> bool:
        """Update a message with its summary."""
        return self.db.update_message_summary(message_id, summary)


db = DatabaseManager()
api = ChatbotAPI(db)
