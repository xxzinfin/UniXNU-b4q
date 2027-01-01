#!/bin/bash
set -eu
clang++ -std=c++17 -O1 -fsanitize=undefined -fno-sanitize-recover=all -Isources/GopFramebuffer -Isources/xiaomi-pad6max-macos/tests bringup/scanout.cpp -o build/bringup/scanout
build/bringup/scanout
