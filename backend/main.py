from fastapi import FastAPI
from backend.api.chat import router as chat_router
from backend.api.analytics import router as analytics_router
from backend.api.upload import router as upload_router

app = FastAPI(
    title="AI-Business-Analytics",
    description="AI-powered Business Analytics and Decision Support Platform",
    version="1.0.0"
)

app.include_router(chat_router)
app.include_router(analytics_router)
app.include_router(upload_router)


@app.get("/")
def home():
    return {
        "message": "AI-Business-Analytics API is running",
        "status": "success"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}