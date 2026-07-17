# AI Overlay

A lightweight, borderless desktop AI assistant for Windows 11 powered by **Google Gemini 2.5 Flash (Free Tier)**. It sits silently in your system tray and pops up instantly as an overlay when you press `Shift+F3`.

## Cost: Completely FREE

This app uses **Gemini 2.5 Flash** which has a **100% free tier** from Google:
- **Input tokens**: Free of charge
- **Output tokens**: Free of charge
- **No credit card required**
- Only caveat: your prompts may be used by Google to improve their products on the free tier

> You will **never be charged** for using this application.

## Features
- **Instant Access** — `Shift+F3` toggles the overlay from anywhere
- **Dark Themed** — Modern CustomTkinter UI, borderless and always-on-top
- **Streaming Responses** — Tokens appear in real-time as Gemini generates them
- **Copy Button** — One-click copy on any AI message
- **Conversation Memory** — Maintains context within a session
- **Settings Panel** — Paste your API key and adjust temperature
- **Draggable** — Click and drag the title bar to reposition
- **Smart Transparency** — 92% opacity, goes fully opaque on hover

## Setup

### 1. Get Your Free Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click **"Create API Key"** and copy it

### 2. Install & Run
```powershell
# Create virtual environment (first time only)
python -m venv venv

# Activate it
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the app
python main.py
```

### 3. Configure
1. Press `Shift+F3` to open the overlay
2. Click the gear icon
3. Paste your Gemini API key
4. Click **Save**
5. Start chatting!

## How It Works
1. **System Tray**: The app runs silently — look for the "AI" icon in your taskbar tray
2. **Hotkey**: `Shift+F3` toggles the overlay with a smooth fade animation
3. **Chat**: Type a message → press `Enter` to send (`Shift+Enter` for newline)
4. **New Chat**: Click "New Chat" to clear history and start fresh
5. **Exit**: Right-click the tray icon → "Exit"

## Files
| File | Purpose |
|------|---------|
| `main.py` | All application code (UI, AI, tray, hotkey) |
| `config.json` | Stores your API key and preferences (auto-generated) |
| `requirements.txt` | Python dependencies |

## Dependencies
- `customtkinter` — Modern dark-themed UI
- `google-genai` — Official Google Gemini SDK
- `keyboard` — Global hotkey listener
- `pystray` + `Pillow` — System tray icon
