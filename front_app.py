

import logging
import signal
import threading
from pathlib import Path
from types import FrameType

import gradio as gr
from brain_doc import ResponseGenerationError, generate_response
from settings import load_settings
from voice_doctor import SpeechSynthesisError, text_to_speech
from voice_patient import TranscriptionError, transcribe_audio

logger = logging.getLogger(__name__)
APP_CSS_PATH = Path(__file__).resolve().with_name("app.css")


def process_input(
    audio_filepath: str | None,
    image_filepath: str | None = None,
    progress: gr.Progress = gr.Progress(),
) -> tuple[str, str, str | None, str]:
    if not audio_filepath:
        return "", "", None, "Please record your voice before submitting."

    transcript = ""
    response = ""
    try:
        progress(0.1, desc="Transcribing your question")
        transcript = transcribe_audio(audio_filepath)
        progress(0.5, desc="Generating health information")
        response = generate_response(transcript, image_filepath)
        progress(0.85, desc="Creating spoken response")
        audio_response = text_to_speech(response)
    except (
        ValueError,
        TranscriptionError,
        ResponseGenerationError,
        SpeechSynthesisError,
    ) as error:
        logger.warning("Request could not be completed: %s", type(error).__name__)
        return transcript, response, None, f"**Request failed:** {error}"

    progress(1, desc="Complete")
    return transcript, response, audio_response, ""


def create_interface() -> gr.Blocks:
    with gr.Blocks(
        title="Medical Voice Assistant Demo",
        theme=gr.themes.Soft(
            primary_hue="teal",
            secondary_hue="blue",
            neutral_hue="slate",
        ),
        css_paths=str(APP_CSS_PATH),
        fill_width=True,
        delete_cache=(300, 3600),
        analytics_enabled=False,
    ) as demo:
        with gr.Column(elem_id="app-shell"):
            gr.HTML(
                """
                <header class="hero">
                    <div class="hero__copy">
                        <div class="hero__eyebrow">
                            <span class="hero__dot"></span>
                            VOICE · IMAGE · HEALTH INFORMATION
                        </div>
                        <h1>A clearer way to ask.</h1>
                        <p>
                            Share a short voice question and, if useful, an image.
                            Get a concise, spoken health-information response.
                        </p>
                    </div>
                    <div class="hero__badge">
                        <span class="hero__badge-icon">+</span>
                        <span>Educational<br><strong>demo</strong></span>
                    </div>
                </header>
                """
            )

            gr.HTML(
                """
                <aside class="privacy-banner">
                    <span class="privacy-banner__icon">i</span>
                    <div>
                        <strong>Important to know</strong>
                        <p>
                            This is not a medical diagnosis. Audio is sent to
                            ElevenLabs; transcripts and optional images are sent
                            to Groq. Avoid identifiable or sensitive health data.
                        </p>
                    </div>
                </aside>
                """
            )

            with gr.Row(elem_classes=["main-grid"]):
                with gr.Column(
                    scale=1,
                    min_width=320,
                    elem_classes=["panel", "input-panel"],
                ):
                    gr.HTML(
                        """
                        <div class="panel-heading">
                            <span class="step-number">01</span>
                            <div>
                                <h2>Tell us what's going on</h2>
                                <p>Speak naturally. Keep it brief and clear.</p>
                            </div>
                        </div>
                        """
                    )
                    audio_input = gr.Audio(
                        sources=["microphone"],
                        type="filepath",
                        max_length=90,
                        label="Voice question",
                        elem_id="voice-input",
                    )
                    image_input = gr.Image(
                        type="filepath",
                        format="jpeg",
                        sources=["upload"],
                        height=220,
                        show_download_button=False,
                        label="Add an image (optional)",
                        elem_id="image-input",
                    )
                    with gr.Row(elem_classes=["action-row"]):
                        clear_button = gr.Button(
                            value="Clear",
                            variant="secondary",
                            size="md",
                            elem_id="clear-button",
                        )
                        submit_button = gr.Button(
                            "Get health information",
                            variant="primary",
                            size="lg",
                            elem_id="submit-button",
                        )

                with gr.Column(
                    scale=1,
                    min_width=340,
                    elem_classes=["panel", "response-panel"],
                ):
                    gr.HTML(
                        """
                        <div class="panel-heading">
                            <span class="step-number step-number--soft">02</span>
                            <div>
                                <h2>Your response</h2>
                                <p>Review the transcript and generated information.</p>
                            </div>
                        </div>
                        """
                    )
                    status_output = gr.Markdown()
                    transcript_output = gr.Textbox(
                        label="Transcript",
                        lines=2,
                        interactive=False,
                        placeholder="Your recognized words will appear here.",
                        elem_id="transcript-output",
                    )
                    response_output = gr.Textbox(
                        label="Health information (not a diagnosis)",
                        lines=5,
                        interactive=False,
                        placeholder="Your response will appear here.",
                        elem_id="response-output",
                    )
                    audio_output = gr.Audio(
                        label="Spoken response",
                        type="filepath",
                        show_download_button=False,
                        elem_id="audio-output",
                    )
                    gr.HTML(
                        """
                        <div class="response-footnote">
                            <span class="response-footnote__dot"></span>
                            AI-generated information can be incomplete or incorrect.
                            Contact a qualified clinician for personal medical advice.
                        </div>
                        """
                    )

            gr.HTML(
                """
                <footer class="app-footer">
                    If you may be experiencing an emergency, contact your local
                    emergency services now.
                </footer>
                """
            )

        clear_button.click(
            fn=lambda: (None, None, None, None, None, None),
            inputs=[],
            outputs=[
                audio_input,
                image_input,
                transcript_output,
                response_output,
                audio_output,
                status_output,
            ],
            queue=False,
            api_name=False,
            show_api=False,
        )
        submit_button.click(
            fn=process_input,
            inputs=[audio_input, image_input],
            outputs=[
                transcript_output,
                response_output,
                audio_output,
                status_output,
            ],
            concurrency_limit=2,
            time_limit=180,
            show_progress="full",
            api_name=False,
            show_api=False,
        )

    return demo.queue(default_concurrency_limit=2, max_size=10)


iface = create_interface()


def main() -> None:
    settings = load_settings()
    shutdown_requested = threading.Event()
    previous_sigint_handler = signal.getsignal(signal.SIGINT)

    def request_shutdown(_signum: int, _frame: FrameType | None) -> None:
        shutdown_requested.set()

    signal.signal(signal.SIGINT, request_shutdown)
    server_started = False
    try:
        iface.launch(
            server_name=settings.app_host,
            server_port=settings.app_port,
            auth=(settings.app_username, settings.app_password),
            auth_message="Sign in with the credentials provided by the application owner.",
            share=False,
            debug=False,
            show_error=False,
            show_api=False,
            max_file_size="25mb",
            max_threads=4,
            prevent_thread_lock=True,
        )
        server_started = True
        logger.info("Server started. Press Ctrl+C once to stop it.")
        shutdown_requested.wait()
        logger.info("Shutdown requested; closing the Gradio server.")
    finally:
        try:
            if server_started:
                iface.close()
        finally:
            signal.signal(signal.SIGINT, previous_sigint_handler)


if __name__ == "__main__":
    main()

