from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


from integration.routes import auth, users, conversation, messages, health

app = FastAPI(
    title="Chatbot API",
    description="API for managing chatbots and conversations",
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api", tags=["Authentication"])
app.include_router(users.router, prefix="/api", tags=["Users"])
app.include_router(conversation.router, prefix="/api", tags=["Conversations"])
app.include_router(messages.router, prefix="/api", tags=["Messages"])
app.include_router(health.router, prefix="/api", tags=["Health"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
