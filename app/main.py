from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

# from dotenv import load_dotenv

# # Load environment variables from .env file
# load_dotenv()

from app.api.controllers import (
    user_router,
    conversation_router,
    message_router,
    health_router,
)
from app.db.database.connection import db_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown."""
    # Startup: Connect to database
    await db_manager.connect()
    yield
    # Shutdown: Disconnect from database
    await db_manager.disconnect()


app = FastAPI(
    title="Chatbot API",
    description="API for managing chatbots and conversations with LangSmith feedback system",
    version="1.0.0",
    lifespan=lifespan,
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


# Serve the main application
@app.get("/")
async def serve_app():
    return FileResponse("app/index.html")


# Add a simple API health check
@app.get("/api")
async def api_health():
    return {"status": "API is running", "message": "Counselling Bot API"}


# Serve the feedback demo HTML
@app.get("/feedback-demo")
async def feedback_demo():
    return FileResponse("app/feedback_demo.html")


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
        "*",  # Allow all origins for debugging
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(user_router, prefix="/api", tags=["Authentication", "Users"])
app.include_router(conversation_router, prefix="/api", tags=["Conversations"])
app.include_router(message_router, prefix="/api", tags=["Messages"])
app.include_router(health_router, prefix="/api", tags=["Health"])
