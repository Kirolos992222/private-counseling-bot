# from app.db.database.database_facade import database_facade as db
# from app.core.src.workflow import bot
# from app.core.agents.agents import format_history_with_summary
# from app.api.helpers.chat_helpers import get_summarized_chat_history, summarize_response
# from typing import Optional
# import json

# class ChatService():
#     def __init__(self, conversation_id: str):
#         self.bot = bot  
#         self.conversation_id = conversation_id
#         self.conversation_messages = get_summarized_chat_history(self.conversation_id)
#         self.excluded_ids = db.get_conversation(self.conversation_id).get("excluded_ids", [])

#     def _format_history(self, conversation_messages):
#         return format_history_with_summary(conversation_messages)

#     def _save_excluded_ids(self, current_exclude_ids, excluded_ids):
#         try:
#             if current_exclude_ids != excluded_ids:
#                 db.update_excluded_ids(self.conversation_id, current_exclude_ids)
#         except Exception as e:
#             pass  # Error saving exclude_ids
            
#     def _send_message(self, conversation_id: str, role: str, content: str, summary: Optional[str], rewritten_query: Optional[str]):
#         try:
#             db.send_message(conversation_id, role, content, summary, rewritten_query)
#         except Exception as e:
#             pass  # Error sending message
            
#     async def stream_chat(self, user_input: str, conversation_messages: str, excluded_ids: list):
#         conversation_history = self._format_history(conversation_messages)
#         full_response = ""
#         rewritten_query = None
#         current_excluded_ids = None
        
#         try:
#             async for chunk in bot.stream_workflow(user_input, excluded_ids, conversation_history):
#                 if isinstance(chunk, dict) and "__stream_complete__" in chunk:
#                     # Handle completion data
#                     rewritten_query = chunk.get("rewritten_query")
#                     current_excluded_ids = chunk.get("excluded_ids")
                    
#                     # Save excluded IDs
#                     if current_excluded_ids:
#                         self._save_excluded_ids(current_excluded_ids, self.excluded_ids)

#                     # Save user message
#                     self._send_message(self.conversation_id, "user", user_input, None, rewritten_query)
                    
#                     # Save assistant message with complete response
#                     if full_response.strip():
#                         summary = summarize_response(full_response)
#                         self._send_message(self.conversation_id, "assistant", full_response, summary, None)
                    
#                     # Send completion signal
#                     yield "data: [DONE]\n\n"
#                     break
#                 else: 
#                     # Handle content chunks
#                     if chunk and isinstance(chunk, str):
#                         full_response += chunk
#                         # Send properly formatted SSE
#                         escaped_chunk = json.dumps(chunk, ensure_ascii=False)
#                         yield f"data: {escaped_chunk}\n\n"
                        
#         except Exception as e:
#             # Send error message
#             error_data = {"error": "Stream interrupted", "message": str(e)}
#             yield f"data: {json.dumps(error_data)}\n\n"
#             yield "data: [DONE]\n\n"