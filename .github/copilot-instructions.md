# Repository instructions for GitHub Copilot

You are working on a Python backend microservice for a local MVP of a voice-based AI agent.

## Project goal
Build a backend service that receives live audio from a local client, streams it to Deepgram for speech-to-text, decides whether the agent should answer, and, if needed, generates a text response with an LLM.

The agent must:
- respond only when the user is asking a question or presenting a problem,
- avoid responding when the user is just explaining something or answering,
- respond in Spanish if the detected language is Spanish,
- respond in English if the detected language is English.

## Mandatory architecture
Use hexagonal architecture.

The codebase must be organized into these layers:
- `application`: use cases, orchestration services, ports, DTOs, utility helpers
- `domain`: business entities, value objects, enums, domain services, business rules
- `infrastructure`: external integrations, API adapters, repositories, config, logging, prompt loading

Respect dependency direction:
- `domain` must not depend on `application` or `infrastructure`
- `application` may depend on `domain`
- `infrastructure` may depend on `application` and `domain`

## Streaming requirement
This MVP must use streaming from the beginning.
Do not propose batch uploads or chunked POST-based transcription as the main design.
Assume the local client captures continuous audio and sends it to the backend through WebSocket.
Assume Deepgram handles incremental transcription in streaming mode.

## Technical preferences
- Python
- FastAPI
- WebSocket for streaming
- Deepgram for streaming STT
- LLM for text-only responses
- in-memory session state for this MVP
- no persistent database for now

## Session memory
For this MVP, keep session memory only in RAM.
Use an in-memory repository implementation for session context.
Do not introduce Redis, PostgreSQL, or any persistent database unless explicitly requested.

## LangGraph
Do not introduce LangGraph in the MVP unless explicitly requested.
Prefer a simple and clear orchestration based on application use cases and services.

## Prompts
Prompts must never be embedded directly in business logic code.
Store prompts in dedicated files under a prompts directory.
Always load prompts through a dedicated prompt loader component.

## Code quality rules
- Use type hints in Python
- Prefer minimal and safe changes
- Keep code modular by business logic and functionality
- Add structured logging
- Avoid unnecessary refactors
- Preserve backward compatibility when possible
- Do not mix framework concerns with domain logic

## API and adapters
Keep framework-specific code at the edges.
FastAPI controllers must be thin.
Controllers should delegate to application use cases.

## Ports and adapters
Define ports as interfaces/contracts required by the application layer.
Implement external integrations in infrastructure as adapters.
Do not couple application logic directly to Deepgram or the LLM SDK.

## Testing
Whenever you add or modify logic:
- add or update unit tests when relevant,
- avoid breaking existing behavior,
- verify there are no collateral regressions.

## Project style
Prefer explicit, readable, production-oriented code over clever abstractions.
Keep the MVP simple, but leave the structure ready to evolve.