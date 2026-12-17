"""
Ultron REST API Router
Bridges user communication requests, message history lists, and session builders.
Supports structured AI action metadata payloads and explicit backend tool execution endpoints.
"""

import asyncio
import json
import re
from typing import List, Optional, Dict, Any, Literal
from fastapi import APIRouter, HTTPException, Query, status, UploadFile, File, Form, Request
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel, Field, StrictBool

from backend.app.database.db import DatabaseMaintenanceError, get_db_connection
from backend.app.database.models import get_conversation_history
from backend.app.memory.session_summary import (
    get_last_session_summary,
    load_session_summary,
    refresh_session_summary,
)
from backend.app.core.orchestrator import CognitiveOrchestrator
from backend.app.tools.tool_registry import ToolRegistry

# Create regional router registry
api_router = APIRouter(prefix="/api")

# Fix #8: shared orchestrator singleton so short-term memory persists across
# requests within the same process (instead of resetting every message).
_shared_orchestrator = None
def get_orchestrator() -> CognitiveOrchestrator:
    global _shared_orchestrator
    if _shared_orchestrator is None:
        _shared_orchestrator = CognitiveOrchestrator()
    return _shared_orchestrator

# --- Pydantic Models for Input Validation and Type Safety ---

class ChatRequest(BaseModel):
    session_id: Optional[str] = Field(None, max_length=128, description="Active unique conversation UUID.")
    project_id: Optional[str] = Field(None, max_length=128, description="Active project used to scope long-term memory.")
    content: str = Field(
        ...,
        min_length=1,
        max_length=12000,
        description="Bounded raw owner prompt content.",
    )
    has_confirmed: bool = Field(False, description="User confirmation for a pending dangerous tool (delete/terminal).")
    confirmation_token: Optional[str] = Field(None, description="One-time token binding a confirmation to the exact file+content proposed.")
    # Provenance only: no raw microphone audio is accepted or persisted.
    input_source: Literal["text", "voice"] = Field(
        "text",
        description="Whether this bounded text arrived from typed input or browser STT.",
    )

class ChatResponse(BaseModel):
    id: str = Field(..., description="Unique generated message ID.")
    session_id: str = Field(..., description="Active resolved session UUID.")
    project_id: str = Field(..., description="Project scope used for this response and memory.")
    content: str = Field(..., description="Processed response content.")
    personality: str = Field(..., description="Active answering persona profile.")
    response_ms: int = Field(..., description="Calculated processing duration.")
    structured_action: Dict[str, Any] = Field(default_factory=dict, description="Structured AI Action metadata payload.")
    coding: bool = Field(False, description="True if this turn was a coding turn (so UI can auto-show the coding panel).")
    events: List[dict] = Field(default_factory=list, description="Operational log/event stream for the Log tab.")
    intent: str = Field("", description="Detected intent for the turn.")
    pending_confirmation: Optional[Dict[str, Any]] = Field(None, description="One-time pending-action token awaiting user confirmation (bound to file+content).")
    provider_route: Dict[str, Any] = Field(default_factory=dict, description="Actual provider/model route used for this response.")
    input_source: Literal["text", "voice"] = Field(
        "text",
        description="Echoes the non-sensitive request provenance used for this turn.",
    )
    voice_alias_suggestions: List[Dict[str, str]] = Field(
        default_factory=list,
        description="Non-executing safe known-word voice hints; raw text remains unchanged.",
    )
    voice_clarification: Optional[Dict[str, Any]] = Field(
        None,
        description="Short voice-only clarification returned before agent/tool planning.",
    )
    memory_provenance: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Content-free provenance for saved memory sources injected into this turn.",
    )
    arrival: Optional[Dict[str, Any]] = Field(
        None, description="Welcome-back briefing when the owner returns after 2+ hours (V2 Step 8).",
    )

class FlowchartRequest(BaseModel):
    description: str = Field(..., min_length=1, max_length=1000)


class VoiceLanguageRequest(BaseModel):
    language: str


class ReplyLanguageRequest(BaseModel):
    language: Literal["auto", "english", "hindi", "hinglish"]


class ReplyStyleRequest(BaseModel):
    style: Literal["natural", "concise", "detailed"]


class VoicePreferenceRequest(BaseModel):
    alias: str = Field(..., min_length=1, max_length=48)
    canonical: str = Field(..., min_length=1, max_length=48)


class ToolExecuteRequest(BaseModel):
    tool_id: str = Field(..., description="ID of the target registered tool.")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Input arguments to validate and feed to tool execution.")
    has_confirmed: bool = Field(False, description="True only when returning an exact confirmation token.")
    confirmation_token: Optional[str] = Field(None, description="One-time token bound to this exact tool call.")
    session_id: Optional[str] = Field(None, description="Session that owns the pending action.")


class ActionHistoryRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


class ConfirmActionRequest(BaseModel):
    confirmation_token: str = Field(..., min_length=16)
    session_id: Optional[str] = None

class CodingModeRequest(BaseModel):
    enabled: bool = Field(..., description="True to force NVIDIA coding mode ON, False to revert to auto-detect.")


class PersonalityRequest(BaseModel):
    session_id: Optional[str] = None
    # Built-in Ultron/Zora plus any owner-created persona id (validated below).
    personality: str = Field(..., min_length=1, max_length=64)


