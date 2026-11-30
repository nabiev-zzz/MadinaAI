# MADINA AI

**Personal voice-first AI assistant for Windows.** Madina is designed for Uzbek voice interaction, a hybrid online/offline architecture, and permission-controlled computer automation.

## Product decisions
- Primary language: Uzbek (`uz`).
- Voice: natural female-sounding Uzbek TTS where a suitable voice is installed/available.
- Interaction: voice-first; wake phrase is **“Madina”**.
- Runtime: hybrid. Local wake/listening and safe local commands where supported; cloud AI only when configured and online.
- Platform: Windows first; Android integration later.

## Safety principles
- Microphone activity must be visible and controllable.
- Destructive actions, sending messages, purchases, credential access, and production deployments require explicit confirmation.
- Secrets belong in local environment variables or a local `.env` file, never in Git.
- Offline Uzbek speech recognition quality depends on the installed model; the project must report unavailable capabilities honestly rather than pretending they work.

## Development status
This repository currently contains the initial project scaffold. Voice engines and computer-control capabilities will be added incrementally and tested on Windows.

## Quick start
Python 3.11+ is recommended.

```bash
python -m venv .venv
.venv\\Scripts\\activate
python -m pip install -r requirements.txt
python main.py
```

The first version starts in a safe setup/status mode until a supported speech engine and model are configured.

## Configuration
Copy `.env.example` to `.env` and fill in only the providers you choose. Never commit `.env`.
