import ctypes
import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

import torch


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_path(name: str) -> Optional[str]:
    raw = os.getenv(name)
    if raw is None:
        return None
    raw = raw.strip()
    return raw or None


def _first_existing_path(paths) -> Optional[Path]:
    for candidate in paths:
        if not candidate:
            continue
        path = Path(candidate)
        if path.exists():
            return path
    return None


def _add_dll_dirs(paths, logger=None) -> None:
    if not hasattr(os, "add_dll_directory"):
        return
    for path in paths:
        if not path:
            continue
        p = Path(path)
        if not p.exists():
            continue
        try:
            os.add_dll_directory(str(p))
            if logger:
                logger.info(f"[UPSCALE] Added DLL directory: {p}")
        except OSError as exc:
            if logger:
                logger.warning(f"[UPSCALE] Failed to add DLL directory {p}: {exc}")


def _normalize_quality(value: int) -> int:
    if value < 0:
        return 0
    if value > 4:
        return 4
    return value


@dataclass
class UpscaleSettings:
    enabled: bool = False
    quality: int = 3
    scale: int = 2
    target_width: Optional[int] = None
    target_height: Optional[int] = None
    sdk_dir: Optional[str] = None
    dll_path: Optional[str] = None


class API_RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_uint32),
        ("top", ctypes.c_uint32),
        ("right", ctypes.c_uint32),
        ("bottom", ctypes.c_uint32),
    ]


class API_VSR_Setting(ctypes.Structure):
    _fields_ = [("QualityLevel", ctypes.c_uint32)]


class API_THDR_Setting(ctypes.Structure):
    _fields_ = [
        ("Contrast", ctypes.c_uint32),
        ("Saturation", ctypes.c_uint32),
        ("MiddleGray", ctypes.c_uint32),
        ("MaxLuminance", ctypes.c_uint32),
    ]


