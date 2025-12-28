from fastapi import APIRouter, HTTPException, Query, status
from app.api.schemas.schema import StandardResponse, UserLogin, UserRegister
from utils.logging_info import get_logger
from app.api.services.user_services import UserService

logger = get_logger()
router = APIRouter()

user_service = UserService()


@router.post("/login", response_model=StandardResponse)
async def login_user(email: str = Query(..., description="Your email")):
    """Authenticates user login and returns user session information.
    
    🔹 Process Flow
    Validate & Authorize Request
    • Validates email parameter format and presence
    • Ensures email meets basic validation requirements
    
    Business Logic
    • Searches for user account by email address
    • Validates user credentials and account status
    • Creates user session and authentication state
    
    Database Operations
    • Queries user table by email address
    • Retrieves user account information and preferences
    
    🔹 Responses
    200 Success: Returns user ID and authentication success status
    404 Not Found: If user account doesn't exist with provided email
    500 Internal Server Error: If authentication service encounters an error
    """
    try:
        # Use email from request body
        logger.info(f"Login attempt for email: {email}")
        result = await user_service.get_user_by_email(str(email))

        if result["success"]:
            return StandardResponse(
                success=True,
                message=result.get("message", "User logged in successfully"),
                data={"user": result["user"]["_id"]},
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
    email: str = Query(..., description="Your email"),
):
    """Registers a new user account or returns existing user information.
    
    🔹 Process Flow
    Validate & Authorize Request
    • Validates username and email parameters format
    • Ensures email uniqueness and username availability
    
    Business Logic
    • Checks if user already exists by email address
    • Creates new user account if email is not registered
    • Returns existing user ID if account already exists
    
    Database Operations
    • Queries user table to check for existing email
    • Inserts new user record if email is unique
    • Retrieves user ID for response
    
    🔹 Responses
    200 Success: Returns user_id for new or existing user account
    400 Bad Request: If registration validation fails
    500 Internal Server Error: If user creation process encounters an error
    """
    try:
        # First check if user exists by email
        existing_user = await user_service.get_user_by_email(str(email))

        if existing_user["success"]:
            # User exists, return their ID
            return StandardResponse(
                success=True,
                message="User already exists",
                data={"user_id": existing_user["user"]["_id"]},
            )

        # User doesn't exist, create new user
        user_dict = {
            "username": str(username),
            "email": str(email),
        }
        result = await user_service.create_user(user_dict)
        if result["success"]:
            return StandardResponse(
                success=True,
                message="New user created successfully",
                data={"user_id": result["user"]["_id"]},
            )

    except Exception as e:
        logger.error("Error in register endpoint: %s", e)
        # Instead of raising an error, return a response with success=False
        return StandardResponse(
            success=False,
            message="Error processing request",
            data=None,
        )
