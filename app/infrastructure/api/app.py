import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.application.services.conversation_orchestrator import ConversationOrchestrator
from app.application.use_cases.generate_response_use_case import GenerateResponseUseCase
from app.application.use_cases.handle_transcription_use_case import HandleTranscriptionUseCase
from app.infrastructure.adapters.deepgram_stt_adapter import DeepgramSTTAdapter  # noqa: F401 (used by controller)
from app.infrastructure.adapters.llm_intent_classifier_adapter import LLMIntentClassifierAdapter
from app.infrastructure.adapters.openai_llm_adapter import OpenAILLMAdapter
from app.infrastructure.api.websocket_controller import build_websocket_router
from app.infrastructure.config.settings import get_settings
from app.infrastructure.logging.logger import configure_logging
from app.infrastructure.prompts.file_prompt_repository import FilePromptRepository
from app.infrastructure.repositories.in_memory_session_repository import InMemorySessionRepository

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """
    Application factory: build and wire the FastAPI instance.

    All dependencies (adapters, repositories, use cases, orchestrator) are
    instantiated here and injected downward. No global state is used.
    Called once at startup; also supports uvicorn's --factory reload mode.

    Returns:
        A fully configured FastAPI application ready to accept requests.
    """
    # Configure logging first so startup messages are captured correctly
    configure_logging()
    settings = get_settings()
    logger.info("Wiring application dependencies")

    # ── Infrastructure: adapters ───────────────────────────────────────────────

    # LLM adapter used for both response generation and intent classification
    llm_adapter = OpenAILLMAdapter(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        base_url=settings.openai_base_url,
    )

    # Prompt repository reads .txt files from the configured prompts directory
    prompt_repository = FilePromptRepository(prompts_dir=settings.prompts_dir)

    # Intent classifier wraps the LLM + prompts behind the port interface
    intent_classifier = LLMIntentClassifierAdapter(
        llm=llm_adapter,
        prompt_repository=prompt_repository,
    )

    # Shared in-memory session repository (one instance for the whole process)
    session_repository = InMemorySessionRepository()

    # ── Application: use cases and orchestrator ───────────────────────────────

    handle_transcription = HandleTranscriptionUseCase(
        session_repository=session_repository,
        intent_classifier=intent_classifier,
    )

    generate_response = GenerateResponseUseCase(
        llm=llm_adapter,
        session_repository=session_repository,
        prompt_repository=prompt_repository,
    )

    orchestrator = ConversationOrchestrator(
        handle_transcription=handle_transcription,
        generate_response=generate_response,
    )

    # ── FastAPI app ────────────────────────────────────────────────────────────

    app = FastAPI(
        title="Conversational Agent",
        version="0.1.0",
        description="Voice-based AI agent backend — MVP",
    )

    # Register the WebSocket router, injecting all session-level dependencies
    ws_router = build_websocket_router(
        orchestrator=orchestrator,
        deepgram_api_key=settings.deepgram_api_key,
        deepgram_model=settings.deepgram_model,
        deepgram_language=settings.deepgram_language,
        session_repository=session_repository,
    )
    app.include_router(ws_router)

    @app.get("/health", tags=["ops"], summary="Health check")
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    # Mount the static frontend AFTER all API routes so it does not shadow them.
    # html=True makes FastAPI serve index.html for unknown paths (SPA behaviour).
    _front_dir = Path(__file__).parent / "front"
    if _front_dir.is_dir():
        app.mount("/", StaticFiles(directory=str(_front_dir), html=True), name="front")

    logger.info("Application ready")
    return app