class MemorySettingsRequest(BaseModel):
    paused: Optional[StrictBool] = Field(None, description="Pause automatic memory learning.")
    auto_learn: Optional[StrictBool] = Field(None, description="Learn automatically from meaningful turns.")
    retention_days: Optional[int] = Field(None, ge=0, le=3650, description="Delete automatic memories older than this many days (0 = keep).")


class PersonaRequest(BaseModel):
    name: Optional[str] = Field(None, max_length=60)
    voice: Optional[str] = Field(None, max_length=80)
    personality_prompt: Optional[str] = Field(None, max_length=1200)
    theme: Optional[str] = Field(None, max_length=40)


class PairRequest(BaseModel):
    token: str = Field(..., min_length=8, max_length=200)


class ProviderKeyRequest(BaseModel):
    provider: str = Field(..., min_length=1, max_length=20)
    key: Optional[str] = Field(None, max_length=400)
    slot: int = Field(1, ge=1, le=4)


class BackupRequest(BaseModel):
    backup_path: Optional[str] = Field(None, description="Approved backup file to restore from.")
    session_id: Optional[str] = Field(None, description="Session that owns the exact confirmation.")
    has_confirmed: bool = Field(False, description="True only with an exact one-time token.")
    confirmation_token: Optional[str] = Field(None, description="Token bound to this exact backup path.")

class ConversationHistoryItem(BaseModel):
    id: str
    session_id: str
    timestamp: str
    user_message: str
    ai_response: str
    personality: str
    tools_used: List[str]
    widget_shown: Optional[str]
    intent: str
    mode: str
    path_used: str
    response_ms: int

# --- Endpoint Handlers ---

@api_router.get("/projects", status_code=status.HTTP_200_OK)
async def available_projects() -> dict:
    """Configured roots validated by the existing path guard; not authentication."""
    from backend.app.security.path_guard import available_project_roots
    return {"projects": await asyncio.to_thread(available_project_roots)}


@api_router.post("/visual/flowchart")
async def generate_flowchart_steps(request: FlowchartRequest) -> Dict[str, Any]:
    """Propose bounded text steps only; never access project files or run tools.

    The user-supplied description is sent to the configured LLM provider. This
    existing HTTP API remains unauthenticated; the UI asks explicitly before a
    request, but the endpoint itself cannot authenticate or enforce UI consent.
    """
    description = request.description.strip()
    if not description:
        raise HTTPException(status_code=422, detail="Describe the flowchart first.")
    system = (
        "Convert the user's description into a simple sequential flowchart. "
        "Return only a JSON object with a steps array of 2 to 12 short strings, "
        "each no more than 80 characters. This is a proposed diagram, not an "
        "instruction to act. Do not claim to have inspected files or run commands."
    )
    try:
        response = await asyncio.wait_for(
            get_orchestrator().router.get_completions(system, description, temperature=0.2),
            timeout=45,
        )
    except Exception:
        raise HTTPException(status_code=503, detail="AI provider unavailable; your existing draft was not changed.") from None
    if not isinstance(response, str) or response.startswith("[Offline]"):
        raise HTTPException(status_code=503, detail="No AI provider available; your existing draft was not changed.")
    raw = response.strip()
    if len(raw) > 12000:
        raise HTTPException(status_code=502, detail="AI returned an invalid diagram; your existing draft was not changed.")
    # Accept a single JSON code fence but never execute code or interpret SVG.
    fenced = re.fullmatch(r"```(?:json)?\s*([\s\S]*?)\s*```", raw, flags=re.IGNORECASE)
    if fenced:
        raw = fenced.group(1)
    try:
        result = json.loads(raw)
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="AI returned an invalid diagram; your existing draft was not changed.") from None
    steps = result.get("steps") if isinstance(result, dict) else None
    if not isinstance(steps, list) or not 2 <= len(steps) <= 12:
        raise HTTPException(status_code=502, detail="AI returned an invalid diagram; your existing draft was not changed.")
    if any(not isinstance(step, str) or not step.strip() or len(step.strip()) > 80 or "\n" in step or "\r" in step for step in steps):
        raise HTTPException(status_code=502, detail="AI returned invalid steps; your existing draft was not changed.")
    return {"success": True, "steps": [step.strip() for step in steps]}


@api_router.post("/chat", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def post_chat_message(request: ChatRequest) -> ChatResponse:
    """
    Processes user text prompts through the canonical chat-processing service
    (shared with /ws/chat): resolves the session, restores personality, runs the
    orchestrator, and persists the turn to SQLite.
    """
    from backend.app.services.chat_service import process_chat_message

    orchestrator = get_orchestrator()  # shared — memory persists across messages

    try:
        result = await process_chat_message(
            orchestrator=orchestrator,
            content=request.content,
            session_id=request.session_id,
            project_id=request.project_id,
            has_confirmed=request.has_confirmed,
            confirmation_token=request.confirmation_token,
            input_source=request.input_source,
        )
        return ChatResponse(
            id=result["id"],
            session_id=result["session_id"],
            project_id=result["project_id"],
            content=result["content"],
            personality=result["personality"],
            response_ms=result["response_ms"],
            structured_action=result["structured_action"],
            coding=result["coding"],
            intent=result["intent"],
            events=result["events"],
            pending_confirmation=result.get("pending_confirmation"),
            provider_route=result.get("provider_route") or {},
            input_source=result.get("input_source", request.input_source),
            voice_alias_suggestions=result.get("voice_alias_suggestions") or [],
            voice_clarification=result.get("voice_clarification"),
            memory_provenance=result.get("memory_provenance") or [],
        )
    except DatabaseMaintenanceError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process chat message cleanly: {str(e)}"
        ) from e
    # Shared orchestrator is intentionally NOT closed here — it persists across
    # messages for memory. (Its persistent httpx client lives for the process.)


