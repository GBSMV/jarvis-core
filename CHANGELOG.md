# Changelog

Notable project changes are recorded here.

## [0.3.0] — 2026-12-29 (em desenvolvimento)

- Updated the Chat Completions adapter to send `max_completion_tokens`, avoiding the deprecated `max_tokens` parameter rejected by some reasoning models.

- Added `jarvis doctor` for offline provider configuration checks without printing API credentials.
- Added a supervised Android/Termux setup guide and tests for configuration diagnostics and secret redaction.

- Added a dependency-free HTTP provider for services compatible with Chat Completions.
- Kept the mock provider as the default and added environment-based provider selection.
- Added URL validation, HTTPS requirements for remote services, request timeout and output-token limits.
- Added sanitized provider errors and avoided automatic retries that could duplicate requests or costs.
- Added tests using mocked HTTP responses; no real credentials or paid API calls are needed for the test suite.
- Wired the configured provider into CLI and local API health reporting.
- Added a separate SQLite transcript store, bounded history context, conversation listing/retrieval/deletion endpoints, and CLI resume commands.
- Added tests for persistence, context ordering, API lifecycle, and deletion cascades.
- A live-provider connection still requires a separately selected service and operator-provided credentials.

## [0.2.0] — 2026-12-27

- Added structured personal memories with categories, source, importance, status, last-accessed time and optional expiry.
- Added a transactional, versioned SQLite migration that preserves legacy content and timestamps.
- Added word-based lexical search ranked by matches, key matches, importance and update time.
- Added memory editing, archive/restore, filtered listing, permanent deletion and JSON export.
- Added terminal commands and HTTP endpoints for memory management.
- Preserved the old \`/remember\`, \`/recall\`, \`/forget\`, \`POST /memories\`, \`GET /memories\` and \`DELETE /memories/{key}\` flows.
- Added tests for migration, structured metadata, expiry, archiving, export and in-memory SQLite operation.
- Kept runtime dependencies limited to the Python standard library.

## [0.1.1] — 2026-12-27

- Replaced the FastAPI/Pydantic/Uvicorn stack with a small WSGI API built on Python's standard library to avoid native Pydantic compilation on Android/Termux.
- Removed HTTPX from development dependencies; API tests now call the WSGI application directly.
- Added request-size limits and explicit JSON validation to the local API.
- Updated setup and architecture documentation for the dependency-light Android path.
- Added validation coverage for malformed API inputs and unknown routes.

## [0.1.0] — 2026-12-27

- Created a modular Python package.
- Added SQLite storage for explicit user memories.
- Added terminal commands for saving, searching, listing and deleting memories.
- Added a local FastAPI interface and optional API-key protection.
- Added a provider interface with an explicitly simulated provider.
- Added automated tests and initial architecture/roadmap documentation.
