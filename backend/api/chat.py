
import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.agents.graph import business_graph

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Chat"])


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@router.post("/chat")
def chat(request: ChatRequest):
    try:
        initial_state = {
            "question": request.question,
            "route": None,
            "answer": None,
            "sources": [],
            "analytics_data": None
        }

        result = business_graph.invoke(initial_state)

        return {
            "question": request.question,
            "route": result["route"],
            "answer": result["answer"],
            "sources": result.get("sources", []),
            "analytics_data": result.get("analytics_data")
        }

    except Exception:
        logger.exception("Failed to process chat request")
        raise HTTPException(
            status_code=500,
            detail="Failed to process the question."
        )