@api_router.get("/voice/preferences", status_code=status.HTTP_200_OK)
async def get_voice_preferences() -> dict:
    """Return only explicitly owner-approved voice aliases."""
    from backend.app.core.voice_preferences import get_approved_voice_aliases

    return {"aliases": get_approved_voice_aliases()}


@api_router.post("/voice/preferences", status_code=status.HTTP_200_OK)
async def save_voice_preference(request: VoicePreferenceRequest) -> dict:
    """Persist one exact alias chosen through the clarification UI."""
    from backend.app.core.voice_preferences import remember_voice_alias

    try:
        aliases = remember_voice_alias(request.alias, request.canonical)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "success": True,
        "alias": request.alias.strip().lower(),
        "canonical": request.canonical,
        "aliases": aliases,
    }


@api_router.get("/settings/ultron-language", status_code=status.HTTP_200_OK)
async def read_ultron_reply_language() -> dict:
    from backend.app.core.conversation_preferences import CHOICES, get_reply_language
    return {"language": get_reply_language(), "choices": list(CHOICES)}


@api_router.post("/settings/ultron-language", status_code=status.HTTP_200_OK)
async def save_ultron_reply_language(request: ReplyLanguageRequest) -> dict:
    from backend.app.core.conversation_preferences import set_reply_language
    return {"success": True, "language": set_reply_language(request.language)}


@api_router.get("/settings/reply-style", status_code=status.HTTP_200_OK)
async def read_reply_style() -> dict:
    from backend.app.core.conversation_preferences import STYLE_CHOICES, get_reply_style
    return {"style": get_reply_style(), "choices": list(STYLE_CHOICES)}


@api_router.post("/settings/reply-style", status_code=status.HTTP_200_OK)
async def save_reply_style(request: ReplyStyleRequest) -> dict:
    from backend.app.core.conversation_preferences import set_reply_style
    return {"success": True, "style": set_reply_style(request.style)}


@api_router.get("/voice/language", status_code=status.HTTP_200_OK)
async def read_voice_language() -> dict:
    """Cycle 3 (PH 3.1): the saved listening language for the browser recognizer."""
    from backend.app.core.voice_preferences import get_recognition_language

    return {"language": get_recognition_language(),
            "choices": list(("en-IN", "en-GB", "en-US", "hi-IN"))}


@api_router.post("/voice/language", status_code=status.HTTP_200_OK)
async def save_voice_language(request: VoiceLanguageRequest) -> dict:
    """Persist the listening language the owner chose."""
    from backend.app.core.voice_preferences import (
        ALLOWED_RECOGNITION_LANGUAGES,
        set_recognition_language,
    )

    try:
        saved = set_recognition_language(request.language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "language": saved, "choices": list(ALLOWED_RECOGNITION_LANGUAGES)}


@api_router.get("/your_world", status_code=status.HTTP_200_OK)
async def your_world_picks() -> Dict[str, Any]:
    """Cycle 5 (PH 5.3): Zora's daily picks — real local data, honest empties."""
    from backend.app.core.your_world import build_picks

    try:
        picks = await asyncio.to_thread(build_picks)
        return {"success": True, "data": picks, "error": None}
    except Exception as exc:
        return {"success": False, "data": {"picks": [], "mode": "local", "generated_at": None,
                                           "note": "Your world is quiet right now."},
                "error": str(exc)[:200]}


@api_router.post("/tools/execute", status_code=status.HTTP_200_OK)
async def execute_backend_tool(request: ToolExecuteRequest) -> Dict[str, Any]:
    """
    CONSTITUTIONAL DESIGN:
    Exposes a clean REST API interface to directly execute and validate backend tools.
    Provides standard Pydantic schema validation and security level checks.
    """
    registry = ToolRegistry()
    try:
        result = await registry.execute_tool(
            tool_id=request.tool_id,
            args=request.arguments,
            has_confirmed=request.has_confirmed,
            confirmation_token=request.confirmation_token,
            session_id=request.session_id,
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tool execution encountered unexpected failure: {str(e)}"
        ) from e

def _with_offer(message: str, result: dict) -> str:
    """Chat history text: the reply plus any "Always allow ...?" question, so the brain sees it."""
    question = (result.get("trust_offer") or {}).get("question")
    return f"{message} {question}".strip() if question else message


@api_router.post("/actions/history", status_code=status.HTTP_200_OK)
async def read_action_history(request: ActionHistoryRequest) -> dict:
    """Last reported states for a session; this is not a complete audit trail."""
    import asyncio
    from backend.app.core.action_history import history

    items = await asyncio.to_thread(history, request.session_id)
    return {"success": True, "items": items, "retention_days": 7}


