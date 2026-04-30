from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable
from typing import Any

import numpy as np
import soundfile as sf

from app.core.config import Settings, get_settings


@dataclass(slots=True)
class TTSResult:
    """TTS 合成结果的数据类，封装音频文件的元信息。"""

    sample_rate: int  # 采样率（Hz），例如 24000
    duration_seconds: float  # 音频总时长（秒）
    output_path: Path  # 输出音频文件的路径


class OmniVoiceAdapter:
    """
    OmniVoice TTS 模型的适配器。

    职责：
    - 管理 OmniVoice 模型的懒加载（首次调用时才加载，避免启动时占用显存）
    - 提供单段文本合成（synthesize_text_to_array）和多段落合成到文件（synthesize_segments_to_file）
    - 处理音频格式转换（PyTorch Tensor -> numpy 数组）
    """

    # OmniVoice 模型的固定采样率，所有生成音频均为此值
    SAMPLE_RATE = 24000

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        # 延迟加载的模型实例，初始为 None，首次调用 ensure_model_loaded() 时才初始化
        self._model: Any | None = None
        # 延迟导入的 torch 模块引用，避免在不需要时引入重量级依赖
        self._torch: Any | None = None

    def ensure_model_loaded(self) -> Any:
        """
        懒加载 OmniVoice 模型。

        如果模型尚未加载，则：
        1. 动态导入 torch 和 omnivoice（避免未安装时导致模块级别导入失败）
        2. 根据配置解析 PyTorch 数据类型（float16/bfloat16/float32）
        3. 从预训练权重加载模型到指定设备

        Returns:
            已加载的 OmniVoice 模型实例
        """
        if self._model is not None:
            return self._model

        try:
            import torch  # type: ignore
            from omnivoice import OmniVoice  # type: ignore
        except ImportError as exc:
            raise RuntimeError("omnivoice is not installed") from exc

        self._torch = torch
        dtype = self._resolve_torch_dtype(self.settings.omnivoice_dtype)

        # 从 HuggingFace 预训练权重加载模型
        # device_map: 指定模型加载到的设备（如 "cuda:0"、"cpu"）
        # dtype: 模型推理时使用的数值精度
        self._model = OmniVoice.from_pretrained(
            self.settings.omnivoice_model_id,
            device_map=self.settings.omnivoice_device,
            dtype=dtype,
        )
        return self._model

    def synthesize_text_to_array(
        self,
        text: str,
        voice_mode: str = "auto",
        ref_audio: str | None = None,
        ref_text: str = "",
        instruct: str = "",
    ) -> tuple[np.ndarray, int]:
        """
        将单段文本合成为音频数组（内存中的波形数据）。

        Args:
            text: 要合成的文本内容
            voice_mode: 语音模式，支持三种：
                - "auto": 自动选择默认语音（无需额外参数）
                - "clone": 声音克隆模式，需要提供参考音频 ref_audio
                - "design": 语音设计模式，需要提供语音描述 instruct
            ref_audio: 声音克隆模式下的参考音频文件路径
            ref_text: 参考音频对应的文本（帮助模型更好地克隆语音特征）
            instruct: 语音设计模式下的自然语言描述（如"温柔的女声"）

        Returns:
            (waveform, sample_rate) 元组：
            - waveform: float32 numpy 一维数组，音频波形数据
            - sample_rate: 采样率（固定 24000）
        """
        model = self.ensure_model_loaded()
        clean_text = text.strip()
        if not clean_text:
            raise ValueError("Text is empty")

        kwargs: dict[str, Any] = {
            "text": clean_text,
        }

        # 根据语音模式添加不同的生成参数
        if voice_mode == "clone" and ref_audio:
            # 声音克隆：传入参考音频和可选的参考文本
            kwargs["ref_audio"] = ref_audio
            if ref_text:
                kwargs["ref_text"] = ref_text
        elif voice_mode == "design" and instruct:
            # 语音设计：传入自然语言指令描述目标语音特征
            kwargs["instruct"] = instruct
        # voice_mode == "auto": 不需要额外参数，使用模型默认语音

        audio_list = model.generate(**kwargs)
        # 将模型返回的音频数据统一转换为 numpy 数组
        waveform = self._coerce_audio(audio_list)
        return waveform, self.SAMPLE_RATE

    def synthesize_segments_to_file(
        self,
        segments: list[str],
        output_path: str | Path,
        voice_mode: str = "auto",
        ref_audio: str | None = None,
        ref_text: str = "",
        instruct: str = "",
        pause_ms: int = 250,
        on_segment_done: Callable[[int, int], None] | None = None,
    ) -> TTSResult:
        """
        将多段文本逐段合成为音频，并拼接写入单个文件。

        适用场景：将一本书的多个段落/章节合成为一整个音频文件，
        段落之间插入静音间隔以获得自然的朗读效果。

        Args:
            segments: 文本段落列表，每段独立合成后按顺序拼接
            output_path: 输出音频文件路径（支持 str 或 Path）
            voice_mode: 语音模式（同 synthesize_text_to_array）
            ref_audio: 声音克隆模式下的参考音频路径
            ref_text: 参考音频对应的文本
            instruct: 语音设计模式下的描述
            pause_ms: 段落之间的静音间隔（毫秒），默认 250ms
            on_segment_done: 回调函数，每完成一段时调用 (已完成数, 总数)，
                             用于向前端报告合成进度

        Returns:
            TTSResult 对象，包含采样率、总时长和输出文件路径
        """
        if not segments:
            raise ValueError("No text segments provided")

        rendered: list[np.ndarray] = []
        for idx, segment in enumerate(segments):
            # 逐段合成音频
            audio, _ = self.synthesize_text_to_array(
                segment,
                voice_mode=voice_mode,
                ref_audio=ref_audio,
                ref_text=ref_text,
                instruct=instruct,
            )
            # 确保音频数据为 float32 类型，便于后续拼接
            rendered.append(audio.astype(np.float32))

            # 在段落之间插入静音间隔（最后一段之后也会插入，下面会裁掉）
            if pause_ms > 0:
                pause = np.zeros(int(self.SAMPLE_RATE * pause_ms / 1000), dtype=np.float32)
                rendered.append(pause)

            # 通知调用方当前段落已完成，用于进度反馈
            if on_segment_done is not None:
                on_segment_done(idx + 1, len(segments))

        # 拼接所有音频片段，去掉末尾多余的静音间隔
        # 如果有静音间隔，去掉最后一个静音段（末尾不需要留白）
        merged = np.concatenate(rendered[:-1] if pause_ms > 0 else rendered)

        # 确保输出目录存在，然后写入音频文件
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(output), merged, self.SAMPLE_RATE)

        # 计算音频总时长 = 总采样点数 / 采样率
        duration = float(len(merged) / self.SAMPLE_RATE)
        return TTSResult(sample_rate=self.SAMPLE_RATE, duration_seconds=duration, output_path=output)

    def _require_torch(self) -> Any:
        """
        确保 torch 已导入并返回 torch 模块引用。

        如果 torch 尚未导入，会先触发模型加载（因为模型加载时会导入 torch）。
        若加载后仍为 None，说明 PyTorch 未安装，抛出异常。
        """
        if self._torch is None:
            self.ensure_model_loaded()
        if self._torch is None:
            raise RuntimeError("PyTorch is unavailable")
        return self._torch

    def _resolve_torch_dtype(self, dtype_name: str) -> Any:
        """
        将字符串形式的数据类型名称解析为 PyTorch 的 dtype 对象。

        支持多种常见写法：
        - float16 / fp16 / half -> torch.float16（半精度，显存占用最小，适合 GPU 推理）
        - bfloat16 / bf16 -> torch.bfloat16（Brain 浮点，训练稳定性优于 float16）
        - float32 / fp32 -> torch.float32（单精度，精度最高但显存占用最大）

        Args:
            dtype_name: 数据类型名称字符串（不区分大小写）

        Returns:
            对应的 torch.dtype 对象
        """
        torch = self._require_torch()
        normalized = dtype_name.strip().lower()
        mapping = {
            "float16": torch.float16,
            "fp16": torch.float16,
            "half": torch.float16,
            "bfloat16": torch.bfloat16,
            "bf16": torch.bfloat16,
            "float32": torch.float32,
            "fp32": torch.float32,
        }
        if normalized not in mapping:
            raise RuntimeError(f"Unsupported OMNIVOICE_DTYPE: {dtype_name}")
        return mapping[normalized]

    @staticmethod
    def _coerce_audio(audio_list: Any) -> np.ndarray:
        """
        将模型返回的音频数据统一转换为 numpy float32 一维数组。

        OmniVoice 模型的 generate() 返回值格式不固定，可能是：
        - numpy 数组
        - Python 列表（可能包含多个音频片段，取第一个）
        - PyTorch Tensor（需要 detach -> cpu -> numpy）

        本方法处理所有情况，确保输出为一维 float32 numpy 数组。

        Args:
            audio_list: 模型返回的原始音频数据（类型不确定）

        Returns:
            一维 float32 numpy 数组，表示音频波形
        """
        if isinstance(audio_list, np.ndarray):
            waveform = audio_list
        elif isinstance(audio_list, list):
            if not audio_list:
                raise RuntimeError("OmniVoice returned empty audio list")
            # 取列表中第一个音频片段
            waveform = audio_list[0]
        else:
            waveform = audio_list

        # 如果是 PyTorch Tensor，先 detach（断开计算图）再移到 CPU 转为 numpy
        if hasattr(waveform, "detach"):
            waveform = waveform.detach().cpu().numpy()

        # 统一转为 float32 并压缩多余维度（如 [1, N] -> [N]）
        waveform = np.asarray(waveform, dtype=np.float32).squeeze()
        # 确保最终输出为一维数组
        if waveform.ndim != 1:
            waveform = waveform.reshape(-1)
        return waveform
