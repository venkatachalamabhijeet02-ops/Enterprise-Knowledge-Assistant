import { memo } from "react";
import { ChatMessage } from "../api/chat";

/**
 * One chat message bubble — memoized so typing in the input
 * does not re-render every message in the list.
 */
const ChatMessageBubble = memo(function ChatMessageBubble({
  message,
}: {
  message: ChatMessage;
}) {
  return (
    <div
      className={message.role === "user" ? "chat-bubble user" : "chat-bubble assistant"}
    >
      <div className="chat-bubble-role">
        {message.role === "user" ? "You" : "Assistant"}
      </div>
      <p>{message.content}</p>
      {message.role === "assistant" && message.citations && message.citations.length > 0 && (
        <div className="chat-citations">
          <strong>Sources</strong>
          <ul>
            {message.citations.map((cite, index) => (
              <li key={`${cite.document_id}-${cite.chunk_index}-${index}`}>
                <span className="citation-label">
                  {cite.original_filename}
                  {cite.page_number ? ` · page ${cite.page_number}` : ""}
                  {` · chunk ${cite.chunk_index + 1}`}
                  {` · ${(cite.score * 100).toFixed(0)}% match`}
                </span>
                <p className="citation-excerpt">{cite.text}</p>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
});

export default ChatMessageBubble;