@api_router.post("/actions/confirm", status_code=status.HTTP_200_OK)
async def confirm_pending_action(request: ConfirmActionRequest) -> Dict[str, Any]:
    """Run the exact stored action (no LLM regeneration), then let Ultron finish the job.

    Success or failure, the outcome goes back to the brain for personal jobs (a
    failed step is retried another way once, then reported honestly) and is saved
    into chat memory so Ultron never asks again for something already done.
    """
    from backend.app.services.chat_service import record_followup

    registry = ToolRegistry()
    result = await registry.execute_pending_action(
        confirmation_token=request.confirmation_token,
        session_id=request.session_id,
        timeout=180.0,
        include_resume_context=True,
    )
    resume_context = result.pop("_resume_context", None)
    confirmed_action = result.pop("_confirmed_action", None)
    tool_id = (confirmed_action or {}).get("tool_id")
    if result.get("status") in {"ALREADY_DONE", "CONFIRMATION_REJECTED"}:
        return result
    # A timed-out/crashed tool might already have changed something. Do not
    # resume an agent that could try an alternative or repeat it automatically.
    error = str(result.get("error") or "")
    if error.startswith(("TimeoutError:", "ExecutionCrash:")):
        result["status"] = "UNKNOWN_OUTCOME"
        result["data"] = {"message": "The action outcome is unknown. Check the affected resource before retrying."}
        return result
    orchestrator = get_orchestrator()
    from backend.app.security.pending_actions import get_pending_action_registry

    if result.get("trust_offer") and request.session_id:
        # "Always allow?" - the owner may answer by voice next; the AI calls owner_reply(always).
        getattr(orchestrator, "_trust_offers", {})[request.session_id] = result["trust_offer"]
    if resume_context:
        resume_result = dict(result)
        resume_result["_confirmed_action"] = confirmed_action
        resumed = await orchestrator.resume_agent_after_confirmation(
            resume_context,
            resume_result,
        )
        get_pending_action_registry().set_awaiting(
            request.session_id, (resumed.get("pending_confirmation") or {}).get("confirmation_token"))
        ok = bool(resumed.get("success", result.get("success")))
        message = resumed.get("content") or ("Done, Sir." if ok else f"That did not work, Sir. {result.get('error') or ''}")
        original_data = result.get("data") or {}
        record_followup(request.session_id, "yes", _with_offer(message, result), tools_used=resumed.get("called_tool_ids") or [tool_id],
                        orchestrator=orchestrator)
        return {
            "success": ok,
            "data": {
                "message": message,
                "agent_resumed": True,
                "agent_resume_success": ok,
                "confirmed_tool": tool_id,
                "confirmation_result": {
                    key: value
                    for key, value in original_data.items()
                    if key != "content"
                },
                **{k: v for k, v in original_data.items() if k in {"stdout", "stderr", "exit_code"}},
            },
            "error": None if ok else (result.get("error") or "The job did not finish."),
            "status": "DONE" if ok else "FAILED",
            "metadata": result.get("metadata") or {},
            "pending_confirmation": resumed.get("pending_confirmation"),
            "tools_used": resumed.get("called_tool_ids") or [],
            **({"trust_offer": result["trust_offer"]} if result.get("trust_offer") else {}),
        }
    # No agent to resume (widget / direct tool): report the real result.
    if result.get("success"):
        message = (result.get("data") or {}).get("message") or "Done, Sir."
    else:
        message = f"That did not work, Sir. {result.get('error') or ''}".strip()
        result["status"] = "FAILED"
    record_followup(request.session_id, "yes", _with_offer(message, result), tools_used=[tool_id] if tool_id else [],
                    orchestrator=orchestrator)
    return result


@api_router.get("/arrival", status_code=status.HTTP_200_OK)
async def arrival_check(force: bool = False) -> Dict[str, Any]:
    """Frontend calls this when the owner shows up (app opened, activity after idle).
    Returns the welcome-back briefing if he was away 2+ hours; also marks him present."""
    from backend.app.core import arrival

    briefing = arrival.briefing(force=force)
    return {"success": True, "data": briefing or {"type": "none"}, "error": None}


class CancelActionRequest(BaseModel):
    confirmation_token: str
    session_id: Optional[str] = None


@api_router.post("/stop", status_code=status.HTTP_200_OK)
async def stop_current_job() -> Dict[str, Any]:
    """The owner said stop / ruko (voice or chat) while Ultron works: the running job
    ends at its next step and a command running in wait mode ends now."""
    from backend.app.core import stop_signal

    stop_signal.request()
    return {"success": True, "data": {"stopping": True}, "error": None}


@api_router.post("/actions/cancel", status_code=status.HTTP_200_OK)
async def cancel_pending_action(request: CancelActionRequest) -> Dict[str, Any]:
    """Owner said no (button or voice): the stored action is dropped for good."""
    from backend.app.services.chat_service import record_followup

    dropped = await ToolRegistry().discard_pending_action_with_event(request.confirmation_token, request.session_id)
    if dropped:
        record_followup(request.session_id, "no", "That pending action was cancelled before it started. Earlier steps may already have changed something.",
                        orchestrator=get_orchestrator())
    return {"success": True, "data": {"cancelled": dropped}, "error": None}


class TrustRuleRequest(BaseModel):
    tool_id: str
    kind: str
    value: str
    label: Optional[str] = None


@api_router.post("/trust", status_code=status.HTTP_200_OK)
async def accept_trust_rule(request: TrustRuleRequest) -> Dict[str, Any]:
    """Owner accepted "always allow?" - the ONLY way a trust rule is created."""
    from backend.app.core import trust_rules

    try:
        rule = trust_rules.allow(request.model_dump())
    except ValueError as exc:
        return {"success": False, "data": {}, "error": str(exc)}
    return {"success": True, "data": {"rule": rule}, "error": None}


@api_router.get("/trust", status_code=status.HTTP_200_OK)
async def list_trust_rules() -> Dict[str, Any]:
    from backend.app.core import trust_rules

    return {"success": True, "data": {"rules": trust_rules.rules()}, "error": None}


