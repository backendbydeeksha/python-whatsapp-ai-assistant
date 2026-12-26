
import ollama

MODEL = "qwen2.5:3b"

SYSTEM_PROMPT = """
You are a natural WhatsApp conversation assistant.

Rules:
1. Reply only to the latest incoming message.
2. Understand previous messages as conversation context.
3. Use short, natural and casual English or Hinglish.
4. Keep replies within 1-2 sentences.
5. Never invent facts or change the conversation topic.
6. Return only the message to send. No explanations.
"""

def ask_ai(chat_context):

    response = ollama.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": f"Conversation:\n{chat_context}\n\nReply to the latest incoming message."
            }
        ],
        options={
            "temperature": 0.4,
            "num_predict": 80
        }
    )

    return response["message"]["content"].strip()
