from fastapi import APIRouter, HTTPException, status, Depends
# from app.db.database.manager import api
from app.db.database.database_facade import DatabaseFacade
from ..helpers.auth_helpers import get_current_user
from app.api.schems.schema import StandardResponse

router = APIRouter()
db = DatabaseFacade()


@router.get("/user/profile", response_model=StandardResponse)
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get user profile and dashboard"""
    try:
        dashboard = db.get_user_dashboard(current_user["email"])
        return StandardResponse(
            success=True,
            message="Profile retrieved successfully",
            data=dashboard,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )