#pragma once

#include <cstdint>
#include <string>

namespace rtx_sr_encoder {

struct StreamConfig {
  int target_width = 1280;
  int target_height = 720;
  std::string transport;
  std::string output_url;
};

struct StreamInfo {
  std::string transport;
  std::string url;
  std::string codec;
  int width = 0;
  int height = 0;
};

class RtxSrEncoder {
 public:
  explicit RtxSrEncoder(const StreamConfig &config);
  ~RtxSrEncoder();

  StreamInfo Start();
  void SubmitFrame(void *cuda_tensor_ptr, int width, int height, int stride_bytes);
  void Reset();

 private:
  StreamConfig config_;
};

}  // namespace rtx_sr_encoder
