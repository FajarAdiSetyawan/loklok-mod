cmake_minimum_required(VERSION 3.22.1)
project(nativelogging LANGUAGES CXX)

add_library(nativelogging SHARED nativelogging.cpp)
target_compile_features(nativelogging PRIVATE cxx_std_17)
target_link_libraries(nativelogging log)
