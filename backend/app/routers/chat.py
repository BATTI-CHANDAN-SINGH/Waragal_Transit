from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.nlp_assistant import NLPAssistant
from backend.app.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api", tags=["NLP Assistant & RAG"])

@router.post("/chat", response_model=ChatResponse)
def handle_chat_query(request: ChatRequest, db: Session = Depends(get_db)):
    """
    Intelligent public transit assistant.
    Executes NLP pipeline:
    Query -> Intent Detection -> Entity Extraction -> RAG Database Retrieval -> Grounded Synthesizer.
    """
    assistant = NLPAssistant(db)
    result = assistant.answer_query(query=request.message)
    return ChatResponse(**result)
