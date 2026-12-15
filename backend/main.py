
from fastapi import FastAPI

app = FastAPI(
    title="AI-Business-Analytics",
    description="AI-powered Business Analytics and Decision Support Platform",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "AI-Business-Analytics API is running",
        "status": "success"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
