"""
Service Factory for managing service dependencies and database connections.
This provides a single point for service instantiation and dependency injection.
"""

from app.api.services import (
    UserService,
    ConversationService, 
    MessageService,
    ChatService,
    FeedbackService
)
from app.api.repositories import (
    UserRepository,
    ConversationRepository,
    MessageRepository, 
    FeedbackRepository
)


class ServiceFactory:
    """Factory for creating service instances with shared dependencies."""
    
    def __init__(self):
        # Initialize repositories (they handle their own DB connections)
        self._user_repo = None
        self._conversation_repo = None
        self._message_repo = None
        self._feedback_repo = None
        
        # Initialize services
        self._user_service = None
        self._conversation_service = None
        self._message_service = None
        self._chat_service = None
        self._feedback_service = None
    
    @property
    def user_repository(self) -> UserRepository:
        if self._user_repo is None:
            self._user_repo = UserRepository()
        return self._user_repo
    
    @property
    def conversation_repository(self) -> ConversationRepository:
        if self._conversation_repo is None:
            self._conversation_repo = ConversationRepository()
        return self._conversation_repo
    
    @property
    def message_repository(self) -> MessageRepository:
        if self._message_repo is None:
            self._message_repo = MessageRepository()
        return self._message_repo
    
    @property
    def feedback_repository(self) -> FeedbackRepository:
        if self._feedback_repo is None:
            self._feedback_repo = FeedbackRepository()
        return self._feedback_repo
    
    @property
    def user_service(self) -> UserService:
        if self._user_service is None:
            self._user_service = UserService()
        return self._user_service
    
    @property
    def conversation_service(self) -> ConversationService:
        if self._conversation_service is None:
            self._conversation_service = ConversationService()
        return self._conversation_service
    
    @property
    def message_service(self) -> MessageService:
        if self._message_service is None:
            self._message_service = MessageService()
        return self._message_service
    
    @property
    def chat_service(self) -> ChatService:
        if self._chat_service is None:
            self._chat_service = ChatService()
        return self._chat_service
    
    @property
    def feedback_service(self) -> FeedbackService:
        if self._feedback_service is None:
            self._feedback_service = FeedbackService()
        return self._feedback_service


# Global service factory instance
service_factory = ServiceFactory()
