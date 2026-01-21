#include "rtx_sr_encoder/rtx_sr_encoder.h"

namespace rtx_sr_encoder {

RtxSrEncoder::RtxSrEncoder(const StreamConfig &config) : config_(config) {}

RtxSrEncoder::~RtxSrEncoder() = default;

StreamInfo RtxSrEncoder::Start() {
  StreamInfo info{};
  info.transport = config_.transport;
  info.url = config_.output_url;
  info.codec = "h264";
  info.width = config_.target_width;
  info.height = config_.target_height;
  return info;
}

void RtxSrEncoder::SubmitFrame(void *cuda_tensor_ptr, int width, int height, int stride_bytes) {
  (void)cuda_tensor_ptr;
  (void)width;
  (void)height;
  (void)stride_bytes;
  // TODO: Implement RGB -> NV12 conversion, RTX SR, and NVENC encode.
}

void RtxSrEncoder::Reset() {
  // TODO: Reset encoder state / GOP if needed.
}

}  // namespace rtx_sr_encoder
