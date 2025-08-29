from fastapi import APIRouter, HTTPException, status, Depends
from app.api.schemas.schema import StandardResponse
from app.api.helpers.clerk_auth import get_current_user_email
from utils.logging_info import get_logger
from typing import Dict, Any
from app.api.services.user_services import UserService

logger = get_logger()
router = APIRouter()

user_service = UserService()

@router.post("/login", response_model=StandardResponse)
async def login_user(user_email: str = Depends(get_current_user_email)):
    """Login user with JWT verification."""
    try:
        # User email is already verified from JWT token
        result = user_service.get_user_by_email(user_email)
        
        if result["success"]:
            return StandardResponse(
                success=True,
                message=result["message"],
                data={"user": result["user"]}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result["message"]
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
    request: Dict[str, Any], 
    user_email: str = Depends(get_current_user_email)
):
    """Register a new user account."""
    try:
        username = request.get("username")
        # Use verified email from JWT instead of request body
        email = user_email
        
        if not username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username is required"
            )
        
        result = user_service.create_user(username, email) #this is from user service
        #call function from db facade
        print(f"result = {result}")
        
        if result["success"]:
            return StandardResponse(
                success=True,
                message=result["message"],
                data={"user": result["user"]}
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