from fastapi import APIRouter, HTTPException, status, Depends, Query
from app.api.helpers.auth_helpers import get_current_user
from app.api.schemas.schema import StandardResponse, ConversationCreate  # Add ConversationCreate import
from utils.logging_info import get_logger
from typing import Dict, Any
from app.db.database.database_facade import database_facade
from app.api.services.conversation_services import ConversationService
from app.api.services.user_services import UserService


logger = get_logger()
router = APIRouter()

conversation_service = ConversationService()
user_service = UserService()


@router.post("/conversations", response_model=StandardResponse)
async def create_conversation(
    request: ConversationCreate,
    email: str = Query(..., description="User email address"),
    username: str = Query("default_user", description="Your User Name"),  # Make username optional with default
):
    """Create a new conversation."""
    try:
        title = request.title

        # Try to get existing user, if not found create new user
        try:
            current_user = await get_current_user(email)
        except HTTPException as e:

            if e.status_code in [
                status.HTTP_404_NOT_FOUND,
                status.HTTP_401_UNAUTHORIZED,
            ]:
                # User not found or unauthorized (user doesn't exist), create new user
                logger.info(
                    f"User with email {email} not found (status: {e.status_code}). Creating new user."
                )

                # Create new user
                create_user_result = user_service.create_user(
                    {"email": email, "username": username}
                )

                if not create_user_result["success"]:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Failed to create user: {create_user_result['message']}",
                    )

                # Get the newly created user
                try:
                    current_user = await get_current_user(email)
                    logger.info(f"Successfully created and authorized user: {email}")
                except HTTPException:
                    # If still can't get user after creation, there might be an auth issue
                    # Let's get the user directly from the service instead
                    user_result = user_service.get_user_by_email(email)
                    if user_result["success"]:
                        current_user = user_result["user"]
                        logger.info(f"Retrieved newly created user directly: {email}")
                    else:
                        raise HTTPException(
                            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Failed to retrieve newly created user",
                        )
            else:
                # Re-raise if it's a different HTTP exception
                raise

        result = conversation_service.create_conversation(current_user["_id"], title)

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

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in create_conversation endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get("/conversations", response_model=StandardResponse)
async def get_user_conversations(
    email: str = Query(..., description="User email address")
):
    """Get all conversations for a user."""
    try:
        # Get user info using email from query parameter
        current_user = await get_current_user(email)

        conversations = conversation_service.get_user_conversations(
            current_user["_id"]
        )  # in facade

        return StandardResponse(
            success=True,
            message="Conversations retrieved successfully",
            data={"conversations": conversations},
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in get_user_conversations endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get("/conversations/{conversation_id}", response_model=StandardResponse)
async def get_conversation(conversation_id: str):
    """Get a specific conversation."""
    try:
        conversation = conversation_service.get_conversation(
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

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in get_conversation endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.delete("/conversations/{conversation_id}", response_model=StandardResponse)
async def delete_conversation(conversation_id: str):
    """Delete a conversation."""
    try:
        result = conversation_service.delete_conversation(conversation_id)

        if result["success"]:
            return StandardResponse(success=True, message=result["message"])
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=result["message"]
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in delete_conversation endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )
