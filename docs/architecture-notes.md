# Architecture Notes

## Structure

- Backend entrypoints live under backend/app with domain-oriented packages such as api/, core/, db/, schemas/, and services/.
- API concerns are split into auth and chat modules so the router remains focused and easier to evolve.
- Frontend feature code is grouped under components/chat for chat-specific UI logic and state.

## Principles

- Keep business logic near the feature boundary.
- Keep shared utilities in core/lib-style folders.
- Favor explicit, typed contracts between frontend and backend.
