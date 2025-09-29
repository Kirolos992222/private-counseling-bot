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

        # ✅ Get the existing conversation history from DB
        self.conversation_messages = get_summarized_chat_history(self.conversation_id)
        self.excluded_ids = self.conversation_service.get_conversation(
            self.conversation_id
        ).get("excluded_ids", [])

    def _format_history(self, conversation_messages):
        return format_history_with_summary(conversation_messages)

    def _save_excluded_ids(self, current_exclude_ids, excluded_ids):
        try:
            if current_exclude_ids != excluded_ids:
                self.conversation_service.update_excluded_ids(
                    self.conversation_id, current_exclude_ids
                )
        except Exception as e:
            pass  # Error saving exclude_ids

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

    async def stream_chat(self, user_input: str, excluded_ids: list = None):
        full_response = ""
        run_id = None

        try:
            print(f"DEBUG ChatService received:")
            print(f"  user_input: '{user_input}'")
            print(
                f"  stored conversation_messages count: {len(self.conversation_messages)}"
            )

            # ✅ Use the stored conversation history from DB, not the parameter
            actual_conversation_history = self.conversation_messages

            # Convert to LangChain message format
            langchain_messages = self._convert_to_langchain_messages(
                actual_conversation_history
            )

            print(
                f"DEBUG: Using {len(langchain_messages)} messages from conversation history"
            )

            # Use stored excluded_ids if not provided
            actual_excluded_ids = excluded_ids or self.excluded_ids

            # Stream only string content from workflow
            # Stream only string content from workflow
            async for chunk in bot.stream_workflow(
                user_input, actual_excluded_ids, langchain_messages
            ):
                if isinstance(chunk, str) and chunk:
                    full_response += chunk
                    # Send properly formatted SSE with JSON encoding
                    if len(chunk) == 36 and chunk.count("-") == 4:
                        continue
                    escaped_chunk = json.dumps(chunk, ensure_ascii=False)
                    yield f"data: {escaped_chunk}\n\n"

            # After streaming is complete, get the run_id from the workflow instance
            run_id = getattr(bot, "current_run_id", None)

            # After streaming is complete, get metadata from workflow instance attributes
            stream_completed = getattr(bot, "stream_completed", False)
            rewritten_query = getattr(bot, "rewritten_query", None)
            current_excluded_ids = getattr(
                bot, "current_exclude_ids", actual_excluded_ids
            )

            if stream_completed:
                # Save excluded IDs
                if current_excluded_ids != actual_excluded_ids:
                    self._save_excluded_ids(current_excluded_ids, self.excluded_ids)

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

            # Send completion signal with run_id
            completion_data = {"status": "completed", "run_id": run_id}
            yield f"data: {json.dumps(completion_data)}\n\n"
            yield "data: [DONE]\n\n"

        except Exception as e:
            # Better error logging
            print(f"ERROR in stream_chat: {str(e)}")
            import traceback

            print(f"Full traceback: {traceback.format_exc()}")

            # Send error message in proper format
            error_data = {
                "error": "Stream interrupted",
                "message": str(e),
                "run_id": run_id,
            }
            yield f"data: {json.dumps(error_data)}\n\n"
            yield "data: [DONE]\n\n"
