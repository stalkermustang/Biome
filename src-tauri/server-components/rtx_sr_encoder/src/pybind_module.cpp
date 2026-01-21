#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "rtx_sr_encoder/rtx_sr_encoder.h"

namespace py = pybind11;
using rtx_sr_encoder::RtxSrEncoder;
using rtx_sr_encoder::StreamConfig;
using rtx_sr_encoder::StreamInfo;

PYBIND11_MODULE(rtx_sr_encoder_py, m) {
  py::class_<StreamConfig>(m, "StreamConfig")
      .def(py::init<>())
      .def_readwrite("target_width", &StreamConfig::target_width)
      .def_readwrite("target_height", &StreamConfig::target_height)
      .def_readwrite("transport", &StreamConfig::transport)
      .def_readwrite("output_url", &StreamConfig::output_url);

  py::class_<StreamInfo>(m, "StreamInfo")
      .def_readwrite("transport", &StreamInfo::transport)
      .def_readwrite("url", &StreamInfo::url)
      .def_readwrite("codec", &StreamInfo::codec)
      .def_readwrite("width", &StreamInfo::width)
      .def_readwrite("height", &StreamInfo::height);

  py::class_<RtxSrEncoder>(m, "RtxSrEncoder")
      .def(py::init<const StreamConfig &>())
      .def("start", &RtxSrEncoder::Start)
      .def("submit_frame",
           [](RtxSrEncoder &encoder, uintptr_t tensor_ptr, int width, int height, int stride_bytes) {
             encoder.SubmitFrame(reinterpret_cast<void *>(tensor_ptr), width, height, stride_bytes);
           })
      .def("reset", &RtxSrEncoder::Reset);
}