@api_router.delete("/trust/{rule_id}", status_code=status.HTTP_200_OK)
async def revoke_trust_rule(rule_id: str) -> Dict[str, Any]:
    from backend.app.core import trust_rules

    return {"success": True, "data": {"revoked": trust_rules.revoke(rule_id)}, "error": None}


@api_router.get("/history", response_model=List[ConversationHistoryItem], status_code=status.HTTP_200_OK)
async def get_session_history(session_id: str = Query(..., description="Target session UUID.")) -> List[dict]:
    """Retrieves full chronological dialogue history belonging to a specific session."""
    try:
        with get_db_connection() as conn:
            history = get_conversation_history(conn, session_id)
            return history
    except DatabaseMaintenanceError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve conversation logs: {str(e)}"
        ) from e


@api_router.get("/session-summary/last", status_code=status.HTTP_200_OK)
async def get_previous_session_summary(
    project_id: str = Query("personal", min_length=1),
    exclude_session_id: Optional[str] = Query(None),
) -> dict:
    """Return the latest stored deterministic summary in one project."""
    try:
        with get_db_connection() as conn:
            summary = get_last_session_summary(
                conn,
                project_id=project_id.strip(),
                exclude_session_id=exclude_session_id,
            )
        return {
            "available": summary is not None,
            "project_id": project_id.strip(),
            "summary": summary,
        }
    except DatabaseMaintenanceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@api_router.get("/session-summary/{session_id}", status_code=status.HTTP_200_OK)
async def get_saved_session_summary(session_id: str) -> dict:
    """Return one summary, rebuilding it from canonical history if necessary."""
    try:
        with get_db_connection() as conn:
            summary = load_session_summary(conn, session_id)
            if summary is None:
                summary = refresh_session_summary(conn, session_id)
        return {"available": summary is not None, "session_id": session_id, "summary": summary}
    except DatabaseMaintenanceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


class SpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000, description="Bounded text to speak.")
    personality: Literal["ultron", "zora"] = Field(
        "ultron",
        description="Personality voice: ultron or zora.",
    )

@api_router.post("/speak", status_code=status.HTTP_200_OK)
async def speak_text(request: SpeakRequest):
    """Start the provider before sending HTTP 200 so immediate failures return 503."""
    from backend.app.voice.voice_system import VoiceSystem

    voice = VoiceSystem()
    stream = voice.speak(request.text, personality=request.personality)
    try:
        first_chunk = await anext(stream)
    except StopAsyncIteration as exc:
        raise HTTPException(status_code=503, detail="TTS provider returned no audio.") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"TTS unavailable: {exc}") from exc

    async def audio_stream():
        try:
            yield first_chunk
            async for chunk in stream:
                yield chunk
        finally:
            # Browser Stop Voice aborts the fetch; close the active Edge generator
            # immediately instead of letting server synthesis continue unused.
            try:
                await stream.aclose()
            except RuntimeError:
                # Cancellation can finish the generator before this finally runs.
                pass

    return StreamingResponse(
        audio_stream(),
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-store"},
    )

