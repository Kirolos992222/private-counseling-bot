from typing import Optional, Dict, Any, List, AsyncGenerator
from app.api.repositories import (
    UserRepository, 
    ConversationRepository, 
    MessageRepository
)
from app.core.src.workflow import bot
from langchain_openai import ChatOpenAI
from utils.logging_info import get_logger
from langsmith import tracing_context
import asyncio


class ChatService:
    """Service layer for chat operations integrating with workflow."""
    
    def __init__(self):
        self.user_repo = UserRepository()
        self.conversation_repo = ConversationRepository()
        self.message_repo = MessageRepository()
        self.logger = get_logger()
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0.0)
    
    def get_summarized_chat_history(self, conversation_id: str, user_email: str) -> List[Dict[str, Any]]:
        """Get chat history with summarized assistant messages for a user."""
        try:
            user = self.user_repo.find_by_email(user_email)
            if not user:
                return []
            
            # Get conversation messages
            messages = self.message_repo.find_by_conversation_id(conversation_id)
            
            # Return messages (summaries will be used later in formatting)
            return messages
        except Exception as e:
            self.logger.error("Error getting chat history: %s", e)
            return []
    
    def summarize_response(self, response_content: str) -> str:
        """Generate a summary of the assistant response."""
        try:
            # Use simple truncation for now, can be enhanced with LLM summarization later
            if len(response_content) <= 200:
                return response_content
            
            return response_content[:197] + "..."
        except Exception as e:
            self.logger.error("Error summarizing response: %s", e)
            return response_content[:200] if len(response_content) > 200 else response_content
    
    async def stream_chat_response(
        self, 
        conversation_id: str, 
        user_email: str, 
        message_content: str
    ) -> AsyncGenerator[str, None]:
        """Stream chat response through workflow with proper message handling."""
        try:
            # Get user
            user = self.user_repo.find_by_email(user_email)
            if not user:
                yield "Error: User not found"
                return
            
            # Verify conversation ownership
            conversation = self.conversation_repo.find_by_user_and_id(conversation_id, user["_id"])
            if not conversation:
                yield "Error: Conversation not found or access denied"
                return
            
            # Get chat history BEFORE saving the current message
            conversation_hist = self.message_repo.find_by_conversation_id(conversation_id)
            
            # Format history using summaries for assistant messages, full content for user messages
            formatted_messages = []
            for msg in conversation_hist:
                if msg["role"] == "assistant" and msg.get("summary"):
                    formatted_messages.append({
                        "role": msg["role"],
                        "content": msg["summary"]
                    })
                else:
                    formatted_messages.append({
                        "role": msg["role"], 
                        "content": msg["content"]
                    })
            
            # Save user message
            user_message_result = self.message_repo.create_message(
                conversation_id=conversation_id,
                role="user",
                content=message_content
            )
            
            if not user_message_result:
                yield "Error: Failed to save user message"
                return
            
            # Maybe update conversation title based on first message
            await self._maybe_update_conversation_title(conversation_id, message_content, user["_id"])
            
            # Stream response through workflow
            response_content = ""
            run_id = None
            rewritten_query = None
            
            async for chunk in bot.stream_workflow(
                user_message=message_content,
                conversation_history=formatted_messages,
                conversation_id=conversation_id,
                current_user=user,
                db_manager=self.conversation_repo
            ):
                if isinstance(chunk, dict) and chunk.get("__stream_complete__"):
                    # Extract metadata from completion marker
                    run_id = chunk.get("run_id")
                    rewritten_query = chunk.get("rewritten_query")
                else:
                    response_content += str(chunk)
                    yield str(chunk)
            
            # Save assistant message with metadata
            if response_content:
                workflow_metadata = {}
                if rewritten_query:
                    workflow_metadata["rewritten_query"] = rewritten_query
                
                message_id = self.message_repo.create_message(
                    conversation_id=conversation_id,
                    role="assistant",
                    content=response_content,
                    langsmith_run_id=run_id,
                    workflow_metadata=workflow_metadata
                )
                
                # Update conversation message count
                if message_id:
                    self.conversation_repo.increment_message_count(conversation_id)
                    
                    # Background task to generate and update message summary
                    asyncio.create_task(self._update_message_summary_background(message_id, response_content))
        
        except Exception as e:
            self.logger.error("Error in stream_chat_response service: %s", e)
            yield f"Error: Internal server error"
    
    async def _maybe_update_conversation_title(
        self, conversation_id: str, first_message: str, user_id: str
    ):
        """Update conversation title based on first message if title is default."""
        try:
            # Check if the conversation has the default title
            conversation = self.conversation_repo.find_by_user_and_id(conversation_id, user_id)
            if not conversation:
                return
            
            default_titles = ['New Chat', 'New Session', 'New Conversation']
            if conversation.get('title') in default_titles:
                # Generate a simple title from the first few words of the message
                words = first_message.split()[:4]  # Take first 4 words
                new_title = ' '.join(words)
                if len(new_title) > 50:
                    new_title = new_title[:47] + "..."
                
                # Ensure we have a non-empty title
                if new_title.strip():
                    self.conversation_repo.update_title(conversation_id, user_id, new_title)
                    self.logger.info("Updated conversation title to: %s", new_title)
        except Exception as e:
            self.logger.error("Error updating conversation title: %s", e)
    
    async def _update_message_summary_background(self, message_id: str, content: str):
        """Background task to generate and update message summary"""
        try:
            with tracing_context(enabled=False):
                summary = self.summarize_response(content)
                self.message_repo.update_summary(message_id, summary)
        except Exception as e:
            self.logger.error("Error updating message summary: %s", e)
