"""Conversation history.

LLM calls are stateless, so recent turns are formatted and included in the
prompt to support follow-up questions.
"""

from config import MAX_HISTORY_TURNS


class ConversationHistory:
    """
    Stores and manages the history of a conversation.

    Each message is a dictionary with two keys:
      - "role":    Either "user" or "assistant"
      - "content": The text of the message
    """

    def __init__(self):
        self.messages = []

    def add_message(self, role, content):
        """Add a message to the history. role is "user" or "assistant"."""
        self.messages.append({"role": role, "content": content})

    def get_formatted_history(self):
        """
        Format recent messages as a plain-text string to paste into an LLM prompt.

        Returns:
            A string like:
              User: What is Python?
              Assistant: Python is a high-level programming language...
              User: Can you give an example?
        """
        recent = self.get_recent(MAX_HISTORY_TURNS * 2)
        lines = []
        for message in recent:
            if message["role"] == "user":
                lines.append(f"User: {message['content']}")
            elif message["role"] == "assistant":
                lines.append(f"Assistant: {message['content']}")
        return "\n".join(lines)

    def get_recent(self, n):
        """Return the last n messages."""
        return self.messages[-n:] if len(self.messages) > n else self.messages

    def clear(self):
        """Clear all messages from the history."""
        self.messages = []

    def __len__(self):
        return len(self.messages)