@api_router.get("/memory/ui", status_code=status.HTTP_200_OK)
async def get_memory_ui(
    project_id: str = Query("personal", min_length=1, max_length=128),
    query: str = Query("", max_length=240),
    category: Optional[str] = Query(None),
    importance: Optional[str] = Query(None),
    limit: int = Query(30, ge=1, le=100),
):
    """Return the safe, bounded M4 memory dashboard read model."""
    from backend.app.memory.memory_ui import build_memory_ui_payload

    try:
        return build_memory_ui_payload(
            project_id=project_id,
            query=query,
            category=category,
            importance=importance,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except DatabaseMaintenanceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Memory UI query failed: {exc}") from exc


@api_router.get("/memory/recent", status_code=status.HTTP_200_OK)
async def get_recent_memories(
    limit: int = Query(5, ge=1, le=20),
    project_id: str = Query("personal", min_length=1),
):
    """Return only recent memories belonging to the requested project."""
    try:
        from backend.app.memory.vector_store import VectorStore
        rows = VectorStore().list_recent_memories(limit=limit, project_id=project_id)
        for row in rows:
            row["content"] = (row.get("content") or "")[:120]
        return {"total": len(rows), "project_id": project_id, "memories": rows}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Memory query failed: {e}") from e

@api_router.post("/db/backup", status_code=status.HTTP_200_OK)
async def create_db_backup():
    """Create a verified online backup without blocking the async event loop."""
    from backend.app.database.backup import backup_database
    from backend.app.database.durability import load_durability_settings

    settings = load_durability_settings()
    result = await asyncio.to_thread(
        backup_database,
        None,
        settings.backup_generations,
    )
    if not result["success"]:
        code = 503 if "maintenance" in (result.get("error") or "").lower() else 500
        raise HTTPException(status_code=code, detail=result["error"])
    return result


@api_router.get("/db/integrity", status_code=status.HTTP_200_OK)
async def db_integrity():
    """Report local database integrity and core table row counts."""
    from backend.app.database.backup import check_integrity

    result = await asyncio.to_thread(check_integrity)
    if not result["success"] and "maintenance" in (result.get("error") or "").lower():
        raise HTTPException(status_code=503, detail=result["error"])
    return result


@api_router.post("/db/restore", status_code=status.HTTP_200_OK)
async def restore_db(request: BackupRequest):
    """Create/validate exact confirmation before executing a locked restore."""
    if not request.backup_path:
        raise HTTPException(status_code=400, detail="backup_path is required.")
    registry = ToolRegistry()
    return await registry.execute_tool(
        tool_id="database_restore",
        args={"backup_path": request.backup_path},
        has_confirmed=request.has_confirmed,
        confirmation_token=request.confirmation_token,
        session_id=request.session_id,
        max_retries=0,
        timeout=180.0,
    )

@api_router.get("/browser/status", status_code=status.HTTP_200_OK)
async def browser_helper_status() -> Dict[str, Any]:
    """Is the Ultron Chrome extension connected (real tab control)?"""
    from backend.app.core import browser_bridge

    return {**browser_bridge.status(), "setup": None if browser_bridge.connected() else browser_bridge.setup_steps()}


@api_router.get("/providers/status", status_code=status.HTTP_200_OK)
async def provider_status(live: bool = Query(False, description="Make one tiny live request per configured provider.")):
    """Report effective models, redacted key state and optional live reachability."""
    from backend.app.brain.model_config import validate_model_config, get_model

    orchestrator = get_orchestrator()
    manager = orchestrator.router.key_manager
    report = {
        "configuration": validate_model_config(),
        "providers": {},
        "live_checked": bool(live),
    }
    for provider in ("groq", "gemini", "nvidia"):
        configured = manager.has_real_key(provider)
        item = {
            "configured": configured,
            "model": get_model(provider),
            "key_states": manager.runtime_status()[provider],
            "model_rests": orchestrator.router.model_rest_summary(provider),
            "reachable": None,
            "error": None,
        }
        if live and configured:
            try:
                response = await orchestrator.router._provider_executor(provider)(
                    "Provider health check. Reply exactly OK.",
                    "OK",
                    0.0,
                )
                item["reachable"] = bool(response and response.strip())
            except Exception as exc:
                item["reachable"] = False
                item["error"] = str(exc)[:240]
        report["providers"][provider] = item
    return report


@api_router.get("/models", status_code=status.HTTP_200_OK)
async def model_catalog() -> dict:
    """Every model Ultron can use: effective IDs, owner candidates, validation.

    Read-only on purpose: switching the active model is a config.yaml / env
    change plus a backend restart, so this page never pretends to hot-swap one.
    """
    from backend.app.brain.model_config import (
        get_ai_runtime_settings,
        get_all_models,
        get_embedding_dimensions,
        preferred_models,
        validate_model_config,
    )

    orchestrator = get_orchestrator()
    manager = orchestrator.router.key_manager
    models = get_all_models()
    validation = validate_model_config()
    runtime = get_ai_runtime_settings()

    providers = {}
    for provider in ("groq", "gemini", "nvidia", "embedding"):
        key_provider = "gemini" if provider == "embedding" else provider
        providers[provider] = {
            "model": models[provider],
            "candidates": list(dict.fromkeys(preferred_models(provider))),
            "configured": manager.has_real_key(key_provider),
            "embedding_dims": get_embedding_dimensions() if provider == "embedding" else None,
        }

    return {
        "models": models,
        "providers": providers,
        "primary_provider": runtime["primary_provider"],
        "secondary_provider": runtime["secondary_provider"],
        "valid": validation["valid"],
        "errors": validation["errors"],
    }


@api_router.post("/personality", status_code=status.HTTP_200_OK)
async def set_session_personality(request: PersonalityRequest) -> dict:
    """Persist an explicit UI personality selection for the resolved session."""
    from backend.app.database.models import update_session_personality
    from backend.app.session.session_manager import SessionManager
    from backend.app.personas.store import is_known_persona

    if not is_known_persona(request.personality):
        raise HTTPException(status_code=400, detail="Unknown persona.")
    try:
        session = SessionManager.get_or_create_session(request.session_id)
        with get_db_connection() as conn:
            update_session_personality(conn, session["id"], request.personality)
        return {
            "success": True,
            "session_id": session["id"],
            "personality": request.personality,
        }
    except DatabaseMaintenanceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@api_router.post("/coding-mode", status_code=status.HTTP_200_OK)
async def set_coding_mode(request: CodingModeRequest) -> dict:
    """Manually toggle NVIDIA coding mode on/off for the orchestrator."""
    try:
        orch = get_orchestrator()
        orch.set_coding_mode(request.enabled)
        return {"success": True, "coding_mode": orch.coding_mode}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to toggle coding mode: {str(e)}"
        ) from e


# ==============================================================================
# Phase 1-5: Memory hub, visual memories, personas, skills catalog, local auth
# ==============================================================================


@api_router.get("/settings/memory", status_code=status.HTTP_200_OK)
async def read_memory_settings() -> dict:
    """Owner controls for automatic learning, pause and retention."""
    from backend.app.memory.memory_settings import get_memory_settings

    return {"success": True, "settings": get_memory_settings()}


@api_router.post("/settings/memory", status_code=status.HTTP_200_OK)
async def save_memory_settings(request: MemorySettingsRequest) -> dict:
    from backend.app.memory.memory_settings import set_memory_settings

    patch = {key: value for key, value in request.model_dump().items() if value is not None}
    if not patch:
        raise HTTPException(status_code=400, detail="No memory setting was provided.")
    try:
        settings = set_memory_settings(patch)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "settings": settings}