class RtxVideoUpscaler:
    def __init__(self, settings: UpscaleSettings, logger=None):
        self.settings = settings
        self.logger = logger
        self._lib = None
        self._input_size: Optional[Tuple[int, int]] = None
        self._output_size: Optional[Tuple[int, int]] = None
        self._argb_in = None
        self._argb_out = None
        self._rgb_out = None
        self._init_library()

    def _log(self, level: str, message: str) -> None:
        if not self.logger:
            return
        log_fn = getattr(self.logger, level, None)
        if callable(log_fn):
            log_fn(message)
        elif level in {"warning", "error"}:
            try:
                print(message)
            except Exception:
                pass

    def _init_library(self) -> None:
        if platform.system().lower() != "windows":
            raise RuntimeError("RTX Video upscaler requires Windows")
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is not available")

        base_dir = Path(__file__).resolve().parent

        sdk_dir = self.settings.sdk_dir or _env_path("RTX_VIDEO_SDK_DIR") or _env_path("NV_RTX_VIDEO_SDK")
        sdk_dir = Path(sdk_dir) if sdk_dir else None

        dll_candidate = self.settings.dll_path or _env_path("RTX_VIDEO_API_DLL")
        dll_path = _first_existing_path(
            [
                dll_candidate,
                base_dir / "rtx_video" / "rtx_video_api_cuda.dll",
                base_dir / "rtx_video_api_cuda.dll",
            ]
        )
        if dll_path is None:
            raise RuntimeError("rtx_video_api_cuda.dll not found (set RTX_VIDEO_API_DLL)")

        ngx_dirs = []
        if sdk_dir:
            ngx_dirs.append(sdk_dir / "bin" / "Windows" / "x64" / "rel")
        ngx_dirs.append(dll_path.parent)
        _add_dll_dirs(ngx_dirs, self.logger)

        self._lib = ctypes.CDLL(str(dll_path))
        self._log("info", f"[UPSCALE] Loaded RTX Video CUDA API: {dll_path}")

        self._lib.rtx_video_api_cuda_create.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_uint,
            ctypes.c_uint,
        ]
        self._lib.rtx_video_api_cuda_create.restype = ctypes.c_uint

        self._lib.rtx_video_api_cuda_evaluate_deviceptr.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            API_RECT,
            API_RECT,
            ctypes.POINTER(API_VSR_Setting),
            ctypes.POINTER(API_THDR_Setting),
        ]
        self._lib.rtx_video_api_cuda_evaluate_deviceptr.restype = ctypes.c_uint

        self._lib.rtx_video_api_cuda_shutdown.argtypes = []
        self._lib.rtx_video_api_cuda_shutdown.restype = None

        device_index = torch.cuda.current_device()
        stream_ptr = torch.cuda.current_stream().cuda_stream

        result = self._lib.rtx_video_api_cuda_create(
            ctypes.c_void_p(0),
            ctypes.c_void_p(stream_ptr),
            int(device_index),
            ctypes.c_uint(0),
            ctypes.c_uint(1),
        )
        if result == 0:
            raise RuntimeError("RTX Video CUDA API create failed (VSR unavailable?)")

        self.settings.quality = _normalize_quality(self.settings.quality)
        self._log(
            "info",
            f"[UPSCALE] RTX Video VSR initialized (quality={self.settings.quality}, scale={self.settings.scale})",
        )

    def _get_output_size(self, in_h: int, in_w: int) -> Tuple[int, int]:
        if self.settings.target_width and self.settings.target_height:
            return int(self.settings.target_height), int(self.settings.target_width)
        scale = max(int(self.settings.scale), 1)
        return in_h * scale, in_w * scale

    def _ensure_buffers(self, in_h: int, in_w: int) -> Tuple[int, int]:
        out_h, out_w = self._get_output_size(in_h, in_w)
        if self._input_size != (in_h, in_w):
            self._argb_in = torch.empty((in_h, in_w, 4), device="cuda", dtype=torch.uint8)
            self._argb_in[..., 0].fill_(255)
            self._input_size = (in_h, in_w)
        if self._output_size != (out_h, out_w):
            self._argb_out = torch.empty((out_h, out_w, 4), device="cuda", dtype=torch.uint8)
            self._rgb_out = torch.empty((out_h, out_w, 3), device="cuda", dtype=torch.uint8)
            self._output_size = (out_h, out_w)
        return out_h, out_w

    def upscale(self, frame: torch.Tensor) -> torch.Tensor:
        if frame is None:
            return frame
        if not isinstance(frame, torch.Tensor):
            raise TypeError("frame must be a torch.Tensor")

        if frame.device.type != "cuda":
            frame = frame.to(device="cuda")
        if frame.dtype != torch.uint8:
            frame = frame.clamp(0, 255).to(torch.uint8)
        if frame.dim() != 3 or frame.shape[-1] != 3:
            raise ValueError("frame must have shape HxWx3")

        frame = frame.contiguous()
        in_h, in_w = frame.shape[0], frame.shape[1]
        out_h, out_w = self._ensure_buffers(in_h, in_w)

        self._argb_in[..., 1:4].copy_(frame)

        rect_in = API_RECT(0, 0, in_w, in_h)
        rect_out = API_RECT(0, 0, out_w, out_h)
        vsr_settings = API_VSR_Setting(self.settings.quality)

        result = self._lib.rtx_video_api_cuda_evaluate_deviceptr(
            ctypes.c_void_p(self._argb_in.data_ptr()),
            ctypes.c_void_p(self._argb_out.data_ptr()),
            rect_in,
            rect_out,
            ctypes.byref(vsr_settings),
            None,
        )
        if result == 0:
            raise RuntimeError("RTX Video CUDA evaluate failed")

        self._rgb_out.copy_(self._argb_out[..., 1:4])
        torch.cuda.current_stream().synchronize()
        return self._rgb_out

    def shutdown(self) -> None:
        if self._lib is None:
            return
        try:
            self._lib.rtx_video_api_cuda_shutdown()
        except Exception as exc:
            self._log("warning", f"[UPSCALE] Shutdown error: {exc}")
        finally:
            self._lib = None


def create_upscaler_from_env(logger=None) -> Optional[RtxVideoUpscaler]:
    settings = UpscaleSettings(
        enabled=_env_flag("RTX_VIDEO_UPSCALE", False),
        quality=_env_int("RTX_VIDEO_UPSCALE_QUALITY", 3),
        scale=_env_int("RTX_VIDEO_UPSCALE_SCALE", 2),
        target_width=_env_int("RTX_VIDEO_UPSCALE_WIDTH", 0) or None,
        target_height=_env_int("RTX_VIDEO_UPSCALE_HEIGHT", 0) or None,
        sdk_dir=_env_path("RTX_VIDEO_SDK_DIR") or _env_path("NV_RTX_VIDEO_SDK"),
        dll_path=_env_path("RTX_VIDEO_API_DLL"),
    )

    if not settings.enabled:
        if logger:
            logger.info("[UPSCALE] RTX Video upscaler disabled (RTX_VIDEO_UPSCALE=0)")
        return None

    return RtxVideoUpscaler(settings, logger=logger)
