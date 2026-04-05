import logging
import re

from fastapi import APIRouter
from pydantic import BaseModel

from app.services.endpoint_schema_service import EndpointSchemaService
from app.services.rag_service import get_rag_answer

router = APIRouter()
schema_service = EndpointSchemaService()
SESSION_CONTEXTS = {}
logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    provider: str | None = "sticky"


def get_small_talk_reply(message: str):
    text = message.strip().lower()

    if re.fullmatch(r"(hi|hello|hey|hii|helo)[!. ]*", text):
        return (
            "Hello! I can help with Sticky.io API endpoints, request fields, "
            "and code examples in PHP, Node.js, or Python."
        )

    if re.fullmatch(r"(how are you|how are you doing)[?.! ]*", text):
        return (
            "I'm doing well. Ask me about any Sticky.io API endpoint, payload, "
            "or code example."
        )

    if re.fullmatch(r"(thanks|thank you|thx)[!. ]*", text):
        return "You're welcome."

    return None


def get_session_context(session_id: str | None):
    if not session_id:
        return {}
    return SESSION_CONTEXTS.get(session_id, {})


def save_session_context(session_id: str | None, context: dict):
    if not session_id:
        return
    SESSION_CONTEXTS[session_id] = context


def is_followup_query(message: str):
    text = message.strip().lower()
    return any(
        token in text
        for token in [
            "same",
            "later",
            "that",
            "this",
            "for php",
            "for python",
            "for node",
            "in php",
            "in python",
            "in node",
        ]
    )


def build_contextual_query(message: str, context: dict):
    provider = context.get("provider", "sticky")
    endpoint = schema_service.extract_endpoint_from_query(message, provider)
    if endpoint:
        return message

    last_endpoint = context.get("last_endpoint")
    if not last_endpoint:
        return message

    if is_followup_query(message):
        last_request_type = context.get("last_request_type")
        last_language = context.get("last_language", "php")

        if last_request_type == "code" or schema_service.is_code_request(message):
            language = schema_service.detect_code_language(message)
            if not language:
                language = last_language
            return f"Please show {language} code example for {last_endpoint}"

        if last_request_type == "schema" or schema_service.is_schema_request(message):
            return f"Please show request fields for {last_endpoint}"

    if schema_service.is_code_request(message):
        language = schema_service.detect_code_language(message)
        return f"Please show {language} code example for {last_endpoint}"

    if schema_service.is_schema_request(message):
        return f"Please show request fields for {last_endpoint}"

    return message


def update_session_from_query(session_id: str | None, query: str):
    if not session_id:
        return

    context = get_session_context(session_id).copy()
    provider = context.get("provider", "sticky")
    endpoint = schema_service.extract_endpoint_from_query(query, provider)
    if endpoint:
        context["last_endpoint"] = endpoint

    if schema_service.is_code_request(query):
        context["last_request_type"] = "code"
        context["last_language"] = schema_service.detect_code_language(query)
    elif schema_service.is_schema_request(query):
        context["last_request_type"] = "schema"

    save_session_context(session_id, context)


@router.post("/chat")
async def chat(req: ChatRequest):
    logger.info("Chat request received")
    provider = (req.provider or "sticky").strip().lower()

    if provider not in {"sticky", "konnective"}:
        return {
            "answer": f"{provider.title()} integration is not configured yet.",
            "content": f"{provider.title()} integration is not configured yet.",
            "type": "text",
        }

    small_talk_reply = get_small_talk_reply(req.message)
    if small_talk_reply:
        return {
            "answer": small_talk_reply,
            "content": small_talk_reply,
            "type": "text",
        }

    session_context = get_session_context(req.session_id).copy()
    session_context["provider"] = provider
    save_session_context(req.session_id, session_context)

    resolved_query = build_contextual_query(req.message, session_context)

    structured_payload = schema_service.get_structured_query_payload(resolved_query, provider)
    if structured_payload:
        logger.info("Structured response returned")
        update_session_from_query(req.session_id, resolved_query)
        return structured_payload

    logger.info("Falling back to RAG response")
    reply = get_rag_answer(resolved_query)
    update_session_from_query(req.session_id, resolved_query)
    return {
        "answer": reply,
        "content": reply,
        "type": "rag",
    }


@router.get("/endpoints")
async def endpoints(provider: str = "sticky"):
    return {
        "endpoints": schema_service.get_all_endpoints_by_provider(provider),
        "catalog": schema_service.get_endpoint_catalog_by_provider(provider),
    }
