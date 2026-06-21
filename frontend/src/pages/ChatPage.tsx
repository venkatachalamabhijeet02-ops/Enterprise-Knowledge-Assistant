import { FormEvent, useEffect, useRef, useState } from "react";
import ChatMessageBubble from "../components/ChatMessageBubble";
import { getErrorMessage } from "../api/client";
import {
  ChatMessage,
  ChatSessionDetail,
  ChatSessionSummary,
  createChatSession,
  deleteChatSession,
  getChatSession,
  listChatSessions,
  sendChatMessage,
} from "../api/chat";

export default function ChatPage() {
  const [sessions, setSessions] = useState<ChatSessionSummary[]>([]);
  const [activeSession, setActiveSession] = useState<ChatSessionDetail | null>(null);
  const [loadingSessions, setLoadingSessions] = useState(true);
  const [loadingChat, setLoadingChat] = useState(false);
  const [sending, setSending] = useState(false);
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  async function loadSessions(selectLatest = false) {
    setLoadingSessions(true);
    setError(null);
    try {
      const list = await listChatSessions();
      setSessions(list);
      if (selectLatest && list.length > 0 && !activeSession) {
        await openSession(list[0].id);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoadingSessions(false);
    }
  }

  async function openSession(sessionId: string) {
    setLoadingChat(true);
    setError(null);
    try {
      const detail = await getChatSession(sessionId);
      setActiveSession(detail);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoadingChat(false);
    }
  }

  async function handleNewChat() {
    setError(null);
    try {
      const session = await createChatSession();
      await loadSessions();
      await openSession(session.id);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function handleDeleteSession(sessionId: string) {
    if (!window.confirm("Delete this chat?")) return;
    setError(null);
    try {
      await deleteChatSession(sessionId);
      if (activeSession?.id === sessionId) {
        setActiveSession(null);
      }
      await loadSessions();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function handleSend(e: FormEvent) {
    e.preventDefault();
    if (sending) return;

    const text = input.trim();
    if (!text || sending) return;

    setSending(true);
    setError(null);

    try {
      let sessionId = activeSession?.id;
      if (!sessionId) {
        const created = await createChatSession();
        sessionId = created.id;
      }

      const optimisticUser: ChatMessage = {
        id: `temp-user-${Date.now()}`,
        role: "user",
        content: text,
        created_at: new Date().toISOString(),
      };

      setActiveSession((prev) =>
        prev
          ? {
              ...prev,
              messages: [...prev.messages, optimisticUser],
            }
          : {
              id: sessionId!,
              title: "New chat",
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
              messages: [optimisticUser],
            }
      );
      setInput("");

      const result = await sendChatMessage(sessionId!, text);
      const detail = await getChatSession(result.session_id);
      setActiveSession(detail);
      await loadSessions();
    } catch (err) {
      setError(getErrorMessage(err));
      if (activeSession?.id) {
        await openSession(activeSession.id);
      }
    } finally {
      setSending(false);
    }
  }

  useEffect(() => {
    loadSessions();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeSession?.messages, sending]);

  return (
    <div className="chat-layout card">
      <aside className="chat-sidebar">
        <div className="chat-sidebar-header">
          <h2>Chats</h2>
          <button type="button" className="primary" onClick={handleNewChat}>
            New chat
          </button>
        </div>
        {loadingSessions && <p className="chat-muted">Loading history…</p>}
        {!loadingSessions && sessions.length === 0 && (
          <p className="chat-muted">No chats yet. Start a new conversation.</p>
        )}
        <ul className="chat-session-list">
          {sessions.map((session) => (
            <li key={session.id}>
              <button
                type="button"
                className={
                  activeSession?.id === session.id
                    ? "chat-session-item active"
                    : "chat-session-item"
                }
                onClick={() => openSession(session.id)}
              >
                <span className="chat-session-title">{session.title}</span>
                <span className="chat-session-meta">
                  {session.message_count} messages
                </span>
              </button>
              <button
                type="button"
                className="chat-session-delete"
                title="Delete chat"
                onClick={() => handleDeleteSession(session.id)}
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      </aside>

      <section className="chat-main">
        <h1>Knowledge Assistant</h1>
        <p className="chat-hint">
          Ask questions about your uploaded PDFs. Answers are grounded in your documents with
          source citations.
        </p>

        {loadingChat && <p className="chat-muted">Loading chat…</p>}

        {!loadingChat && !activeSession && (
          <div className="chat-empty">
            <p>Select a chat or start a new one.</p>
            <button type="button" className="primary" onClick={handleNewChat}>
              New chat
            </button>
          </div>
        )}

        {activeSession && (
          <div className="chat-messages">
            {activeSession.messages.length === 0 && (
              <p className="chat-muted">
                Try: &quot;What is our refund policy?&quot; or &quot;Summarize the onboarding
                document.&quot;
              </p>
            )}
            {activeSession.messages.map((message) => (
              <ChatMessageBubble key={message.id} message={message} />
            ))}
            {sending && (
              <div className="chat-bubble assistant">
                <div className="chat-bubble-role">Assistant</div>
                <p className="chat-muted">Thinking…</p>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}

        <form onSubmit={handleSend} className="chat-input-form">
          <input
            type="text"
            value={input}
            placeholder="Ask about your company documents…"
            disabled={sending}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="primary" disabled={sending || !input.trim()}>
            {sending ? "Sending…" : "Send"}
          </button>
        </form>

        {error && <p className="form-error">{error}</p>}
      </section>
    </div>
  );
}
