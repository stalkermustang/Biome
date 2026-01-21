from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

try:
    from .rtx_sr_encoder_py import RtxSrEncoder as _RtxSrEncoder
    from .rtx_sr_encoder_py import StreamConfig as _StreamConfig
    from .rtx_sr_encoder_py import StreamInfo as _StreamInfo

    StreamConfig = _StreamConfig
    StreamInfo = _StreamInfo
    is_available = True

    class RtxSrEncoder:
        def __init__(self, config: StreamConfig) -> None:
            self._encoder = _RtxSrEncoder(config)

        def start(self) -> StreamInfo:
            return self._encoder.start()

        def submit_frame(self, frame) -> None:
            import torch

            if not isinstance(frame, torch.Tensor):
                raise TypeError("submit_frame expects a torch.Tensor")
            if not frame.is_cuda:
                raise ValueError("submit_frame expects a CUDA tensor")
            if frame.dim() != 3:
                raise ValueError("submit_frame expects HWC tensor")

            frame = frame.contiguous()
            height, width = frame.shape[:2]
            stride_bytes = frame.stride(0) * frame.element_size()
            self._encoder.submit_frame(int(frame.data_ptr()), int(width), int(height), int(stride_bytes))

        def reset(self) -> None:
            self._encoder.reset()
except Exception:  # pragma: no cover - depends on CUDA build artifacts

    @dataclass
    class StreamConfig:
        target_width: int = 1280
        target_height: int = 720
        transport: str = "webrtc"
        output_url: str = ""

    @dataclass
    class StreamInfo:
        transport: str
        url: Optional[str]
        codec: str
        width: int
        height: int

    class RtxSrEncoder:  # type: ignore[override]
        def __init__(self, config: StreamConfig) -> None:
            raise RuntimeError("rtx_sr_encoder_py extension is not built")

    is_available = False

__all__ = ["RtxSrEncoder", "StreamConfig", "StreamInfo", "is_available"]
