"use client";

import { useEffect, useMemo, useState, type FormEvent } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { API_BASE } from "@/lib/config";
import type { ChatDetail, ChatSummary, Message, User } from "@/lib/types";

const GUEST_STORAGE_KEY = "mr-ai-chat-history";
const AUTH_STORAGE_KEY = "mr-ai-auth";

export default function ChatApp() {
  const [draft, setDraft] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [token, setToken] = useState("");
  const [user, setUser] = useState<User | null>(null);
  const [chats, setChats] = useState<ChatSummary[]>([]);
  const [activeChatId, setActiveChatId] = useState<number | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authMessage, setAuthMessage] = useState("");

  const isSignedIn = Boolean(token && user);

  const authHeaders = useMemo(() => {
    return token ? { Authorization: `Bearer ${token}` } : {};
  }, [token]);

  useEffect(() => {
    try {
      const savedAuth = window.localStorage.getItem(AUTH_STORAGE_KEY);
      if (savedAuth) {
        const parsed = JSON.parse(savedAuth);
        if (parsed.token && parsed.user) {
          setToken(parsed.token);
          setUser(parsed.user);
          return;
        }
      }

      const savedMessages = window.localStorage.getItem(GUEST_STORAGE_KEY);
      if (savedMessages) {
        setMessages(JSON.parse(savedMessages));
      }
    } catch {
      window.localStorage.removeItem(AUTH_STORAGE_KEY);
    }
  }, []);

  useEffect(() => {
    if (!isSignedIn) {
      window.localStorage.setItem(GUEST_STORAGE_KEY, JSON.stringify(messages));
    }
  }, [messages, isSignedIn]);

  useEffect(() => {
    if (isSignedIn) {
      void loadChats();
    }
  }, [isSignedIn]);

  const apiFetch = async (path: string, init: RequestInit = {}) => {
    return fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...authHeaders,
        ...(init.headers || {}),
      },
    });
  };

  const loadChats = async () => {
    const response = await apiFetch("/chats");
    if (!response.ok) {
      if (response.status === 401) {
        signOut();
      }
      return;
    }
    setChats(await response.json());
  };

  const loadChat = async (chatId: number) => {
    const response = await apiFetch(`/chats/${chatId}`);
    if (!response.ok) {
      return;
    }
    const chat: ChatDetail = await response.json();
    setActiveChatId(chat.id);
    setMessages(chat.messages.map((message) => ({ role: message.role, content: message.content })));
  };

  const handleAuth = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setAuthMessage("");

    const response = await fetch(`${API_BASE}/auth/${authMode}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });

    if (!response.ok) {
      let detail = "Authentication failed.";
      try {
        const error = await response.json();
        detail = error.detail || detail;
      } catch {
        // Keep the default message.
      }
      setAuthMessage(Array.isArray(detail) ? "Check your email and password." : detail);
      return;
    }

    const data: { token: string; user: User } = await response.json();
    setToken(data.token);
    setUser(data.user);
    setActiveChatId(null);
    setMessages([]);
    setPassword("");
    setAuthMessage("");
    window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(data));
  };

  const signOut = () => {
    setToken("");
    setUser(null);
    setChats([]);
    setActiveChatId(null);
    setMessages([]);
    window.localStorage.removeItem(AUTH_STORAGE_KEY);

    try {
      const savedMessages = window.localStorage.getItem(GUEST_STORAGE_KEY);
      if (savedMessages) {
        setMessages(JSON.parse(savedMessages));
      }
    } catch {
      // Ignore invalid local data.
    }
  };

  const startNewChat = () => {
    setActiveChatId(null);
    setMessages([]);
    if (!isSignedIn) {
      window.localStorage.removeItem(GUEST_STORAGE_KEY);
    }
  };

  const deleteChat = async (chatId: number) => {
    const response = await apiFetch(`/chats/${chatId}`, { method: "DELETE" });
    if (!response.ok) {
      return;
    }

    setChats((prev) => prev.filter((chat) => chat.id !== chatId));
    if (activeChatId === chatId) {
      setActiveChatId(null);
      setMessages([]);
    }
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const trimmed = draft.trim();
    if (!trimmed || loading) {
      return;
    }

    const userMessage: Message = { role: "user", content: trimmed };
    const assistantPlaceholder: Message = { role: "assistant", content: "" };

    setMessages((prev) => [...prev, userMessage, assistantPlaceholder]);
    setDraft("");
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE}/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...authHeaders,
        },
        body: JSON.stringify({ message: trimmed, chat_id: activeChatId }),
      });

      if (!response.ok) {
        let detail = "Unable to connect to the chatbot backend.";
        try {
          detail = await response.text();
        } catch {
          // Keep the default message.
        }
        replaceLastAssistant(detail);
        return;
      }

      const nextChatId = response.headers.get("X-Chat-Id");
      if (nextChatId) {
        setActiveChatId(Number(nextChatId));
      }

      if (!response.body) {
        replaceLastAssistant("No response body from backend.");
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let assistantText = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) {
          break;
        }

        assistantText += decoder.decode(value, { stream: true });
        replaceLastAssistant(assistantText);
      }

      assistantText += decoder.decode();
      replaceLastAssistant(assistantText);

      if (isSignedIn) {
        await loadChats();
      }
    } catch (error) {
      replaceLastAssistant(error instanceof Error ? error.message : "Unable to stream the response.");
    } finally {
      setLoading(false);
    }
  };

  const replaceLastAssistant = (content: string) => {
    setMessages((prev) => {
      const next = [...prev];
      next[next.length - 1] = { role: "assistant", content };
      return next;
    });
  };

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div>
          <div className="brand-row">
            <h1>Mr.ai</h1>
            <span>{isSignedIn ? "Synced" : "Guest"}</span>
          </div>
          <button type="button" className="secondary-button full-width" onClick={startNewChat}>
            New chat
          </button>
        </div>

        <div className="chat-list">
          {isSignedIn && chats.length > 0 ? (
            chats.map((chat) => (
              <button
                key={chat.id}
                type="button"
                className={`chat-item ${activeChatId === chat.id ? "active" : ""}`}
                onClick={() => void loadChat(chat.id)}
              >
                <span>{chat.title}</span>
                <small>{new Date(chat.updated_at).toLocaleDateString()}</small>
              </button>
            ))
          ) : (
            <p className="empty-state">No saved chats yet.</p>
          )}
        </div>
      </aside>

      <section className="chat-panel">
        <div className="messages">
          {messages.map((message, index) => (
            <article key={`${message.role}-${index}`} className={`message ${message.role}`}>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
            </article>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="composer">
          <input
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="Ask Mr.ai anything..."
            disabled={loading}
          />
          <button type="submit" disabled={loading}>
            {loading ? "Thinking..." : "Send"}
          </button>
        </form>

        {!isSignedIn ? (
          <form onSubmit={handleAuth} className="auth-card">
            <div className="auth-toggle">
              <button
                type="button"
                className={authMode === "login" ? "active" : ""}
                onClick={() => setAuthMode("login")}
              >
                Login
              </button>
              <button
                type="button"
                className={authMode === "register" ? "active" : ""}
                onClick={() => setAuthMode("register")}
              >
                Register
              </button>
            </div>
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="Email"
            />
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Password"
            />
            <button type="submit">{authMode === "login" ? "Sign in" : "Create account"}</button>
            {authMessage ? <p className="auth-message">{authMessage}</p> : null}
          </form>
        ) : (
          <div className="auth-card">
            <p>Signed in as {user?.email}</p>
            <button type="button" onClick={signOut}>
              Sign out
            </button>
          </div>
        )}
      </section>
    </main>
  );
}
