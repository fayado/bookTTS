from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]
DEFAULT_DATA_ROOT = BASE_DIR / "data"
DEFAULT_MODEL_DIR = Path("E:/models/OmniVoice")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "BookTTS_XM"
    data_root: Path = Field(default=DEFAULT_DATA_ROOT, alias="DATA_ROOT")
    database_url: str = Field(default=f"sqlite:///{(DEFAULT_DATA_ROOT / 'app.db').as_posix()}", alias="DATABASE_URL")

    omnivoice_model_id: str = Field(default=str(DEFAULT_MODEL_DIR), alias="OMNIVOICE_MODEL_ID")
    omnivoice_device: str = Field(default="cuda:0", alias="OMNIVOICE_DEVICE")
    omnivoice_dtype: str = Field(default="float16", alias="OMNIVOICE_DTYPE")

    tts_num_steps: int = Field(default=32, alias="TTS_NUM_STEPS")
    tts_guidance_scale: float = Field(default=2.0, alias="TTS_GUIDANCE_SCALE")
    tts_speed: float = Field(default=1.0, alias="TTS_SPEED")

    upload_max_megabytes: int = Field(default=256, alias="UPLOAD_MAX_MEGABYTES")
    worker_poll_seconds: float = Field(default=2.0, alias="WORKER_POLL_SECONDS")
    segment_target_chars: int = Field(default=140, alias="SEGMENT_TARGET_CHARS")
    segment_max_chars: int = Field(default=220, alias="SEGMENT_MAX_CHARS")

    @computed_field
    @property
    def templates_dir(self) -> Path:
        return BASE_DIR / "backend" / "app" / "templates"

    @computed_field
    @property
    def static_dir(self) -> Path:
        return BASE_DIR / "backend" / "app" / "static"

    def ensure_directories(self) -> None:
        self.data_root.mkdir(parents=True, exist_ok=True)
        (self.data_root / "books").mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
