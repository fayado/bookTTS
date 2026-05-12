from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(prefix="/api", tags=["settings"])


class SettingsResponse(BaseModel):
    omnivoice_model_id: str
    omnivoice_device: str
    omnivoice_dtype: str
    tts_num_steps: int
    tts_guidance_scale: float
    tts_speed: float
    segment_target_chars: int
    segment_max_chars: int


class SettingsUpdatePayload(BaseModel):
    omnivoice_model_id: str | None = None
    omnivoice_device: str | None = None
    omnivoice_dtype: str | None = None
    tts_num_steps: int | None = None
    tts_guidance_scale: float | None = None
    tts_speed: float | None = None
    segment_target_chars: int | None = None
    segment_max_chars: int | None = None


@router.get("/settings", response_model=SettingsResponse)
def read_settings() -> SettingsResponse:
    s = get_settings()
    return SettingsResponse(
        omnivoice_model_id=s.omnivoice_model_id,
        omnivoice_device=s.omnivoice_device,
        omnivoice_dtype=s.omnivoice_dtype,
        tts_num_steps=s.tts_num_steps,
        tts_guidance_scale=s.tts_guidance_scale,
        tts_speed=s.tts_speed,
        segment_target_chars=s.segment_target_chars,
        segment_max_chars=s.segment_max_chars,
    )


@router.patch("/settings", response_model=SettingsResponse)
def update_settings(payload: SettingsUpdatePayload) -> SettingsResponse:
    import os

    env_map = {
        "omnivoice_model_id": "OMNIVOICE_MODEL_ID",
        "omnivoice_device": "OMNIVOICE_DEVICE",
        "omnivoice_dtype": "OMNIVOICE_DTYPE",
        "tts_num_steps": "TTS_NUM_STEPS",
        "tts_guidance_scale": "TTS_GUIDANCE_SCALE",
        "tts_speed": "TTS_SPEED",
        "segment_target_chars": "SEGMENT_TARGET_CHARS",
        "segment_max_chars": "SEGMENT_MAX_CHARS",
    }

    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        env_var = env_map.get(field)
        if env_var:
            os.environ[env_var] = str(value)

    get_settings.cache_clear()

    return read_settings()
