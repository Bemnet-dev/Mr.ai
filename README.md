# Mr.ai Chatbot

Production-oriented AI chatbot starter with a Next.js frontend, FastAPI backend,
OpenRouter integration, guest chat, optional accounts, streaming responses, and
synced chat history.

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/              # Route modules and auth dependencies
│   │   │   ├── auth.py
│   │   │   ├── chats.py
│   │   │   └── dependencies.py
│   │   ├── core/             # configuration and security helpers
│   │   ├── db/               # database connection and schema bootstrap
│   │   ├── schemas/          # request/response models
│   │   ├── services/         # external service integrations
│   │   └── main.py           # FastAPI application entrypoint
│   ├── .env.example
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── app/                  # Next.js app router entrypoints
│   ├── components/
│   │   └── chat/             # chat feature UI and state
│   ├── lib/                  # frontend config and shared types
│   ├── .env.example
│   ├── package.json
│   └── tsconfig.json
└── docs/                     # planning notes and architecture guidance
```

## Setup

Install backend dependencies:

```bash
cd backend
pip install -r requirements.txt
```

Create `backend/.env` from `backend/.env.example`:

```bash
OPENROUTER_API_KEY=your_openrouter_api_key_here
APP_SECRET_KEY=change_me_to_a_long_random_secret
DEFAULT_MODEL=gpt-4o-mini
DATA_DIR=./data
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

Install frontend dependencies:

```bash
cd frontend
npm install
```

Create `frontend/.env.local` from `frontend/.env.example` if the backend URL
changes:

```bash
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api
```

## Run Locally

Start the backend:

```bash
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Start the frontend:

```bash
cd frontend
npm run dev
```

Open `http://localhost:3000`.

## Notes

- Guest messages are stored in browser local storage.
- Registered-user chats are stored in SQLite under `backend/data/` by default.
- `backend/data/`, local env files, logs, virtual environments, `node_modules`,
  and `.next` are intentionally ignored.
- Real AI responses require a valid OpenRouter API key and network access.
