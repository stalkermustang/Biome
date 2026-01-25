# RTX SR Encoder Module

This module is a C++/CUDA implementation for on-GPU RGB → NV12 conversion, RTX Video SDK Super Resolution, and NVENC low-latency encoding. It is designed to accept a `torch::Tensor` on the GPU and output an encoded video stream suitable for WebRTC or MSE playback.

## Responsibilities

- Accept GPU-resident RGB frames from Torch.
- Convert RGB to NV12/YUV surfaces using CUDA kernels.
- Run RTX Video SDK Super Resolution for the target output resolution.
- Encode via NVENC (H.264/HEVC) with low latency settings.
- Expose a Python binding (via pybind11) for the FastAPI server.

## Build (placeholder)

```bash
mkdir -p build
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
```

The build expects CUDA, RTX Video SDK, NVENC headers, and pybind11 to be installed. Adjust `CMakeLists.txt` to point at your SDK locations.

## Python API (planned)

```python
from rtx_sr_encoder import RtxSrEncoder, StreamConfig

encoder = RtxSrEncoder(StreamConfig(
    target_width=1280,
    target_height=720,
    transport="webrtc",
    output_url="http://localhost:7987/stream.m3u8",
))
stream_info = encoder.start()
encoder.submit_frame(torch_frame_gpu)
```

`StreamInfo` returns `transport`, `url`, `codec`, and output dimensions.
