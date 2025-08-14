from fastapi import APIRouter, HTTPException, status
from app.api.services import UserService
from app.api.schems.schema import StandardResponse
from utils.logging_info import get_logger
from typing import Dict, Any

logger = get_logger()
router = APIRouter()

# Initialize service
user_service = UserService()


# @router.post("/signup", response_model=StandardResponse)
# async def signup_user(request: Dict[str, Any]):
#     """Create a new user account."""
#     try:
#         username = request.get("username")
#         email = request.get("email")
        
#         if not username or not email:
#             raise HTTPException(
#                 status_code=status.HTTP_400_BAD_REQUEST,
#                 detail="Username and email are required"
#             )
        
#         result = user_service.create_user(username, email)
        
#         if result["success"]:
#             return StandardResponse(
#                 success=True,
#                 message=result["message"],
#                 data={"user": result["user"]}
#             )
#         else:
#             raise HTTPException(
#                 status_code=status.HTTP_400_BAD_REQUEST,
#                 detail=result["message"]
#             )
    
#     except HTTPException:
#         raise
#     except Exception as e:
#         logger.error("Error in signup endpoint: %s", e)
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="Internal server error"
#         )


@router.post("/login", response_model=StandardResponse)
async def login_user(request: Dict[str, Any]):
    """Login user with email."""
    try:
        email = request.get("email")
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is required"
            )
        
        result = user_service.login_user(email)
        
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


@router.get("/users", response_model=StandardResponse)
async def get_all_users():
    """Get all users (admin endpoint)."""
    try:
        users = user_service.get_all_users()
        
        return StandardResponse(
            success=True,
            message="Users retrieved successfully",
            data={"users": users}
        )
    
    except Exception as e:
        logger.error("Error in get_all_users endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/register", response_model=StandardResponse)
async def register_user(request: Dict[str, Any]):
    """Register a new user account."""
    try:
        username = request.get("username")
        email = request.get("email")
        
        if not username or not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username and email are required"
            )
        
        result = user_service.create_user(username, email)
        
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
