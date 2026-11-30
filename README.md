# MADINA AI

**Personal voice-first AI assistant for Windows.** Madina is designed for Uzbek voice interaction, a hybrid online/offline architecture, and permission-controlled computer automation.

## Product decisions
- Primary language: Uzbek (`uz`).
- Voice: Microsoft Uzbek neural female voice `uz-UZ-MadinaNeural` (requires internet; spoken text is sent to Microsoft for synthesis).
- Interaction: voice-first; planned wake phrase is **“Madina”**.
- Runtime: hybrid. Offline Uzbek speech recognition; online Microsoft neural Uzbek speech output; cloud AI only when configured and online.
- Platform: Windows first; Android integration later.

## Safety principles
- Microphone activity must be visible and controllable.
- The listener processes microphone audio locally while active; it does not save recordings or send audio online.
- Destructive actions, sending messages, purchases, credential access, and production deployments require explicit confirmation.
- Secrets belong in local environment variables or a local `.env` file, never in Git.
- Offline Uzbek speech recognition quality depends on the installed model; the project must report unavailable capabilities honestly rather than pretending they work.

## Development status
- [x] Initial project scaffold.
- [x] Uzbek neural speech output using Microsoft's `uz-UZ-MadinaNeural` voice.
- [x] Microphone input-device detection without recording.
- [x] Vosk-based offline microphone listening with a callback queue to reduce buffer overflows (Windows verification pending).
- [x] Basic voice replies and safe stop/salutation commands added.
- [x] Offline Word dictation: create a new DOCX, append recognized Uzbek phrases, and save locally.
- [ ] AI conversation and broader permission-controlled computer actions.

The Vosk listener processes microphone audio locally and does not save recordings or send audio online. Neural speech output requires internet and sends the text being spoken to Microsoft's service. Wake-word accuracy, microphone compatibility, and Uzbek recognition must still be verified on the user's Windows computer. The current local command set supports greeting, stopping, creating a new Word document, starting/stopping dictation, and saving. Dictated text is stored locally in Documents/MadinaAI_Hujjatlar. Word dictation requires Microsoft Word to be installed to open the document; the DOCX is still created and saved if Word cannot be launched.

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
