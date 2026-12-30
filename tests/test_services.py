import os
import signal
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from brain_doc import MAX_IMAGE_BYTES, generate_response
from front_app import main, process_input
from settings import Settings, load_settings
from voice_doctor import _remove_expired_audio, text_to_speech
from voice_patient import TranscriptionError, transcribe_audio


TEST_SETTINGS = Settings(
    groq_api_key="test-groq-key",
    eleven_labs_api_key="test-elevenlabs-key",
    app_username="test-user",
    app_password="test-password",
    groq_model="test-model",
    app_host="127.0.0.1",
    app_port=7860,
)


class InputProcessingTests(unittest.TestCase):
    def test_missing_audio_returns_a_status_instead_of_raising(self) -> None:
        with patch("front_app.transcribe_audio") as transcribe:
            result = process_input(None)

        self.assertEqual(
            result,
            ("", "", None, "Please record your voice before submitting."),
        )
        transcribe.assert_not_called()

    def test_service_error_is_returned_as_a_status(self) -> None:
        with (
            patch(
                "front_app.transcribe_audio",
                side_effect=TranscriptionError("The recording could not be transcribed."),
            ),
        ):
            result = process_input("recording.wav")

        self.assertEqual(
            result,
            (
                "",
                "",
                None,
                "**Request failed:** The recording could not be transcribed.",
            ),
        )

    def test_reports_progress_for_each_processing_stage(self) -> None:
        progress = Mock()
        with (
            patch("front_app.transcribe_audio", return_value="Question"),
            patch("front_app.generate_response", return_value="General information."),
            patch("front_app.text_to_speech", return_value="response.mp3"),
        ):
            result = process_input("recording.wav", progress=progress)

        self.assertEqual(
            result,
            ("Question", "General information.", "response.mp3", ""),
        )
        self.assertEqual(
            [call.kwargs["desc"] for call in progress.call_args_list],
            [
                "Transcribing your question",
                "Generating health information",
                "Creating spoken response",
                "Complete",
            ],
        )


class ShutdownTests(unittest.TestCase):
    def test_ctrl_c_requests_server_close_without_raising(self) -> None:
        def launch_and_request_shutdown(**kwargs: object) -> None:
            self.assertTrue(kwargs["prevent_thread_lock"])
            signal.raise_signal(signal.SIGINT)

        with (
            patch("front_app.load_settings", return_value=TEST_SETTINGS),
            patch(
                "front_app.iface.launch",
                side_effect=launch_and_request_shutdown,
            ),
            patch("front_app.iface.close") as close,
        ):
            main()

        close.assert_called_once_with()


class SettingsTests(unittest.TestCase):
    def test_requires_authentication_credentials(self) -> None:
        environment = {
            "GROQ_API_KEY": "test-groq-key",
            "ELEVEN_LABS_API_KEY": "test-elevenlabs-key",
        }
        with (
            patch("settings.load_dotenv"),
            patch.dict(os.environ, environment, clear=True),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "APP_USERNAME, APP_PASSWORD",
            ):
                load_settings()


class TranscriptionTests(unittest.TestCase):
    def test_transcribes_audio_using_elevenlabs(self) -> None:
        response = SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"text": "My throat hurts."},
        )
        with tempfile.TemporaryDirectory() as directory:
            audio_path = Path(directory) / "recording.wav"
            audio_path.write_bytes(b"audio")
            with (
                patch("voice_patient.load_settings", return_value=TEST_SETTINGS),
                patch("voice_patient.requests.post", return_value=response) as post,
            ):
                transcript = transcribe_audio(audio_path)

        self.assertEqual(transcript, "My throat hurts.")
        self.assertEqual(
            post.call_args.kwargs["headers"]["xi-api-key"],
            TEST_SETTINGS.eleven_labs_api_key,
        )
        self.assertEqual(
            post.call_args.kwargs["data"]["model_id"],
            "scribe_v2_medical",
        )

    def test_rejects_empty_recording_before_request(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            audio_path = Path(directory) / "empty.wav"
            audio_path.write_bytes(b"")
            with patch("voice_patient.requests.post") as post:
                with self.assertRaisesRegex(ValueError, "recording is empty"):
                    transcribe_audio(audio_path, TEST_SETTINGS)

        post.assert_not_called()

    def test_reports_empty_transcription(self) -> None:
        response = SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"text": "  "},
        )
        with tempfile.TemporaryDirectory() as directory:
            audio_path = Path(directory) / "recording.wav"
            audio_path.write_bytes(b"audio")
            with patch("voice_patient.requests.post", return_value=response):
                with self.assertRaises(TranscriptionError):
                    transcribe_audio(audio_path, TEST_SETTINGS)


class ResponseTests(unittest.TestCase):
    def test_sends_medical_safety_instructions_to_model(self) -> None:
        completion = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="Please contact a clinician.")
                )
            ]
        )
        with patch("brain_doc.Groq") as groq_client:
            groq_client.return_value.chat.completions.create.return_value = completion
            generate_response("I have chest pain.", settings=TEST_SETTINGS)

        messages = (
            groq_client.return_value.chat.completions.create.call_args.kwargs[
                "messages"
            ]
        )
        system_prompt = messages[0]["content"]
        self.assertIn("Do not diagnose", system_prompt)
        self.assertIn("Do not recommend starting, stopping", system_prompt)
        self.assertIn("trouble breathing, chest pain", system_prompt)
        self.assertIn("do not suggest waiting for an app response", system_prompt)

    def test_generates_text_response_with_configured_model(self) -> None:
        completion = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="Please consult a clinician.")
                )
            ]
        )
        with patch("brain_doc.Groq") as groq_client:
            groq_client.return_value.chat.completions.create.return_value = completion
            answer = generate_response("My throat hurts.", settings=TEST_SETTINGS)

        self.assertEqual(answer, "Please consult a clinician.")
        self.assertEqual(
            groq_client.return_value.chat.completions.create.call_args.kwargs["model"],
            TEST_SETTINGS.groq_model,
        )

    def test_includes_optional_image_in_groq_request(self) -> None:
        completion = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="Please consult a clinician."
                    )
                )
            ]
        )
        with tempfile.TemporaryDirectory() as directory:
            image_path = Path(directory) / "photo.jpg"
            image_path.write_bytes(b"sample image")
            with patch("brain_doc.Groq") as groq_client:
                groq_client.return_value.chat.completions.create.return_value = completion
                generate_response("Check this image.", image_path, TEST_SETTINGS)

        user_content = (
            groq_client.return_value.chat.completions.create.call_args.kwargs[
                "messages"
            ][1]["content"]
        )
        self.assertEqual(
            user_content[1]["image_url"]["url"],
            "data:image/jpeg;base64,c2FtcGxlIGltYWdl",
        )

    def test_rejects_oversized_image(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            image_path = Path(directory) / "large.jpg"
            image_path.write_bytes(b"x" * (MAX_IMAGE_BYTES + 1))

            with patch("brain_doc.Groq") as groq_client:
                with self.assertRaisesRegex(ValueError, "no larger than 10 MB"):
                    generate_response("Check this image.", image_path, TEST_SETTINGS)

        groq_client.assert_not_called()


class SpeechSynthesisTests(unittest.TestCase):
    def test_removes_only_audio_older_than_retention_window(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            stale_audio = Path(directory) / "stale.mp3"
            recent_audio = Path(directory) / "recent.mp3"
            stale_audio.write_bytes(b"old")
            recent_audio.write_bytes(b"new")
            os.utime(stale_audio, (time.time() - 3601, time.time() - 3601))

            with patch(
                "voice_doctor._AUDIO_DIRECTORY",
                SimpleNamespace(name=directory),
            ):
                _remove_expired_audio()

            self.assertFalse(stale_audio.exists())
            self.assertTrue(recent_audio.exists())

    def test_creates_a_unique_temporary_output(self) -> None:
        with (
            patch("voice_doctor.load_settings", return_value=TEST_SETTINGS),
            patch("voice_doctor.ElevenLabs") as elevenlabs_client,
            patch(
                "voice_doctor.save",
                side_effect=lambda _audio, path: Path(path).write_bytes(b"mp3"),
            ),
        ):
            first_path = Path(text_to_speech("First answer."))
            second_path = Path(text_to_speech("Second answer."))

        try:
            self.assertNotEqual(first_path, second_path)
            self.assertTrue(first_path.is_file())
            self.assertTrue(second_path.is_file())
            elevenlabs_client.assert_called_with(
                api_key=TEST_SETTINGS.eleven_labs_api_key
            )
        finally:
            first_path.unlink(missing_ok=True)
            second_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
