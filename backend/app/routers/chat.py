"""Cited conversational RAG endpoints."""

from fastapi import APIRouter, Depends

from app.dependencies import get_rag_chat_service
from app.schemas import (
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
    ClearChatHistoryResponse,
)
from app.services.rag_chat import RagChatService

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def post_chat(
    payload: ChatRequest,
    rag_chat: RagChatService = Depends(get_rag_chat_service),
) -> ChatResponse:
    """Answer a career intelligence query with citations and retrieval telemetry."""
    return rag_chat.answer_question(payload)


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
def get_chat_history(
    session_id: str,
    rag_chat: RagChatService = Depends(get_rag_chat_service),
) -> ChatHistoryResponse:
    """Retrieve persisted chat turns for a session."""
    return rag_chat.get_history(session_id)


@router.delete("/history/{session_id}", response_model=ClearChatHistoryResponse)
def clear_chat_history(
    session_id: str,
    rag_chat: RagChatService = Depends(get_rag_chat_service),
) -> ClearChatHistoryResponse:
    """Clear persisted chat turns for a session."""
    return rag_chat.clear_history(session_id)

