from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


# 项目根目录（backend/app/core/config.py 的上三级）
BASE_DIR = Path(__file__).resolve().parents[3]
# 数据存储默认根目录：项目根目录下的 data/
DEFAULT_DATA_ROOT = BASE_DIR / "data"
# OmniVoice 模型默认本地路径（可通过环境变量覆盖）
DEFAULT_MODEL_DIR = Path("E:/models/OmniVoice")


class Settings(BaseSettings):
    """
    应用配置类，使用 pydantic-settings 管理。

    配置项通过以下方式加载（优先级从高到低）：
    1. 环境变量
    2. .env 文件
    3. 类中定义的默认值

    每个字段的 alias 对应环境变量名（大写），如 DATA_ROOT、OMNIVOICE_DEVICE 等。
    """
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "BookTTS_XM"
    # 数据存储根目录（SQLite 数据库、书籍文件、音频文件等）
    data_root: Path = Field(default=DEFAULT_DATA_ROOT, alias="DATA_ROOT")
    # SQLite 数据库连接 URL
    database_url: str = Field(default=f"sqlite:///{(DEFAULT_DATA_ROOT / 'app.db').as_posix()}", alias="DATABASE_URL")

    # OmniVoice TTS 模型配置
    omnivoice_model_id: str = Field(default=str(DEFAULT_MODEL_DIR), alias="OMNIVOICE_MODEL_ID")
    omnivoice_device: str = Field(default="cuda:0", alias="OMNIVOICE_DEVICE")
    omnivoice_dtype: str = Field(default="float16", alias="OMNIVOICE_DTYPE")

    # TTS 推理参数
    tts_num_steps: int = Field(default=32, alias="TTS_NUM_STEPS")  # 推理步数，越大质量越高但越慢
    tts_guidance_scale: float = Field(default=2.0, alias="TTS_GUIDANCE_SCALE")  # 引导强度
    tts_speed: float = Field(default=1.0, alias="TTS_SPEED")  # 语速倍率（1.0 为正常）

    # 上传和 Worker 配置
    upload_max_megabytes: int = Field(default=256, alias="UPLOAD_MAX_MEGABYTES")
    worker_poll_seconds: float = Field(default=2.0, alias="WORKER_POLL_SECONDS")
    # TTS 文本分段参数：目标字数和最大字数
    segment_target_chars: int = Field(default=140, alias="SEGMENT_TARGET_CHARS")
    segment_max_chars: int = Field(default=220, alias="SEGMENT_MAX_CHARS")

    @computed_field
    @property
    def templates_dir(self) -> Path:
        """Jinja2 模板目录路径。"""
        return BASE_DIR / "backend" / "app" / "templates"

    @computed_field
    @property
    def static_dir(self) -> Path:
        """静态文件目录路径（CSS、JS）。"""
        return BASE_DIR / "backend" / "app" / "static"

    def ensure_directories(self) -> None:
        """确保数据目录结构存在。"""
        self.data_root.mkdir(parents=True, exist_ok=True)
        (self.data_root / "books").mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    获取全局配置实例（单例模式）。

    使用 @lru_cache 确保整个应用只创建一个 Settings 实例。
    测试中 monkeypatch 环境变量后需要调用 get_settings.cache_clear() 清除缓存。
    """
    settings = Settings()
    settings.ensure_directories()
    return settings
