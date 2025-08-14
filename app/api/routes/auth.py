from fastapi import APIRouter, HTTPException, status
from app.api.services import UserService
from app.api.schems.schema import (
    UserRegister,
    UserLogin,
    StandardResponse,
)

router = APIRouter()
# Use service layer instead of direct database access
user_service = UserService()

@router.post("/register", response_model=StandardResponse)
async def register(user_data: UserRegister):
    """Register a new user"""
    try:
        result = user_service.create_user(user_data.username, user_data.email)
        
        if result["success"]:
            return StandardResponse(
                success=True,
                message=result["message"],
                data={"user": result["user"]},
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["message"],
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post("/login", response_model=StandardResponse)
async def login(user_data: UserLogin):
    """Login a user"""
    try:
        result = user_service.login_user(user_data.email)
        
        if result["success"]:
            return StandardResponse(
                success=True,
                message=result["message"],
                data={"user": result["user"]},
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                detail=result["message"]
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )