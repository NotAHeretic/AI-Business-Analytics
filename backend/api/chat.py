from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.rag.answer_generator import answer_question

router = APIRouter(prefix="/api", tags=["Chat"])


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@router.post("/chat")
def chat(request: ChatRequest):
    try:
        result = answer_question(request.question)

        return {
            "question": request.question,
            "answer": result["answer"],
            "sources": result["sources"]
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Failed to process the question."
        ) from error