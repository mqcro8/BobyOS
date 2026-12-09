cmake_minimum_required(VERSION 3.16)
project(bobyos LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(bobyos_safety INTERFACE)
target_include_directories(bobyos_safety INTERFACE "${CMAKE_CURRENT_SOURCE_DIR}/include")

add_executable(bobyos_smoke src/smoke.cpp)
target_link_libraries(bobyos_smoke PRIVATE bobyos_safety)

include(CTest)
if(BUILD_TESTING)
    add_executable(bobyos_safety_test ../tests/safety_test.cpp)
    target_link_libraries(bobyos_safety_test PRIVATE bobyos_safety)
    add_test(NAME bobyos_safety COMMAND bobyos_safety_test)
endif()
