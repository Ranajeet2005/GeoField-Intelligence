from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import get_current_user
from app.core.config import settings

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


class AIQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=4000)


@router.post("/ask")
def ask_ai(
    payload: AIQuestion,
    current_user=Depends(get_current_user)
):
    api_key = getattr(settings, "groq_api_key", None)

    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="AI assistant is not configured. Add GROQ_API_KEY to your environment."
        )

    try:
        from groq import Groq

        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are GeoField Intelligence's GIS and field "
                        "operations assistant. Give clear, practical "
                        "answers about surveying, GIS, GPS data quality, "
                        "mapping, and field operations. Do not claim to "
                        "have accessed project records or live GPS data."
                    )
                },
                {
                    "role": "user",
                    "content": payload.question
                }
            ],
            temperature=0.3,
            max_tokens=800
        )

        answer = response.choices[0].message.content

        return {
            "question": payload.question,
            "answer": answer,
            "provider": "Groq"
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="The AI provider could not complete the request."
        )