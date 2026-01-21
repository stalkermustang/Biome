cmake_minimum_required(VERSION 3.24)
project(rtx_sr_encoder LANGUAGES CXX CUDA)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CUDA_STANDARD 17)

find_package(Python REQUIRED COMPONENTS Interpreter Development)
find_package(pybind11 REQUIRED)

add_library(rtx_sr_encoder_py MODULE
    src/pybind_module.cpp
    src/rtx_sr_encoder.cu
)

set_target_properties(rtx_sr_encoder_py PROPERTIES
    PREFIX ""
)

# TODO: Wire up RTX Video SDK + NVENC include/lib directories.
# target_include_directories(rtx_sr_encoder_py PRIVATE ${RTX_VIDEO_SDK_INCLUDE_DIRS})
# target_link_libraries(rtx_sr_encoder_py PRIVATE ${RTX_VIDEO_SDK_LIBRARIES})

# TODO: Wire up NVENC + CUDA runtime dependencies.
# target_link_libraries(rtx_sr_encoder_py PRIVATE CUDA::cudart)

# pybind11 target
target_link_libraries(rtx_sr_encoder_py PRIVATE pybind11::module)

target_include_directories(rtx_sr_encoder_py PRIVATE
   ${CMAKE_CURRENT_SOURCE_DIR}/include
)
