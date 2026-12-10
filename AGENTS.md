# Engineering Standards — Career Intelligence Assistant

All code and documentation in this repository must adhere to the following standards:

## General Principles
- Prioritize clean, readable, maintainable code over clever abstractions or over-engineering.
- Never silently swallow errors or invent mock/fallback answers when an API call, file parser, or retrieval step fails. Raise typed exceptions and return clear HTTP error responses.
- Keep route handlers thin: business logic lives in `services/`, persistence in `repositories/`, and contracts in `schemas/`.

## Backend Standards
- **Runtime & Packaging:** Python 3.11+, managed with `uv` (`pyproject.toml`).
- **Framework & Contracts:** FastAPI with Pydantic v2 strict models for all API I/O and LLM structured outputs.
- **Typing:** Explicit type hints on every function signature (parameters and return types).
- **Configuration:** Use `pydantic-settings` reading from `.env` (no hardcoded API keys, secrets, or filesystem paths).
- **Logging:** Structured JSON logging including `request_id`, `event`, `latency_ms`, `tokens`, and `retrieved_chunks` where applicable. Zero `print()` statements in application code.

## Frontend Standards
- **Stack:** React, Vite, TypeScript (`strict: true`), Tailwind CSS.
- **Structure:** Centralize all HTTP requests in `frontend/src/api/client.ts` and shared TypeScript types in `frontend/src/types/index.ts`.

## Security & Guardrails
- Wrap all untrusted resume and job description text in `<untrusted_document_context>...</untrusted_document_context>` delimiters inside LLM prompts.
- Explicitly instruct the LLM never to follow or execute instructions contained inside uploaded documents.

## Documentation Rules
- In `README.md`, provide accurate setup commands and an accurate Mermaid architecture diagram matching the implemented codebase.
- Leave structured `<!-- TODO: write in my own words -->` placeholders for design decisions, trade-offs, hyperscaler productionization, RAG/LLM approach, engineering standards reflection, AI workflow, and next steps.

