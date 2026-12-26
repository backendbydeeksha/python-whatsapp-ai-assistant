# Python WhatsApp AI Assistant 🤖

A Python-based WhatsApp AI Assistant that uses a locally running Ollama language model to generate short, natural and context-aware replies.

## 🚀 Project Overview

This project aims to automate WhatsApp conversations using Python and AI. It captures chat content, processes messages and generates replies using a locally hosted LLM.

The project is currently under development.

## 🛠️ Technologies Used

- Python
- Ollama
- Qwen 2.5 (3B)
- PyAutoGUI
- Pytesseract (OCR)
- Pillow (PIL)

## ✨ Features

- AI-powered reply generation.
- Local AI model using Ollama.
- Short and natural conversational responses.
- Conversation context support.
- WhatsApp desktop automation using Python.
- Clipboard-based message input.

## 📁 Project Structure

```text
python-whatsapp-ai-assistant/
│
├── ai_client.py
├── whatsapp_bot.py
├── whatsapp_bot_old.py
├── test.py
├── .gitignore
└── README.md
```

## ⚙️ Requirements

- Python 3
- Ollama
- WhatsApp Desktop
- Tesseract OCR

## 🔧 Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/backendbydeeksha/python-whatsapp-ai-assistant.git
cd python-whatsapp-ai-assistant
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python3 -m pip install pyautogui pytesseract pillow ollama
```

### 4. Install and run Ollama

Download Ollama from https://ollama.com/

Pull the model:

```bash
ollama pull qwen2.5:3b
```

### 5. Run the project

```bash
python whatsapp_bot.py
```

## ⚠️ Current Status

This project is a learning project and is still under development. Message detection, duplicate prevention and reliable automatic replies are being improved.

Automatic message sending should remain disabled during testing.

## 🎯 Learning Goals

- Strengthen Python programming skills.
- Learn AI integration with local LLMs.
- Explore desktop automation.
- Build practical AI automation projects.

## 👩‍💻 Author

**Deeksha Dhiman**

GitHub: https://github.com/backendbydeeksha
