cmake_minimum_required(VERSION 3.20)
project(cutoff_frequency LANGUAGES CXX)

add_executable(cutoff_frequency main.cpp)
target_compile_features(cutoff_frequency PRIVATE cxx_std_17)
target_include_directories(cutoff_frequency PRIVATE "${CMAKE_SOURCE_DIR}/cpp/include")

set_target_properties(cutoff_frequency PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/engines"
)
