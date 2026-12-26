
import os
import re
import time
import subprocess
import pyautogui
import pytesseract

from ai_client import ask_ai


# ---------------- SETTINGS ----------------

CHECK_INTERVAL = 5

# Pehle False hi rakho. Testing successful hone ke baad hi True karna.
AUTO_SEND = False

CHAT_REGION = (528, 113, 902, 752)

INPUT_COORDINATES = (883, 910)

# OCR crop ke andar incoming messages ka left-side area.
INCOMING_X_LIMIT = 550

# OCR grouping settings
LINE_Y_TOLERANCE = 14
BUBBLE_LINE_GAP = 45

# File will be saved in the same folder as this Python file.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LAST_MESSAGE_FILE = os.path.join(BASE_DIR, "last_replied.txt")


# ---------------- TEXT HELPERS ----------------

def normalize_text(text):
    """
    Case, punctuation and extra spaces ko normalize karta hai.
    Example:
    'Everything is going good!'
    'everything is going good'
    Dono ka normalized text same hoga.
    """

    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def is_timestamp(word):
    word = word.strip().lower()

    if re.fullmatch(r"\d{1,2}:\d{2}", word):
        return True

    if word in ["am", "pm"]:
        return True

    return False


# ---------------- OCR MESSAGE DETECTION ----------------

def read_incoming_messages():

    screenshot = pyautogui.screenshot(region=CHAT_REGION)

    data = pytesseract.image_to_data(
        screenshot,
        output_type=pytesseract.Output.DICT,
        config="--psm 11"
    )

    words = []
    time_words = []

    for i, raw_word in enumerate(data["text"]):

        word = raw_word.strip()

        if not word:
            continue

        try:
            confidence = float(data["conf"][i])
        except (ValueError, TypeError):
            continue

        x = data["left"][i]
        y = data["top"][i]
        width = data["width"][i]
        height = data["height"][i]

        # Ignore low-confidence OCR results.
        if confidence < 45:
            continue

        # Only incoming messages on the left.
        if x >= INCOMING_X_LIMIT:
            continue

        # Ignore timestamps and AM/PM.
        if is_timestamp(word):
            time_words.append({
                "text": word,
                "x": x,
                "y": y
            })
            continue



        # Ignore symbols/icons.
        if not any(char.isalnum() for char in word):
            continue

        words.append({
            "text": word,
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "confidence": confidence
        })

    if not words:
        return []

    # Sort by vertical position, then horizontal position.
    words.sort(key=lambda item: (item["y"], item["x"]))

    # -------- Step 1: Group words into text lines --------

    lines = []

    for word in words:

        word_center_y = word["y"] + word["height"] / 2

        matching_line = None

        for line in reversed(lines):

            if abs(line["center_y"] - word_center_y) <= LINE_Y_TOLERANCE:
                matching_line = line
                break

            if word_center_y - line["center_y"] > LINE_Y_TOLERANCE:
                break

        if matching_line is None:

            lines.append({
                "center_y": word_center_y,
                "words": [word],
                "left": word["x"]
            })

        else:

            matching_line["words"].append(word)

            # Update line's vertical center.
            matching_line["center_y"] = sum(
                item["y"] + item["height"] / 2
                for item in matching_line["words"]
            ) / len(matching_line["words"])

            matching_line["left"] = min(
                item["x"] for item in matching_line["words"]
            )

    lines.sort(key=lambda line: line["center_y"])

    # Attach nearby timestamp words to their OCR line.
    for line in lines:

        nearby_times = [
            item for item in time_words
            if abs(item["y"] - line["center_y"]) <= 20
        ]

        nearby_times.sort(key=lambda item: item["x"])

        line["timestamp"] = " ".join(
            item["text"] for item in nearby_times
        ).strip()

    # -------- Step 2: Group lines into message bubbles --------

    messages = []

    for line in lines:

        line["words"].sort(key=lambda item: item["x"])

        line_text = " ".join(
            item["text"] for item in line["words"]
        ).strip()

        if not line_text:
            continue

        line_confidence = sum(
            item["confidence"] for item in line["words"]
        ) / len(line["words"])

        previous_message = messages[-1] if messages else None

        if previous_message is not None:

            vertical_gap = (
                line["center_y"] - previous_message["last_y"]
            )

            left_difference = abs(
                line["left"] - previous_message["left"]
            )

            same_bubble = (
                vertical_gap <= BUBBLE_LINE_GAP
                and left_difference <= 35
            )

        else:
            same_bubble = False

        if same_bubble:

            previous_message["text"] += " " + line_text
            previous_message["last_y"] = line["center_y"]

            previous_message["confidence_values"].append(
                line_confidence
            )
            if not previous_message["timestamp"]:
                previous_message["timestamp"] = line.get("timestamp", "")

        else:

            messages.append({
                "text": line_text,
                "left": line["left"],
                "last_y": line["center_y"],
                "confidence_values": [line_confidence],
                "timestamp": line.get("timestamp", ""),
                

            })

    # -------- Step 3: Clean and validate bubbles --------

    cleaned_messages = []

    for message in messages:

        text = message["text"].strip()

        # Ignore WhatsApp system notices.
        lower_text = text.lower()

        if "whatsapp doesn't support" in lower_text:
            continue

        if "please send the message as text" in lower_text:
            continue

        if len(normalize_text(text)) < 2:
            continue

        average_confidence = sum(
            message["confidence_values"]
        ) / len(message["confidence_values"])

        cleaned_messages.append({
            "text": text,
            "timestamp": message.get("timestamp", ""),
            "confidence": average_confidence,
            "y": message["last_y"],
            "left": message["left"],

        })

        print("\nOCR DEBUG DETAILS:")

        for message in cleaned_messages:
            print(
                "Text:", repr(message["text"]),
                "| Confidence:", round(message["confidence"], 2)
            )

    return cleaned_messages


# ---------------- DUPLICATE TRACKING ----------------

def make_message_signature(message):

    """
    Text + timestamp se message identity banegi.
    Isse same text ke alag messages ko distinguish karne mein help milegi.
    """

    return normalize_text(message["text"])

    # timestamp = message.get("timestamp", "")

    # return normalized + "|" + timestamp


def save_last_replied(message):

    with open(LAST_MESSAGE_FILE, "w", encoding="utf-8") as file:
        file.write(message.strip())

    print("Saved message:", repr(message.strip()))


def get_last_replied():

    if not os.path.exists(LAST_MESSAGE_FILE):
        return ""

    with open(LAST_MESSAGE_FILE, "r", encoding="utf-8") as file:
        return file.read().strip()


# ---------------- WHATSAPP SENDING ----------------

def send_whatsapp_message(reply):

    # Copy reply to macOS clipboard.
    subprocess.run(
        "pbcopy",
        input=reply,
        text=True,
        check=True
    )

    # Click WhatsApp message input.
    pyautogui.click(*INPUT_COORDINATES)
    time.sleep(1)

    # Paste using the tested macOS keyboard method.
    pyautogui.keyDown("command")
    time.sleep(0.3)

    pyautogui.press("v")
    time.sleep(0.3)

    pyautogui.keyUp("command")

    time.sleep(1)

    # Send message.
    pyautogui.press("enter")
    time.sleep(1)


# ---------------- AI REPLY ----------------

def generate_reply(recent_messages, latest_message):

    context_lines = []

    for message in recent_messages:

        if message["text"] == latest_message["text"]:
            continue

        context_lines.append(
            "Previous incoming message: " + message["text"]
        )

    context = "\n".join(context_lines)

    chat_context = f"""
You are replying in a WhatsApp conversation.

Previous incoming messages:
{context}

LATEST INCOMING MESSAGE:
{latest_message["text"]}

Reply ONLY to the LATEST INCOMING MESSAGE.
Use previous messages only for context.
Write a short, natural and casual reply.
Use simple English or Hinglish.
Return only the reply message.
"""

    return ask_ai(chat_context).strip()


# ---------------- MAIN BOT ----------------

print("WhatsApp AI Auto Reply Bot Started!")

print("AUTO_SEND:", AUTO_SEND)

last_processed_signature = None
baseline_created = False


try:

    while True:

        print("\nChecking new messages...")

        incoming_messages = read_incoming_messages()

        if not incoming_messages:

            print("No incoming messages detected.")

            time.sleep(CHECK_INTERVAL)
            continue

        # Print detected bubbles for debugging.
        print("\nDetected incoming messages:")

        for message in incoming_messages[-5:]:
            print("-", message["text"])

        latest_message = incoming_messages[-1]

        latest_text = latest_message["text"]

        print("\nLatest incoming message:", latest_text)

        # Do not process low-confidence OCR.
        if latest_message["confidence"] < 55:

            print("OCR confidence is low. Skipping this cycle.")

            time.sleep(CHECK_INTERVAL)
            continue

        # Timestamp is not yet attached by this OCR version.
        # Normalized text is used for duplicate checking.
        latest_signature = make_message_signature(latest_message)

        # -------- Startup baseline --------

        if not baseline_created:

            last_processed_signature = latest_signature

            save_last_replied(latest_text)

            baseline_created = True

            print("\nStartup baseline created.")
            print("Old messages will NOT receive replies.")

            time.sleep(CHECK_INTERVAL)
            continue

        # -------- Duplicate check --------

        if latest_signature == last_processed_signature:

            print("Same message detected. No duplicate reply.")

            time.sleep(CHECK_INTERVAL)
            continue

        # -------- New incoming message --------

        print("\nNew incoming message detected!")

        recent_messages = incoming_messages[-3:]

        print("Generating reply for:", latest_text)

        try:

            reply = generate_reply(
                recent_messages,
                latest_message
            )

        except Exception as error:

            print("AI error:", error)

            time.sleep(CHECK_INTERVAL)
            continue

        if not reply or len(reply) > 400:

            print("AI reply is empty or too long. Skipping.")

            time.sleep(CHECK_INTERVAL)
            continue

        if normalize_text(reply) == normalize_text(latest_text):

            print("AI repeated the incoming message. Skipping.")

            time.sleep(CHECK_INTERVAL)
            continue

        print("\nAI Reply:", reply)

        # IMPORTANT: Mark message as processed BEFORE sending.
        last_processed_signature = latest_signature

        save_last_replied(latest_text)

        if AUTO_SEND:

            send_whatsapp_message(reply)

            print("Reply sending attempted.")

        else:

            print("TEST MODE: Message not sent.")

        # Mark this message as processed only after a valid reply.
        last_processed_signature = latest_signature

        save_last_replied(latest_text)

        time.sleep(CHECK_INTERVAL)


except KeyboardInterrupt:

    print("\nBot stopped by user.")


except Exception as error:

    print("Unexpected error:", error)
