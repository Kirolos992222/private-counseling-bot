from fastapi import APIRouter, HTTPException, status, Depends
from memory.database.manager import DatabaseManager, ChatbotAPI
from ..helpers.auth_helpers import get_current_user
from integration.schems.schema import StandardResponse

router = APIRouter()

# Initialize database
db = DatabaseManager()
api = ChatbotAPI(db)

@router.get("/user/profile", response_model=StandardResponse)
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get user profile and dashboard"""
    try:
        dashboard = api.get_user_dashboard(current_user["email"])
        return StandardResponse(
            success=True,
            message="Profile retrieved successfully",
            data=dashboard,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )