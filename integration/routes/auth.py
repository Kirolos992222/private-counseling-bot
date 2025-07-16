from fastapi import APIRouter, HTTPException, status
from memory.database.manager import DatabaseManager, ChatbotAPI
from integration.schems.schema import (
    UserRegister,
    UserLogin,
    StandardResponse,
    UserResponse,
)

router = APIRouter()

# Initialize database
db = DatabaseManager()
api = ChatbotAPI(db)

@router.post("/register", response_model=StandardResponse)
async def register(user_data: UserRegister):
    """Register a new user"""
    try:
        user_id = db.create_user(user_data.username, user_data.email)
        if user_id:
            return StandardResponse(
                success=True,
                message="User created successfully",
                data={"user_id": user_id},
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already exists or error occurred",
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post("/login", response_model=StandardResponse)
async def login(user_data: UserLogin):
    """Login a user"""
    try:
        result = api.login_user(user_data.email)
        if result["success"]:
            return StandardResponse(
                success=True,
                message="Login successful",
                data={"user": result["user"]},
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )