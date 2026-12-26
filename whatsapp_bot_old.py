
import pyautogui
import pytesseract
import time
import os
import subprocess
from ai_client import ask_ai


# SETTINGS
CHECK_INTERVAL = 5
AUTO_SEND = True

LAST_MESSAGE_FILE = "last_replied.txt"


# 1. Send WhatsApp message
def send_whatsapp_message(reply):

    subprocess.run(
        "pbcopy",
        input=reply,
        text=True,
        check=True
    )

    pyautogui.click(883, 910)
    time.sleep(1)

    pyautogui.keyDown("command")
    time.sleep(0.3)
    pyautogui.press("v")
    time.sleep(0.3)
    pyautogui.keyUp("command")

    time.sleep(1)
    pyautogui.press("enter")
    time.sleep(1)


# 2. Read incoming messages using OCR
def read_incoming_messages():

    screenshot = pyautogui.screenshot(
        region=(528, 113, 902, 752)
    )

    data = pytesseract.image_to_data(
        screenshot,
        output_type=pytesseract.Output.DICT,
        config="--psm 11"
    )

    words = []

    for i, word in enumerate(data["text"]):

        word = word.strip()
        x = data["left"][i]
        y = data["top"][i]
        confidence = float(data["conf"][i])

        if not word or confidence <= 30 or x >= 500:
            continue

        if ":" in word or word.lower() in ["am", "pm"]:
            continue

        if not any(char.isalnum() for char in word):
            continue

        words.append({
            "text": word,
            "x": x,
            "y": y
        })

    # Sort words by position
    words.sort(key=lambda item: (item["y"], item["x"]))

    incoming_messages = []

    # Group words into lines
    for word in words:

        if (
            not incoming_messages
            or abs(incoming_messages[-1]["y"] - word["y"]) > 15
        ):
            incoming_messages.append({
                "y": word["y"],
                "words": [word["text"]]
            })

        else:
            incoming_messages[-1]["words"].append(word["text"])

    return incoming_messages


# 3. Read last replied message
def get_last_replied():

    if os.path.exists(LAST_MESSAGE_FILE):

        with open(LAST_MESSAGE_FILE, "r") as file:
            return file.read().strip()

    return ""


# 4. Save replied message
def save_last_replied(message):
    with open(LAST_MESSAGE_FILE, "w", encoding="utf-8") as file:
        file.write(message.strip())

    print("Saved in file:", repr(message.strip()))


# 5. Continuous automation
print("WhatsApp AI Auto Reply Bot Started!")

try:

    while True:

        print("\nChecking new messages...")

        # Fresh OCR every cycle
        incoming_messages = read_incoming_messages()

        if not incoming_messages:
            print("No incoming messages found.")
            time.sleep(CHECK_INTERVAL)
            continue

        # Last 3 incoming messages
        recent_messages = incoming_messages[-3:]

        chat_context = "\n".join(
            "Sender: " + " ".join(message["words"])
            for message in recent_messages
        )

        latest_message = " ".join(
            incoming_messages[-1]["words"]
        )

        last_replied = get_last_replied()

        print("Latest Message:", latest_message)

        if latest_message == last_replied:

            print("Already replied. Waiting for new message.")

        else:

            print("\nChat Context:")
            print(chat_context)

            # Generate contextual AI reply
            reply = ask_ai(chat_context)

            print("\nAI Reply:", reply)

            if reply and reply.strip():

                if AUTO_SEND:
                    send_whatsapp_message(reply)
                    print("Reply sending attempted.")
                else:
                    print("TEST MODE: Message not sent.")

                save_last_replied(latest_message)

        time.sleep(CHECK_INTERVAL)


except KeyboardInterrupt:

    print("\nBot stopped by user.")


except Exception as error:

    print("Error:", error)
