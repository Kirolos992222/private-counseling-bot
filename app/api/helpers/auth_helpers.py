from fastapi import HTTPException, status, Query
from pydantic import EmailStr
from typing import Optional
# from app.db.database.manager import db
from app.db.database.database_facade import DatabaseFacade


async def get_current_user(email: Optional[EmailStr] = Query(None)):
    """Get current user from email parameter"""
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email parameter required for authentication",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # user = db.get_user_by_email(email)
    db_facade = DatabaseFacade()
    user = db_facade.get_user_by_email(email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


