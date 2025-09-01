from .conversation_services import ConversationService
from .message_services import MessageService
from app.core.src.workflow import bot
from app.core.agents.agents import format_history_with_summary
from app.api.helpers.chat_helpers import get_summarized_chat_history, summarize_response
from typing import Optional
import json

class ChatService():
    def __init__(self, conversation_id: str):
        self.conversation_service = ConversationService()
        self.message_service = MessageService()
        self.bot = bot  
        self.conversation_id = conversation_id
        self.conversation_messages = get_summarized_chat_history(self.conversation_id)
        self.excluded_ids = self.conversation_service.get_conversation(self.conversation_id).get("excluded_ids", [])

    def _format_history(self, conversation_messages):
        return format_history_with_summary(conversation_messages)

    def _save_excluded_ids(self, current_exclude_ids, excluded_ids):
        try:
            if current_exclude_ids != excluded_ids:
                self.conversation_service.update_excluded_ids(self.conversation_id, current_exclude_ids)
        except Exception as e:
            pass  # Error saving exclude_ids
            
    def _send_message(self, conversation_id: str, role: str, content: str, summary: Optional[str], rewritten_query: Optional[str]) -> Optional[str]:
        try:
            return self.message_service.send_message(conversation_id, role, content, summary, rewritten_query)
        except Exception as e:
            print(f"❌ Error sending message: {e}")
            return None
            
    async def stream_chat(self, user_input: str, conversation_messages: str, excluded_ids: list):
        print(f"🚀 Starting chat stream for input: {user_input[:50]}...")
        conversation_history = self._format_history(conversation_messages)
        full_response = ""
        rewritten_query = None
        current_excluded_ids = None
        ai_message_id = None
        
        try:
            async for chunk in bot.stream_workflow(user_input, excluded_ids, conversation_history):
                if isinstance(chunk, dict) and "__stream_complete__" in chunk:
                    # Handle completion data
                    rewritten_query = chunk.get("rewritten_query")
                    current_excluded_ids = chunk.get("excluded_ids")
                    
                    # Save excluded IDs
                    if current_excluded_ids:
                        self._save_excluded_ids(current_excluded_ids, self.excluded_ids)

                    # Save user message
                    self._send_message(self.conversation_id, "user", user_input, None, rewritten_query)
                    
                    # Save assistant message with complete response
                    if full_response.strip():
                        summary = summarize_response(full_response)
                        ai_message_id = self._send_message(self.conversation_id, "assistant", full_response, summary, None)
                    
                    # Send completion signal with structured format
                    completion_data = {
                        "type": "complete",
                        "ai_message_id": ai_message_id,
                        "run_id": f"run_{self.conversation_id}_{len(conversation_messages)}"
                    }
                    yield f"data: {json.dumps(completion_data)}\n\n"
                    yield "data: [DONE]\n\n"
                    break
                else: 
                    # Handle content chunks with structured format
                    if chunk and isinstance(chunk, str):
                        full_response += chunk
                        # Send structured content chunk
                        content_data = {
                            "type": "content",
                            "chunk": chunk
                        }
                        yield f"data: {json.dumps(content_data)}\n\n"
                        
        except Exception as e:
            print(f"❌ Chat stream error: {e}")
            # Send error message
            error_data = {"type": "error", "message": f"Stream interrupted: {str(e)}"}
            yield f"data: {json.dumps(error_data)}\n\n"
            yield "data: [DONE]\n\n"