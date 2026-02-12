---
name: olaf-voice
description: Real-time voice call interface for AI assistants. Start a web server that enables natural voice conversations through browser - speak naturally, get instant voice responses with ambient background music. Uses OpenAI Whisper for STT, GPT for chat, and TTS for responses. Features VAD/PTT modes, waveform visualizer, running mode for hands-free use. Keywords - voice interface, voice chat, speech to text, text to speech, Whisper, TTS, voice call, voice assistant, real-time audio, microphone
license: MIT
metadata:
  author: Olafs-World
  version: "0.1.0"
---

# Olaf Voice

Real-time voice call interface for AI assistants — have natural voice conversations through a browser-based interface.

## Requirements

- Python 3.10+
- OpenAI API key (for Whisper STT, TTS, and GPT chat)
- Modern web browser with microphone support
- HTTPS or localhost (for microphone access)

## Quick Usage

### Basic Usage

```bash
# Set OpenAI API key
export OLAF_VOICE_OPENAI_API_KEY="sk-..."

# Start the server
olaf-voice

# Open browser to http://localhost:8765
```

Click the green call button and start talking!

### Custom Configuration

```bash
# Start with custom host/port
olaf-voice --host 0.0.0.0 --port 9000

# Use config file
olaf-voice --config /path/to/config.yaml

# Generate example config
olaf-voice --generate-config config.yaml

# Enable verbose logging
olaf-voice --verbose
```

## Key Commands

| Command | Description |
|---------|-------------|
| `olaf-voice` | Start the voice interface server |
| `olaf-voice --generate-config FILE` | Generate example YAML config |
| `olaf-voice --config FILE` | Run with YAML config file |
| `olaf-voice --verbose` | Enable verbose logging |

## Command Options

| Option | Description |
|--------|-------------|
| `--host TEXT` | Server host (default: 0.0.0.0) |
| `--port INT` | Server port (default: 8765) |
| `--config PATH` | YAML config file path |
| `--generate-config PATH` | Generate example config file |
| `--verbose` | Enable verbose logging |

## Environment Variables

```bash
# Server
export OLAF_VOICE_HOST="0.0.0.0"
export OLAF_VOICE_PORT="8765"

# OpenAI API
export OLAF_VOICE_OPENAI_API_KEY="sk-..."
export OLAF_VOICE_OPENAI_BASE_URL="https://api.openai.com/v1"

# Models
export OLAF_VOICE_WHISPER_MODEL="whisper-1"
export OLAF_VOICE_TTS_MODEL="tts-1"
export OLAF_VOICE_TTS_VOICE="alloy"  # alloy, echo, fable, onyx, nova, shimmer
export OLAF_VOICE_AI_MODEL="gpt-4o"

# Audio
export OLAF_VOICE_VAD_ENABLED="true"
export OLAF_VOICE_MUSIC_VOLUME="0.3"
```

## Features

- **Real-time voice interaction** — speak and hear responses instantly
- **Clean, dark UI** — minimal interface designed for voice-first interaction
- **Ambient background music** — lo-fi tones that auto-duck when speaking
- **Dual input modes** — Voice Activity Detection (VAD) or Push-to-Talk (PTT)
- **Running mode** — simplified UI with larger controls for hands-free use
- **Live waveform visualizer** — see who's speaking in real-time
- **OpenAI-compatible APIs** — works with OpenAI or compatible endpoints
- **Fully configurable** — customize voices, models, music, behavior

## How It Works

1. **Capture**: Browser captures microphone audio (WebM format)
2. **Send**: Audio sent via WebSocket as base64
3. **Transcribe**: Backend uses OpenAI Whisper API for speech-to-text
4. **Think**: Text sent to AI model (GPT-4, etc.) for response
5. **Synthesize**: Response converted to speech via TTS API
6. **Play**: Audio streamed back to browser and played

Background music is generated client-side using Web Audio API — auto-ducks when AI speaks.

## Browser Controls

- **Mute** 🎤 — Temporarily mute microphone
- **Music** 🎵 — Toggle background ambient music
- **VAD/PTT** 🎙️ — Switch between Voice Activity Detection and Push-to-Talk
  - VAD mode (default): Automatically detects when speaking
  - PTT mode: Hold SPACE to talk, release to send
- **Running** 🏃 — Toggle simplified UI for hands-free use
- **Volume slider** — Adjust output volume

### Keyboard Shortcuts

- **SPACE** — Push-to-talk (when in PTT mode)

## Configuration File Example

```yaml
# Server
host: 0.0.0.0
port: 8765

# API Keys
openai_api_key: sk-...
openai_base_url: null  # Use default, or set custom endpoint

# STT (Speech-to-Text)
whisper_model: whisper-1
whisper_language: null  # Auto-detect, or 'en', 'es', etc.

# TTS (Text-to-Speech)
tts_model: tts-1
tts_voice: alloy
tts_speed: 1.0

# AI Model
ai_model: gpt-4o
ai_system_prompt: "You are Olaf, a helpful AI assistant..."
ai_max_tokens: 500
ai_temperature: 0.7

# Audio
vad_enabled: true
vad_sensitivity: 0.5
music_volume: 0.3
music_duck_volume: 0.1
```

## TTS Voices

Available OpenAI TTS voices:
- **alloy** — Neutral, balanced
- **echo** — Male, clear
- **fable** — Warm, expressive
- **onyx** — Deep, authoritative
- **nova** — Energetic, bright
- **shimmer** — Soft, gentle

## Use Cases

- Enable voice interaction with AI assistants
- Hands-free AI conversations while driving or exercising
- Accessibility — voice interface for users who prefer speaking over typing
- Natural conversational AI experiences
- Phone-call-like AI interactions
- Voice-first prototypes and demos

## Tips

- Use `tts-1` model for faster responses (vs. `tts-1-hd`)
- Reduce `ai_max_tokens` for shorter, quicker responses
- VAD mode works best in quiet environments
- PTT mode useful in noisy environments or for precise control
- Running mode perfect for hands-free use (exercise, driving)
- Requires microphone permissions in browser
- Works best on Chrome/Edge (best Web Audio API support)
- Background music auto-generated with Web Audio API (no files needed)

## Troubleshooting

- **Microphone not working**: Check browser permissions (🎤 icon in address bar)
- **WebSocket fails**: Check firewall, verify port not in use
- **No audio playback**: Check volume slider, verify system volume
- **API errors**: Verify API key, check quota/billing
- **High latency**: Use `tts-1` model, reduce `ai_max_tokens`, use faster AI model
