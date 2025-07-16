from fastapi import APIRouter
from datetime import datetime
from integration.schems.schema import StandardResponse

router = APIRouter()

@router.get("/health", response_model=StandardResponse)
async def health_check():
    """Health check endpoint"""
    return StandardResponse(
        success=True,
        message="Service is healthy",
        data={"status": "healthy", "timestamp": datetime.now()},
    )


@router.get("/", response_model=StandardResponse)
async def root():
    """Root endpoint"""
    return StandardResponse(
        success=True,
        message="Chatbot API is running",
        data={"version": "1.0.0"},
    )