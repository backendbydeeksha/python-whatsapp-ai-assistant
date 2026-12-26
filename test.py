from ai_client import ask_ai

chat_context = """
Rahul: Bde busy ho
You: nhi
Rahul: Phr
Rahul: Kya kar rahe ho
You: Nothing much, how about you?
Rahul: weekend ka kya plan hai?

"""

reply = ask_ai(chat_context)

print("AI Reply:", reply)