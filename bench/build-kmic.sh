#!/usr/bin/env bash
# Build Kmic-68's P100 fork, pinned, for a P100-ONLY (sm_60) binary.
#
#   source:  https://github.com/Kmic-68/llama.cpp  branch p100-optimizations (MIT)
#   commit:  2db901e8d8b93f74033bf334b3086aa1b572782b
#   target:  CUDA arch 60 ONLY. The fork's Pascal tuning is gated on an sm_60-only
#            build (its BUILD.md says any second arch turns the tuning off), so this
#            binary must never be pointed at a GTX 10-series card. Pin it to the P100
#            with CUDA_VISIBLE_DEVICES.
#
# Flags are the fork's own recommended recipe (p100-docs/BUILD.md at the pinned commit).
# Needs CUDA 12.x (13 dropped Pascal), cmake, nvcc, git. ~80 min on 3 busy cores.
set -euo pipefail

TREE=${1:-/opt/llama-cpp-kmic}
COMMIT=2db901e8d8b93f74033bf334b3086aa1b572782b
JOBS=${JOBS:-3}

command -v git cmake nvcc >/dev/null || { echo "need git, cmake, nvcc"; exit 9; }

mkdir -p "$TREE" && cd "$TREE"
[ -d .git ] || git init -q .
git remote add origin https://github.com/Kmic-68/llama.cpp 2>/dev/null || true
git fetch --depth 1 origin "$COMMIT"
git checkout -q FETCH_HEAD
test "$(git rev-parse HEAD)" = "$COMMIT" || { echo "commit mismatch"; exit 9; }

cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=60 -DGGML_CUDA_NCCL=OFF \
      -DGGML_CUDA_FA_QUANTS=all -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release -j "$JOBS" --target llama-server llama-bench llama-perplexity
build/bin/llama-server --version 2>&1 | head -3
echo "BUILD-OK $(date -Is)"
