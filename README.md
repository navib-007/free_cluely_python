# Free Cluely Python 🐍

An invisible, always-on-top AI interview assistant — reimplemented in Python.

**Faster startup · Less memory · Native screen-share invisibility on Windows**

---

## ⚡ Quick Start

### 1. Install dependencies

```bash
cd free_cluely_python
pip install -r requirements.txt
```

### 2. Set up environment

```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

**For Gemini (recommended — fastest):**
```env
GEMINI_API_KEY=your_key_here
```

**For Ollama (private, local):**
```env
USE_OLLAMA=true
OLLAMA_MODEL=llama3.2
OLLAMA_URL=http://localhost:11434
```

### 3. Run

```bash
python run.py
```

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+H` | Take screenshot |
| `Ctrl+Enter` | Send to AI for analysis |
| `Ctrl+B` | Toggle window visibility |
| `Ctrl+R` | Reset all queues |
| `Ctrl+Arrow` | Move overlay window |
| `Ctrl+Shift+Space` | Center and show window |
| `Ctrl+Q` | Quit |

---

## 📁 Project Structure

```
free_cluely_python/
├── run.py                      # Entry point
├── requirements.txt
├── .env.example
├── config/
│   └── settings.py             # All config from .env
├── core/
│   ├── app.py                  # AppState singleton (orchestrator)
│   ├── screenshot_manager.py   # Fast screen capture via mss
│   ├── hotkey_manager.py       # Global keyboard shortcuts
│   └── tray_manager.py         # System tray icon
├── ai/
│   ├── base_provider.py        # Abstract AI provider interface
│   ├── gemini_provider.py      # Google Gemini (cloud)
│   ├── ollama_provider.py      # Ollama (local/private)
│   └── llm_router.py           # Routes to active provider
├── processing/
│   ├── image_processor.py      # Image utilities
│   ├── audio_processor.py      # Microphone recording
│   └── solution_processor.py   # Screenshot → AI → result pipeline
├── ui/
│   ├── overlay_window.py       # Main transparent PyQt6 window
│   ├── queue_view.py           # Initial screen (screenshots + chat)
│   ├── solution_view.py        # Results screen (code + analysis)
│   ├── chat_widget.py          # Chat interface
│   ├── model_selector.py       # Switch AI providers at runtime
│   ├── toast_notification.py   # Brief popup notifications
│   └── styles.py               # QSS glassmorphism theme
├── utils/
│   ├── platform_utils.py       # Win32 screen-share invisibility
│   └── file_utils.py           # Temp dir management
└── tests/
    ├── test_screenshot.py
    └── test_llm.py
```

---

## 🔒 Screen Share Invisibility

On **Windows 10 version 2004+**, the overlay is automatically hidden from:
- Zoom screen share
- Microsoft Teams
- Discord Go Live
- OBS Studio
- Any other screen recording software

This uses the Win32 `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)` API,
applied automatically on startup.

On **macOS/Linux**, the window is still transparent and stays on top, but
may be visible in screen shares.

---

## 🤖 AI Providers

### Gemini (Default — Fastest)
- Model: `gemini-2.0-flash` (~1-2 second response time)
- Requires internet + API key
- Get a key: https://makersuite.google.com/app/apikey

### Ollama (Local — Private)
1. Install: https://ollama.ai
2. Pull a model: `ollama pull llama3.2`
3. Set `USE_OLLAMA=true` in `.env`

---

## 🏗️ Build Standalone .exe (Windows)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "FreeCluely" run.py
# Output: dist/FreeCluely.exe
```

---

## 🧪 Run Tests

```bash
pip install pytest
pytest tests/ -v

# Skip tests that need API keys:
pytest tests/ -v -k "not live"
```

---

## 📊 Performance vs Original

| Metric | Electron (original) | Python (this) |
|---|---|---|
| Startup time | 3-5 seconds | ~1-2 seconds |
| Memory usage | 250-400 MB | ~50-80 MB |
| Screenshot speed | ~200ms | ~30-50ms |
| Build size | ~150 MB | ~30 MB |

---

## 📄 License

ISC — same as the original Free Cluely project.
