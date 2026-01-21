# RTX Video SDK Upscaling (Windows)

This project can optionally use NVIDIA RTX Video SDK (VSR) to upscale 360p frames on-GPU
before JPEG encoding. The upscaler is called from `server.py` via a small CUDA DLL wrapper
(`rtx_video_api_cuda.dll`).

## Requirements

- Windows 10/11
- NVIDIA RTX GPU with RTX Video Super Resolution support
- NVIDIA driver that supports RTX Video Super Resolution
- RTX Video SDK v1.1.0+ (CUDA support added in 1.1.0)
- CUDA Toolkit (for building the wrapper DLL)
- Visual Studio 2022 + CMake

## Build the CUDA wrapper DLL

The SDK does not ship a CUDA wrapper DLL, so you need to build one. A small CMake
project is provided in `tools/rtx_video_cuda`.

1) Set environment variables:

```powershell
$env:NV_RTX_VIDEO_SDK="C:\path\to\RTX_Video_SDK_v1.1.0"
$env:CUDA_PATH="C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.x"
```

2) Configure and build:

```powershell
cmake -S tools/rtx_video_cuda -B tools/rtx_video_cuda/build -G "Visual Studio 17 2022" -A x64
cmake --build tools/rtx_video_cuda/build --config Release
```

The DLL will be generated under:

```
tools/rtx_video_cuda/build/Release/rtx_video_api_cuda.dll
```

## Place runtime DLLs

Copy the following next to your `server.py` in the engine directory:

- `rtx_video_api_cuda.dll` (built above)
- `nvngx_vsr.dll` (from `RTX_Video_SDK_v1.1.0\bin\Windows\x64\rel`)
- (Optional) `nvngx_truehdr.dll` if you later enable TrueHDR

Recommended layout:

```
<engine_dir>\rtx_video\
  rtx_video_api_cuda.dll
  nvngx_vsr.dll
  nvngx_truehdr.dll
```

## Configure Biome

Open your `config.json` (Settings → open config file) and enable the upscaler:

```json
{
  "video": {
    "upscaler": {
      "enabled": true,
      "quality": 3,
      "scale": 2,
      "target_width": null,
      "target_height": null,
      "sdk_dir": "",
      "dll_path": ""
    }
  }
}
```

If you want to hard-pin DLL locations, set:

- `video.upscaler.sdk_dir` to the SDK root
- `video.upscaler.dll_path` to the full path of `rtx_video_api_cuda.dll`

You can also override via environment variables (if you run the server manually):

- `RTX_VIDEO_UPSCALE=1`
- `RTX_VIDEO_UPSCALE_QUALITY=3`
- `RTX_VIDEO_UPSCALE_SCALE=2`
- `RTX_VIDEO_UPSCALE_WIDTH=1280`
- `RTX_VIDEO_UPSCALE_HEIGHT=720`
- `RTX_VIDEO_SDK_DIR=...`
- `RTX_VIDEO_API_DLL=...`

## Notes

- The upscaler uses CUDA device pointers, so frames stay on GPU until JPEG encoding.
- Output resolution defaults to `input * scale` unless `target_width/height` are set.
- If RTX Video SDK is unavailable or fails, Biome falls back to the original frames.