@api_router.post("/settings/memory/prune", status_code=status.HTTP_200_OK)
async def prune_memory(project_id: str = Query("personal", min_length=1, max_length=128)) -> dict:
    """Apply the retention window now. Explicit/critical memories are kept."""
    from backend.app.memory.memory_settings import get_memory_settings, prune_expired_memories

    try:
        deleted = prune_expired_memories(project_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Memory prune failed: {exc}") from exc
    return {
        "success": True,
        "project_id": project_id,
        "deleted": deleted,
        "retention_days": get_memory_settings()["retention_days"],
        "note": "Explicit owner facts and critical memories are never removed by retention.",
    }


@api_router.get("/memory/visual", status_code=status.HTTP_200_OK)
async def list_visual_memories(project_id: str = Query("personal", min_length=1, max_length=128)) -> dict:
    from backend.app.memory.visual_memories import list_visual_memories as list_items

    return {"success": True, "project_id": project_id, "memories": list_items(project_id)}


@api_router.post("/memory/visual", status_code=status.HTTP_200_OK)
async def add_visual_memory(
    file: UploadFile = File(...),
    caption: str = Form("", max_length=500),
    project_id: str = Form("personal", min_length=1, max_length=128),
) -> dict:
    from backend.app.memory.visual_memories import add_visual_memory as add_item

    data = await file.read()
    try:
        record = add_item(project_id, caption, file.content_type or "", data, filename=file.filename or "memory")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not store visual memory: {exc}") from exc
    return {"success": True, "memory": record}


@api_router.get("/memory/visual/{item_id}/image", status_code=status.HTTP_200_OK)
async def visual_memory_image(item_id: str, project_id: str = Query("personal", min_length=1, max_length=128)):
    from backend.app.memory.visual_memories import read_image_bytes

    result = read_image_bytes(item_id, project_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Image not found or its stored hash no longer matches.")
    data, content_type, _sha = result
    return Response(content=data, media_type=content_type, headers={"Cache-Control": "no-store"})


@api_router.delete("/memory/visual/{item_id}", status_code=status.HTTP_200_OK)
async def delete_visual_memory(item_id: str, project_id: str = Query("personal", min_length=1, max_length=128)) -> dict:
    from backend.app.memory.visual_memories import delete_visual_memory as delete_item

    if not delete_item(item_id, project_id):
        raise HTTPException(status_code=404, detail="Visual memory not found in this project.")
    return {"success": True, "deleted": item_id}


@api_router.get("/personas", status_code=status.HTTP_200_OK)
async def list_personas() -> dict:
    from backend.app.personas.store import list_personas as list_all

    return {"success": True, "personas": list_all()}


@api_router.post("/personas", status_code=status.HTTP_200_OK)
async def create_persona(request: PersonaRequest) -> dict:
    from backend.app.personas.store import create_persona as create_item

    if not request.name or not request.personality_prompt:
        raise HTTPException(status_code=400, detail="Name and personality instruction are required.")
    try:
        persona = create_item(request.name, request.voice or "", request.personality_prompt, request.theme or "slate")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "persona": persona}


@api_router.put("/personas/{persona_id}", status_code=status.HTTP_200_OK)
async def update_persona(persona_id: str, request: PersonaRequest) -> dict:
    from backend.app.personas.store import update_persona as update_item

    patch = {key: value for key, value in request.model_dump().items() if value is not None}
    if not patch:
        raise HTTPException(status_code=400, detail="No persona field was provided.")
    try:
        persona = update_item(persona_id, patch)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "persona": persona}


@api_router.delete("/personas/{persona_id}", status_code=status.HTTP_200_OK)
async def delete_persona(persona_id: str) -> dict:
    from backend.app.personas.store import delete_persona as delete_item

    try:
        deleted = delete_item(persona_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Persona not found.")
    return {"success": True, "deleted": persona_id}


@api_router.get("/skills/catalog", status_code=status.HTTP_200_OK)
async def skills_catalog() -> dict:
    """Read-only description of every registered tool. Never executes one."""
    from backend.app.skills.catalog import build_skill_catalog, catalog_summary

    cards = build_skill_catalog()
    return {"success": True, "summary": catalog_summary(cards), "skills": cards}


@api_router.get("/auth/status", status_code=status.HTTP_200_OK)
async def auth_status() -> dict:
    """Whether the local token is required. Never reveals the token itself."""
    from backend.app.security.local_auth import auth_required

    return {"require_auth": auth_required(), "paired": False}


@api_router.post("/auth/pair", status_code=status.HTTP_200_OK)
async def pair_local(request: PairRequest) -> dict:
    """Verify a pasted token. The token itself is never returned."""
    from backend.app.security.local_auth import verify_token

    if not verify_token(request.token):
        raise HTTPException(status_code=401, detail="That local token was not accepted.")
    return {"success": True, "paired": True}


@api_router.get("/settings/provider-key", status_code=status.HTTP_200_OK)
async def provider_key_status() -> dict:
    """Report which providers have a real key. Keys themselves are never returned."""
    from backend.app.brain.provider_key_store import provider_configured

    return {
        "success": True,
        "providers": {name: {"configured": provider_configured(name)} for name in ("groq", "gemini", "nvidia")},
        "note": "A saved key is written to the local .env file and needs a backend restart.",
    }


@api_router.post("/settings/provider-key", status_code=status.HTTP_200_OK)
async def save_provider_key(request: ProviderKeyRequest) -> dict:
    from backend.app.brain.provider_key_store import save_provider_key as save_key

    if not request.key:
        raise HTTPException(status_code=400, detail="key is required.")
    try:
        result = save_key(request.provider, request.key, request.slot)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result


@api_router.delete("/settings/provider-key", status_code=status.HTTP_200_OK)
async def delete_provider_key(provider: str = Query(..., min_length=1, max_length=20), slot: int = Query(1, ge=1, le=4)) -> dict:
    from backend.app.brain.provider_key_store import delete_provider_key as delete_key

    try:
        return delete_key(provider, slot)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ==============================================================================
# Phase 7-8: Your World web picks, awareness note, remote pairing (partial)
# ==============================================================================


class YourWorldSettingsRequest(BaseModel):
    web_picks: Optional[StrictBool] = None
    awareness: Optional[StrictBool] = None


class RemotePairRequest(BaseModel):
    project_id: str = Field("personal", max_length=128)


class RemoteVerifyRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=12)
    token: str = Field(..., min_length=1, max_length=200)


class RemoteChatRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=12)
    token: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=12000)


@api_router.get("/settings/your_world", status_code=status.HTTP_200_OK)
async def read_your_world_settings() -> dict:
    from backend.app.core.your_world import get_your_world_settings

    return {"success": True, "settings": get_your_world_settings()}


@api_router.post("/settings/your_world", status_code=status.HTTP_200_OK)
async def save_your_world_settings(request: YourWorldSettingsRequest) -> dict:
    from backend.app.core.your_world import set_your_world_settings

    patch = {key: value for key, value in request.model_dump().items() if value is not None}
    if not patch:
        raise HTTPException(status_code=400, detail="No setting was provided.")
    try:
        settings = set_your_world_settings(patch)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "settings": settings}


@api_router.post("/your_world/refresh", status_code=status.HTTP_200_OK)
async def refresh_your_world(project_id: str = Query("personal", min_length=1, max_length=128)) -> dict:
    """Opt-in web picks. Requires web_picks=true; never runs automatically."""
    from backend.app.core.your_world import build_web_picks

    try:
        data = await build_web_picks(project_id=project_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Web picks failed: {str(exc)[:200]}") from exc
    return {"success": True, "data": data, "error": None}


@api_router.get("/awareness", status_code=status.HTTP_200_OK)
async def awareness_status() -> dict:
    """Local note only; off by default, never captures screen or audio."""
    from backend.app.core.your_world import awareness_note

    return {"success": True, "data": awareness_note()}


@api_router.post("/remote/session", status_code=status.HTTP_200_OK)
async def create_remote_session(request: RemotePairRequest) -> dict:
    """Issue a short-lived pairing code. The token is shown once, never logged."""
    from backend.app.security.remote_session import store

    try:
        data = store.create(request.project_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    return {"success": True, "data": data}


@api_router.post("/remote/verify", status_code=status.HTTP_200_OK)
async def verify_remote_session(request: RemoteVerifyRequest) -> dict:
    from backend.app.security.remote_session import store

    item = store.verify(request.code, request.token)
    if item is None:
        raise HTTPException(status_code=401, detail="That pairing code or token was not accepted.")
    return {"success": True, "data": {"code": item["code"], "project_id": item["project_id"]}}


@api_router.post("/remote/chat", status_code=status.HTTP_200_OK)
async def remote_chat(request: RemoteChatRequest) -> dict:
    """A bounded chat relay for a paired device. Not a call and not encrypted."""
    from backend.app.security.remote_session import store
    from backend.app.services.chat_service import process_chat_message

    item = store.verify(request.code, request.token)
    if item is None:
        raise HTTPException(status_code=401, detail="Pair this device again; the code or token was not accepted.")
    orchestrator = get_orchestrator()
    try:
        result = await process_chat_message(
            orchestrator=orchestrator,
            content=request.content,
            session_id=None,
            project_id=item["project_id"],
            input_source="text",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Remote chat failed: {str(exc)[:200]}") from exc
    return {"success": True, "data": {"content": result["content"], "session_id": result["session_id"],
                                      "personality": result["personality"]}}


# ==============================================================================
# Face lock (opt-in, local-only, experimental)
# ==============================================================================


class FaceEnrollRequest(BaseModel):
    samples: int = Field(20, ge=5, le=60)


@api_router.get("/face-lock/status", status_code=status.HTTP_200_OK)
async def face_lock_status() -> dict:
    from backend.app.security import face_lock

    return {"success": True, "data": face_lock.status()}


@api_router.post("/face-lock/enroll", status_code=status.HTTP_200_OK)
async def face_lock_enroll(request: FaceEnrollRequest) -> dict:
    """Capture local face images and train a local model. Off until enrolled."""
    from backend.app.security import face_lock

    try:
        data = face_lock.enroll(samples=request.samples)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Face enrolment failed: {str(exc)[:200]}") from exc
    return {"success": bool(data.get("enrolled")), "data": data, "error": data.get("error")}


@api_router.post("/face-lock/verify", status_code=status.HTTP_200_OK)
async def face_lock_verify() -> dict:
    from backend.app.security import face_lock

    try:
        data = face_lock.verify()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Face check failed: {str(exc)[:200]}") from exc
    return {"success": True, "data": data, "error": data.get("error")}


@api_router.delete("/face-lock", status_code=status.HTTP_200_OK)
async def face_lock_disable() -> dict:
    from backend.app.security import face_lock

    return {"success": True, "data": face_lock.disable()}
