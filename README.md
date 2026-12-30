# Medical Voice Bot

Medical Voice Bot is an educational Gradio application that accepts a spoken
question and an optional image, transcribes the audio with ElevenLabs,
generates a health-information response with Groq, and reads the response
back with ElevenLabs text-to-speech.

> [!WARNING]
> This application is a demonstration, not a medical device or a substitute
> for a qualified healthcare professional. AI responses can be incomplete or
> incorrect. Do not use the app to diagnose a condition or make medical
> decisions. If symptoms may be life-threatening, contact local emergency
> services immediately.

## Features

- Microphone voice recording through the Gradio interface
- Optional image upload
- ElevenLabs speech-to-text transcription
- Groq text and vision model responses
- ElevenLabs text-to-speech playback
- Basic shared username/password sign-in
- Responsive interface and Docker support
- Separate local-only research scaffold using fictional data

## Technology

| Component | Technology |
| --- | --- |
| Interface | Gradio |
| Speech-to-text | ElevenLabs |
| Text and image response | Groq |
| Text-to-speech | ElevenLabs |
| Configuration | Python 3.11 and `.env` |
| Container | Docker |

## Project structure

| Path | Purpose |
| --- | --- |
| `front_app.py` | Creates the Gradio interface and coordinates the request flow |
| `settings.py` | Loads and validates environment variables |
| `voice_patient.py` | Transcribes recorded audio |
| `brain_doc.py` | Generates text or image-assisted health information |
| `voice_doctor.py` | Creates the spoken response |
| `research_prototype.py` | Runs the local-only, synthetic-data research scaffold |
| `app.css` | Application styling |
| `tests/` | Focused unit tests |
| `.env.example` | Template for required local configuration |
| `Dockerfile` | Container build instructions |

## Prerequisites

- Python 3.11 (64-bit)
- A [Groq API key](https://console.groq.com/)
- An [ElevenLabs API key](https://elevenlabs.io/) with speech-to-text and
  text-to-speech access
- FFmpeg
- PortAudio or the equivalent native audio library
- Git

Microphone access and audio support depend on the operating system and browser.

## Windows setup

From PowerShell:

```powershell
git clone https://github.com/nazisbano/medical-voice-bot.git
cd medical-voice-bot

py -3.11 -m venv venv311
.\venv311\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If FFmpeg is not on `PATH`, install it and restart the terminal. Confirm that
it is available:

```powershell
ffmpeg -version
```

## macOS and Linux setup

```bash
git clone https://github.com/nazisbano/medical-voice-bot.git
cd medical-voice-bot

python3.11 -m venv venv311
source venv311/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

Install FFmpeg using the platform package manager, for example:

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y ffmpeg portaudio19-dev

# macOS with Homebrew
brew install ffmpeg portaudio
```

## Configure environment variables

Edit `.env` and replace the example values:

```dotenv
GROQ_API_KEY=your_groq_api_key
ELEVEN_LABS_API_KEY=your_elevenlabs_api_key
APP_USERNAME=choose_a_username
APP_PASSWORD=choose_a_long_unique_password
GROQ_MODEL=qwen/qwen3.8-27b
APP_HOST=127.0.0.1
APP_PORT=7860
```

| Variable | Required | Description |
| --- | --- | --- |
| `GROQ_API_KEY` | Yes | Groq API credential |
| `ELEVEN_LABS_API_KEY` | Yes | ElevenLabs API credential |
| `APP_USERNAME` | Yes | Shared Gradio sign-in username |
| `APP_PASSWORD` | Yes | Shared Gradio sign-in password |
| `GROQ_MODEL` | No | Groq model; defaults to `qwen/qwen3.8-27b` |
| `APP_HOST` | No | Listen address; defaults to `0.0.0.0` |
| `APP_PORT` | No | Listen port; defaults to `7860` |

Keep `.env` private. It is excluded by Git and must never be committed or
placed into a Docker image.

## Run the application

Start the app from the project directory:

```bash
python front_app.py
```

Open the local URL printed in the terminal, such as
`http://127.0.0.1:7860`, and sign in with `APP_USERNAME` and `APP_PASSWORD`.

To stop the server, press `Ctrl+C`.

### Using the interface

1. Record a short, clear voice question and stop the recording.
2. Optionally upload an image.
3. Select **Get health information**.
4. Review the transcript, generated response, and spoken response.
5. Use **Clear** to remove the current inputs and outputs.

Avoid uploading identifiable or sensitive medical information without
appropriate authorization and privacy review.

## Run with Docker

Build and run the image from the project directory:

```bash
docker build -t medical-voice-bot .
docker run --rm -p 7860:7860 --env-file .env medical-voice-bot
```

Open `http://127.0.0.1:7860`.

Pass credentials at runtime with `--env-file`; do not write secrets into a
Dockerfile or image. The container runs as a non-root user.

For public deployment, use HTTPS through a trusted reverse proxy or hosting
platform, add rate limiting, and use a secret manager. The built-in
username/password gate is not a complete identity-management system.

## Research scaffold

The repository includes a separate local scaffold that uses only built-in
fictional examples:

```bash
python research_prototype.py
```

Open `http://127.0.0.1:7861`.

This scaffold does not accept patient data, call external AI providers,
calculate risk, or provide a clinical assessment. It is not approved for
clinical use. A qualified clinical and methods team must define the use case,
outcome, data, validation, ethics, privacy, and regulatory requirements before
developing a real system.

## Tests

Run the unit tests:

```bash
python -m unittest discover -s tests -v
```

The tests cover the synthetic research prototype and service configuration
without requiring live provider credentials.

## Privacy and safety

- The app sends recorded audio to ElevenLabs.
- It sends the resulting transcript and optional image to Groq.
- It sends the generated text back to ElevenLabs for speech synthesis.
- Provider processing, logs, backups, and retention are separate from this
  application's storage behavior.
- Gradio analytics and flagging are disabled.
- Temporary Gradio and synthesized audio files are cleaned up automatically
  according to the application configuration.
- This project does not make a HIPAA or other regulatory compliance claim.
- Obtain appropriate clinical, privacy, security, and legal review before
  processing real patient data.

## Troubleshooting

### Missing environment variables

Start with a complete copy of `.env.example`. The application reports missing
required variables before it starts.

### Missing FFmpeg

Install FFmpeg and confirm `ffmpeg -version` works in the same terminal used
to run the application.

### Microphone is unavailable

Allow browser microphone access, use HTTPS or localhost, and confirm that the
selected operating-system input device is working.

### API authentication errors

Verify that both API keys are valid and that the ElevenLabs and Groq accounts
have access to the required features. Never paste a real key into README text,
source code, screenshots, or Git commits.

### Browser disconnect messages

`ConnectionResetError: [WinError 10054]` or an h11 content-length warning can
occur when a browser closes or reloads while a file is being sent. If normal
requests continue to work, it is commonly a client disconnect.

## Screenshot

![Medical Voice Bot application](image.png)

## Contact

For questions or suggestions, contact
[nazis0207@gmail.com](mailto:nazis0207@gmail.com) or open an issue on GitHub.
