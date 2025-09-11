from fastapi import APIRouter, HTTPException, Query, status
from app.api.schemas.schema import StandardResponse, UserLogin, UserRegister
from utils.logging_info import get_logger
from app.api.services.user_services import UserService

logger = get_logger()
router = APIRouter()

user_service = UserService()


@router.post("/login", response_model=StandardResponse)
async def login_user(
    username: str = Query(..., description="Your username"),
    email: str = Query(..., description="Your email")
):
    try:
        # Use email from request body
        logger.info(f"Login attempt for email: {email}")
        result = user_service.get_user_by_email(str(email))

        if result["success"]:
            return StandardResponse(
                success=True,
                message=result.get("message", "User logged in successfully"),
                data={"user": result["user"]},
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result.get("message", "User not found"),
            )

    except Exception as e:
        logger.error("Error in login endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.post("/register", response_model=StandardResponse)
async def register_user(
    username: str = Query(..., description="Your username"),
    email: str = Query(..., description="Your email")
):
    """Register a new user account."""
    try:
        # Using Pydantic model automatically validates required fields
        username = username
        email = email

        user_dict = {
            "username": str(username),
            "email": str(email),  # Convert EmailStr to string for serialization
        }
        result = user_service.create_user(user_dict)  # this is from user service
        # call function from db facade
        logger.info(f"Registration result: {result}")

        if result["success"]:
            return StandardResponse(
                success=True,
                message=result["message"],
                data={"user": result["user"]},
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=result["message"]
            )
    except Exception as e:
        logger.error("Error in register endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )
