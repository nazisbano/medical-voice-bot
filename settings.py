import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    eleven_labs_api_key: str
    app_username: str
    app_password: str
    groq_model: str
    app_host: str
    app_port: int


def load_settings() -> Settings:
    load_dotenv(
        dotenv_path=Path(__file__).resolve().with_name(".env"),
        override=False,
    )

    required = {
        "GROQ_API_KEY": os.getenv("GROQ_API_KEY"),
        "ELEVEN_LABS_API_KEY": os.getenv("ELEVEN_LABS_API_KEY"),
        "APP_USERNAME": os.getenv("APP_USERNAME"),
        "APP_PASSWORD": os.getenv("APP_PASSWORD"),
    }
    missing = [
        name
        for name, value in required.items()
        if value is None or not value.strip()
    ]
    if missing:
        raise RuntimeError(
            "Missing required environment variables: " + ", ".join(missing)
        )

    port_value = os.getenv("APP_PORT", "7860")
    try:
        app_port = int(port_value)
    except ValueError as error:
        raise ValueError("APP_PORT must be an integer.") from error
    if not 1 <= app_port <= 65535:
        raise ValueError("APP_PORT must be between 1 and 65535.")

    return Settings(
        groq_api_key=os.environ["GROQ_API_KEY"].strip(),
        eleven_labs_api_key=os.environ["ELEVEN_LABS_API_KEY"].strip(),
        app_username=os.environ["APP_USERNAME"].strip(),
        app_password=os.environ["APP_PASSWORD"],
        groq_model=(os.getenv("GROQ_MODEL") or "").strip() or "qwen/qwen3.8-27b",
        app_host=(os.getenv("APP_HOST") or "").strip() or "0.0.0.0",
        app_port=app_port,
    )
