# MADINA AI

**Personal voice-first AI assistant for Windows.** Madina is designed for Uzbek voice interaction, a hybrid online/offline architecture, and permission-controlled computer automation.

## Product decisions
- Primary language: Uzbek (`uz`).
- Voice: prefers a likely female-sounding installed Windows system voice; falls back to the default voice if none is identifiable.
- Interaction: voice-first; planned wake phrase is **“Madina”**.
- Runtime: hybrid. Local speech output and safe local checks; cloud AI only when configured and online.
- Platform: Windows first; Android integration later.

## Safety principles
- Microphone activity must be visible and controllable.
- The listener processes microphone audio locally while active; it does not save recordings or send audio online.
- Destructive actions, sending messages, purchases, credential access, and production deployments require explicit confirmation.
- Secrets belong in local environment variables or a local `.env` file, never in Git.
- Offline Uzbek speech recognition quality depends on the installed model; the project must report unavailable capabilities honestly rather than pretending they work.

## Development status
- [x] Initial project scaffold.
- [x] Local text-to-speech integration through the installed Windows system voice.
- [x] Microphone input-device detection without recording.
- [x] Vosk-based offline microphone listening and wake-word detection added (Windows verification pending).
- [x] Basic voice replies and safe stop/salutation commands added.
- [ ] AI conversation and permission-controlled computer actions.

The Vosk listener now processes microphone audio locally and does not save recordings or send audio online. Wake-word accuracy, microphone compatibility, and Uzbek recognition must still be verified on the user's Windows computer. The current command set is intentionally limited to greeting and stopping; arbitrary computer actions are not enabled.

## Quick start
Python 3.11+ is recommended.

```bash
python -m venv .venv
.venv\\Scripts\\activate
python -m pip install -r requirements.txt
python main.py
```

## Configuration
Copy `.env.example` to `.env`. Never commit `.env` or place API keys in source code.
