# AI Chatbot Documentation V1

## Using OpenRouter as the LLM Provider

**Version:** 1.0\
**Project Status:** Planning\
**Author:** Bemnet Yitagesu

------------------------------------------------------------------------

# 1. Project Overview

## Objective

Build a production-ready AI chatbot powered by Large Language Models
(LLMs) using **OpenRouter** as the unified model gateway. V1 focuses on
conversational AI only and is designed to evolve into a full AI
assistant.

## Goals

-   No sign-in required to try the chatbot
-   Fast, streaming AI responses
-   Clean, modern chat interface
-   Modular, scalable architecture
-   Easy switching between LLMs

------------------------------------------------------------------------

# 2. Vision

The long-term vision is to create an AI assistant comparable to ChatGPT,
Claude, and Gemini.

## V1

-   Chat only
-   Streaming responses
-   Markdown and code blocks
-   Guest mode
-   Optional authentication

## Future Versions

-   PDF Chat
-   Image understanding
-   Voice chat
-   Memory
-   Web search
-   AI agents
-   Tool calling
-   File uploads

------------------------------------------------------------------------

# 3. Why OpenRouter?

OpenRouter provides a single API for hundreds of AI models.

Benefits: - One API - Multiple providers - Easy model switching - Cost
optimization - No vendor lock-in

Example providers: - OpenAI - Anthropic - Google - Meta - DeepSeek -
Mistral - Qwen

------------------------------------------------------------------------

# 4. System Architecture

``` text
User
  │
Next.js Frontend
  │
FastAPI Backend
  │
Prompt Builder
  │
OpenRouter API
  │
Selected LLM
  │
AI Response
```

------------------------------------------------------------------------

# 5. Guest Mode (Default)

Visitors can immediately use the chatbot without creating an account.

Guest chats are stored locally in the browser.

Guest Session Example:

``` text
guest_xxxxxxxx
```

Advantages: - Zero friction - Better onboarding - Great for demos -
Faster testing

------------------------------------------------------------------------

# 6. Authentication

Authentication is optional.

Guest users: - Local chat history - Local preferences

Registered users: - Cloud sync - Cross-device history - Profile
settings - Future memory

Guests can later import local chats into their account.

------------------------------------------------------------------------

# 7. Functional Requirements

-   Start new chat
-   Continue conversations
-   Delete chats
-   Rename chats
-   Stream AI responses
-   Markdown rendering
-   Code highlighting
-   Model selection (future)

------------------------------------------------------------------------

# 8. Non-Functional Requirements

-   Modular architecture
-   Secure API
-   HTTPS
-   JWT (authenticated users)
-   Rate limiting
-   Scalable services

------------------------------------------------------------------------

# 9. Technology Stack

Frontend: - Next.js - React - TypeScript - Tailwind CSS - shadcn/ui

Backend: - FastAPI - Python - SQLAlchemy

Database: - PostgreSQL

Storage: - Browser Local Storage (Guest) - PostgreSQL (Registered)

Deployment: - Vercel - Railway - Supabase

------------------------------------------------------------------------

# 10. Database

## Users

-   id
-   email
-   password_hash
-   created_at

## Chats

-   id
-   user_id (nullable)
-   guest_id (nullable)
-   title
-   model
-   created_at

## Messages

-   id
-   chat_id
-   role
-   content
-   created_at

------------------------------------------------------------------------

# 11. API

POST /api/chat

POST /api/chat/stream

GET /api/chat/{id}

DELETE /api/chat/{id}

------------------------------------------------------------------------

# 12. Development Roadmap

Phase 1 - Project setup - Chat UI - OpenRouter integration

Phase 2 - Streaming - Chat persistence - Markdown

Phase 3 - Optional authentication - Sync chats

Phase 4 - Deployment

------------------------------------------------------------------------

# 13. Documentation Structure

``` text
docs/
├── 01_Project_Overview.md
├── 02_System_Architecture.md
├── 03_Tech_Stack.md
├── 04_Database_Design.md
├── 05_Backend_Architecture.md
├── 06_Frontend_Architecture.md
├── 07_API_Design.md
├── 08_Authentication.md
├── 09_LLM_Integration.md
├── 10_UI_UX_Guidelines.md
├── 11_Deployment.md
├── 12_Testing.md
└── 13_Roadmap.md
```

------------------------------------------------------------------------

# 14. Guiding Principles

1.  Guest-first experience.
2.  Provider-agnostic architecture.
3.  Streaming by default.
4.  Modular services.
5.  Production-ready foundation.
6.  Scalable for future AI features.
