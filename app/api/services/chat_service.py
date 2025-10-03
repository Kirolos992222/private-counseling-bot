from unittest import result
from app.core.src.workflow import bot
from app.core.agents.agents import format_history_with_summary
from app.api.helpers.chat_helpers import get_summarized_chat_history, summarize_response
from typing import Optional
import json
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from app.api.services.conversation_services import ConversationService
from app.api.services.message_services import MessageService


class ChatService:
    def __init__(self, conversation_id: str):
        self.bot = bot
        self.conversation_id = conversation_id
        self.conversation_service = ConversationService()
        self.message_service = MessageService()
        self.conversation_messages = get_summarized_chat_history(self.conversation_id)

    def _format_history(self, conversation_messages):
        return format_history_with_summary(conversation_messages)

    def _save_excluded_ids(self, current_exclude_ids, excluded_ids):
        try:
            print(f"DEBUG _save_excluded_ids called:")
            print(f"  current_exclude_ids: {current_exclude_ids}")
            print(f"  excluded_ids (to save): {excluded_ids}")
            print(f"  are they different? {current_exclude_ids != excluded_ids}")
            
            if current_exclude_ids != excluded_ids:
                print(f"DEBUG: Updating conversation {self.conversation_id} with excluded_ids: {excluded_ids}")
                result = self.conversation_service.update_excluded_ids(
                    self.conversation_id, 
                    excluded_ids
                )
                print(f"DEBUG: Update result: {result}")
            else:
                print(f"DEBUG: Not updating - excluded_ids are the same")
        except Exception as e:
            print(f"Error saving excluded_ids: {e}")  # Better logging

    def _send_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        summary: Optional[str],
        rewritten_query: Optional[str],
    ):
        try:
            self.message_service.send_message(
                conversation_id, role, content, summary, rewritten_query
            )
        except Exception as e:
            pass  # Error sending message

    def _convert_to_langchain_messages(self, history):
        """Convert database message format to LangChain messages"""
        langchain_messages = []

        for msg in history:
            if msg.get("role") == "user":
                langchain_messages.append(HumanMessage(content=msg["content"]))
            elif msg.get("role") == "assistant":
                langchain_messages.append(AIMessage(content=msg["content"]))
            elif msg.get("role") == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))

        return langchain_messages
    
    def get_excluded_ids(self):
        result = self.conversation_service.get_conversation(self.conversation_id)
        if result.get("success"):
            return result["conversation"].get("excluded_ids", [])
        return []

    async def stream_chat(self, user_input: str, excluded_ids: list):
        full_response = ""

        try:
            print(f"DEBUG ChatService received:")
            print(f"  user_input: '{user_input}'")
            print(f"  stored conversation_messages count: {len(self.conversation_messages)}")
            print(f"  passed excluded_ids: {excluded_ids}")

            # ✅ Use the stored conversation history from DB, not the parameter
            actual_conversation_history = self.conversation_messages

            # Convert to LangChain message format
            langchain_messages = self._convert_to_langchain_messages(
                actual_conversation_history
            )

            print(
                f"DEBUG: Using {len(langchain_messages)} messages from conversation history"
            )

            actual_excluded_ids = excluded_ids or self.get_excluded_ids()
            print(f"DEBUG: Using excluded_ids: {actual_excluded_ids}")
            print(f"DEBUG ChatService excluded_ids details:")
            print(f"  excluded_ids parameter: {excluded_ids}")
            print(f"  self.get_excluded_ids(): {self.get_excluded_ids()}")
            print(f"  final actual_excluded_ids: {actual_excluded_ids}")
            print(f"  type: {type(actual_excluded_ids)}")
            print(f"  len: {len(actual_excluded_ids) if actual_excluded_ids else 'None'}")

            # Stream only string content from workflow
            async for chunk in bot.stream_workflow(
                user_input, actual_excluded_ids, langchain_messages
            ):
                if chunk and isinstance(chunk, str):
                    full_response += chunk
                    # Send properly formatted SSE with JSON encoding
                    escaped_chunk = json.dumps(chunk, ensure_ascii=False)
                    yield f"data: {escaped_chunk}\n\n"

            # After streaming is complete, get metadata and save to database
            metadata = bot.get_stream_metadata()    

            if metadata.get("completed"):
                rewritten_query = metadata.get("rewritten_query")
                current_excluded_ids = metadata.get("excluded_ids", [])

                # Save excluded IDs
                print(f"DEBUG: Saving excluded_ids:")
                print(f"  actual_excluded_ids (old): {actual_excluded_ids}")
                print(f"  current_excluded_ids (new): {current_excluded_ids}")
                print(f"  are they different? {current_excluded_ids != actual_excluded_ids}")
                
                if current_excluded_ids != actual_excluded_ids:
                    print(f"DEBUG: Calling _save_excluded_ids({actual_excluded_ids}, {current_excluded_ids})")
                    self._save_excluded_ids(actual_excluded_ids, current_excluded_ids)
                else:
                    print(f"DEBUG: Not saving excluded_ids - they are the same")

                # ✅ Save user message FIRST
                self._send_message(
                    self.conversation_id, "user", user_input, None, rewritten_query
                )

                # ✅ Save assistant message with complete response
                if full_response.strip():
                    try:
                        summary = summarize_response(full_response)
                    except Exception as e:
                        print(f"Error summarizing response: {e}")
                        summary = (
                            full_response[:200] + "..."
                            if len(full_response) > 200
                            else full_response
                        )

                    self._send_message(
                        self.conversation_id, "assistant", full_response, summary, None
                    )
                    print(f"✅ Saved assistant message to DB")

            # Send completion signal
            yield "data: [DONE]\n\n"

        except Exception as e:
            # Better error logging
            print(f"ERROR in stream_chat: {str(e)}")
            import traceback

            print(f"Full traceback: {traceback.format_exc()}")

            # Send error message in proper format
            error_data = {"error": "Stream interrupted", "message": str(e)}
            yield f"data: {json.dumps(error_data)}\n\n"
            yield "data: [DONE]\n\n"
