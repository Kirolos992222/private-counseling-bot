from fastapi import APIRouter, HTTPException, status, Depends
from app.api.schemas.schema import StandardResponse, UserLogin, UserRegister
from app.api.helpers.clerk_auth import get_current_user_email
from utils.logging_info import get_logger
from typing import Dict, Any
from app.api.services.user_services import UserService

logger = get_logger()
router = APIRouter()

user_service = UserService()

@router.post("/login", response_model=StandardResponse)
async def login_user(user_data: UserLogin):
    """Login user with email from request body."""
    try:
        # Use email from request body
        logger.info(f"Login attempt for email: {user_data.email}")
        result = user_service.get_user_by_email(user_data.email)
        
        # Add debug logging to see what result contains
        logger.info(f"Login result: {result}")
        
        if result.get("success"):
            return StandardResponse(
                success=True,
                message=result.get("message", "User logged in successfully"),
                data={"user": result.get("user")}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result.get("message", "User not found")
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in login endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/register", response_model=StandardResponse)
async def register_user(
    user_data: UserRegister
):
    """Register a new user account."""
    try:
        # Using Pydantic model automatically validates required fields
        username = user_data.username
        email = user_data.email
        
        user_dict = {
            "username": username,
            "email": str(email)  # Convert EmailStr to string for serialization
        }
        result = user_service.create_user(user_dict) #this is from user service
        #call function from db facade
        logger.info(f"Registration result: {result}")
        
        if result["success"]:
            return StandardResponse(
                success=True,
                message=result["message"],
                data={"user": result.get("user")}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["message"]
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in register endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )