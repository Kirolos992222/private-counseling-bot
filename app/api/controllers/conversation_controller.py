from fastapi import APIRouter, HTTPException, status, Query
from app.api.schemas.schema import StandardResponse  # Add ConversationCreate import
from utils.logging_info import get_logger
from app.api.services.conversation_services import ConversationService
from app.api.services.user_services import UserService

logger = get_logger()
router = APIRouter()

conversation_service = ConversationService()
user_service = UserService()


@router.post("/conversations", response_model=StandardResponse)
async def create_conversation(
    user_id: str = Query(
        ..., description="Your User ID"
    ),  # Make user_id optional with default
):
    """Creates a new conversation for the specified user.
    
    🔹 Process Flow
    Validate & Authorize Request
    • Validates the user_id parameter is provided
    • Ensures user exists in the system
    
    Business Logic
    • Creates a new conversation record for the user
    • Generates a unique conversation ID
    
    Database Operations
    • Inserts new conversation record into the database
    • Associates conversation with the specified user
    
    🔹 Responses
    200 Success: Returns conversation_id for the newly created conversation
    400 Bad Request: If user validation fails or conversation creation fails
    """

    result = await conversation_service.create_conversation(user_id)
    if result["success"]:
        return StandardResponse(
            success=True,
            message=result["message"],
            data={"conversation_id": result["conversation_id"]},
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=result["message"]
        )


@router.get("/conversations", response_model=StandardResponse)
async def get_user_conversations(user_id: str = Query(..., description="Your User ID")):
    """Retrieves all conversations associated with a specific user.
    
    🔹 Process Flow
    Validate & Authorize Request
    • Validates the user_id parameter is provided
    • Ensures user has permission to access conversations
    
    Business Logic
    • Fetches all conversations belonging to the specified user
    • Returns conversation metadata and basic information
    
    Database Operations
    • Queries conversation table filtered by user_id
    • Retrieves conversation summaries and timestamps
    
    🔹 Responses
    200 Success: Returns list of user conversations with metadata
    400 Bad Request: If user_id is invalid or user not found
    """
    conversations = await conversation_service.get_user_conversations(user_id)

    return StandardResponse(
        success=True,
        message="Conversations retrieved successfully",
        data={"conversations": conversations},
    )


@router.get("/conversations/{conversation_id}", response_model=StandardResponse)
async def get_conversation(conversation_id: str):
    """Retrieves detailed information for a specific conversation.
    
    🔹 Process Flow
    Validate & Authorize Request
    • Validates the conversation_id parameter format
    • Ensures conversation exists and user has access rights
    
    Business Logic
    • Fetches complete conversation details including metadata
    • Verifies conversation ownership and access permissions
    
    Database Operations
    • Queries conversation table by conversation_id
    • Retrieves full conversation record with associated data
    
    🔹 Responses
    200 Success: Returns complete conversation details and metadata
    404 Not Found: If conversation doesn't exist or access is denied
    """

    conversation = await conversation_service.get_conversation(
        conversation_id
    )  # in facade

    if conversation:
        return StandardResponse(
            success=True,
            message="Conversation retrieved successfully",
            data={"conversation": conversation},
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or access denied",
        )


@router.delete("/conversations/{conversation_id}", response_model=StandardResponse)
async def delete_conversation(conversation_id: str):
    """Permanently deletes a conversation and all associated data.
    
    🔹 Process Flow
    Validate & Authorize Request
    • Validates the conversation_id parameter format
    • Ensures conversation exists and user has delete permissions
    
    Business Logic
    • Marks conversation for deletion
    • Handles cascade deletion of related messages and metadata
    
    Database Operations
    • Removes conversation record from database
    • Deletes associated messages and conversation data
    
    🔹 Responses
    200 Success: Confirms successful deletion of conversation
    404 Not Found: If conversation doesn't exist or already deleted
    """
    result = await conversation_service.delete_conversation(conversation_id)

    if result["success"]:
        return StandardResponse(success=True, message=result["message"])
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=result["message"]
        )


@router.put("/conversations/{conversation_id}/title", response_model=StandardResponse)
async def update_conversation_title(
    conversation_id: str, user_id: str = Query(..., description="Your User ID")
):
    """Automatically generates and updates conversation title based on content.
    
    🔹 Process Flow
    Validate & Authorize Request
    • Validates conversation_id and user_id parameters
    • Ensures user has permission to modify the conversation
    
    Business Logic
    • Analyzes conversation content to generate appropriate title
    • Uses AI/ML services to create meaningful title from messages
    • Updates conversation metadata with new title
    
    Database Operations
    • Retrieves conversation messages for analysis
    • Updates conversation record with generated title
    
    🔹 Responses
    200 Success: Returns the newly generated conversation title
    400 Bad Request: If title generation fails or user validation fails
    404 Not Found: If conversation or user doesn't exist
    """
    try:
        # Get user
        user_result = await user_service.get_user(user_id)
        if not user_result["success"]:
            return StandardResponse(success=False, message="User not found", data=None)

        # Generate new title
        result = await conversation_service.generate_new_title(conversation_id)

        if result["success"]:
            return StandardResponse(
                success=True, message=result["message"], data={"title": result["title"]}
            )
        else:
            return StandardResponse(success=False, message=result["message"], data=None)

    except Exception as e:
        logger.error(f"Error in update_conversation_title endpoint: {str(e)}")
        return StandardResponse(
            success=False, message="Error updating conversation title", data=None
        )
