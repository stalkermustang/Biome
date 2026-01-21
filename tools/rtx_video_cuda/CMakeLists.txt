cmake_minimum_required(VERSION 3.22)

project(rtx_video_api_cuda LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

if(NOT DEFINED ENV{NV_RTX_VIDEO_SDK})
  message(FATAL_ERROR "Set NV_RTX_VIDEO_SDK to your RTX_Video_SDK_v1.1.0 folder.")
endif()

set(RTX_VIDEO_SDK "$ENV{NV_RTX_VIDEO_SDK}")

set(RTX_VIDEO_API_SRC
  "${RTX_VIDEO_SDK}/samples/RTX_Video_API/rtx_video_api_cuda_impl.cpp"
)

add_library(rtx_video_api_cuda SHARED ${RTX_VIDEO_API_SRC})

target_include_directories(rtx_video_api_cuda PRIVATE
  "${RTX_VIDEO_SDK}/include"
  "${RTX_VIDEO_SDK}/samples/RTX_Video_API"
)

find_path(CUDA_INCLUDE_DIR cuda.h
  PATHS ENV CUDA_PATH
  PATH_SUFFIXES include
)
find_library(CUDA_LIB cuda
  PATHS ENV CUDA_PATH
  PATH_SUFFIXES lib/x64
)
find_library(CUDART_LIB cudart
  PATHS ENV CUDA_PATH
  PATH_SUFFIXES lib/x64
)

if(NOT CUDA_INCLUDE_DIR OR NOT CUDA_LIB OR NOT CUDART_LIB)
  message(FATAL_ERROR "CUDA toolkit not found. Set CUDA_PATH to your CUDA install.")
endif()

target_include_directories(rtx_video_api_cuda PRIVATE "${CUDA_INCLUDE_DIR}")
target_link_libraries(rtx_video_api_cuda PRIVATE "${CUDA_LIB}" "${CUDART_LIB}")

set(NGX_LIB_DIR "${RTX_VIDEO_SDK}/lib/Windows/x64")
if(CMAKE_BUILD_TYPE STREQUAL "Debug")
  set(NGX_LIB "${NGX_LIB_DIR}/nvsdk_ngx_s_dbg.lib")
else()
  set(NGX_LIB "${NGX_LIB_DIR}/nvsdk_ngx_s.lib")
endif()

target_link_libraries(rtx_video_api_cuda PRIVATE "${NGX_LIB}")

if(MSVC)
  target_link_options(rtx_video_api_cuda PRIVATE
    "/DEF:${CMAKE_CURRENT_SOURCE_DIR}/rtx_video_api_cuda.def"
  )
endif()

