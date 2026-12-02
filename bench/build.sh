#!/usr/bin/env bash
# Rebuild the P100 patch-stack llama.cpp from pinned sources.
#
#   base:    ggml-org/llama.cpp @ 94f3af3d0 (MIT)
#   patches: bench/manifest.yaml (MIT ones vendored; unlicensed dp4a fetched at build time)
#   target:  CUDA "60;61" (P100 + GTX 10xx in one binary)
#
# Needs CUDA 12.x (13 dropped Pascal), cmake, nvcc, git.
set -euo pipefail

TREE=${1:-/opt/llama-cpp-pascal-pool}
BASE_COMMIT=94f3af3d0
HERE=$(cd "$(dirname "$0")" && pwd)

command -v git cmake nvcc >/dev/null || { echo "need git, cmake, nvcc"; exit 9; }

rm -rf "$TREE"
git clone -q https://github.com/ggml-org/llama.cpp "$TREE"
git -C "$TREE" checkout -q "$BASE_COMMIT"
cd "$TREE"

echo "--- applying vendored patches (order matters)"
for p in "$HERE"/patches/qr0n/0*.patch; do
  git apply --3way "$p" 2>/dev/null || git apply "$p" || git apply --3way --reject "$p" || {
    echo "FAILED: $p"; exit 1; }
  git add -A && git -c user.name=builder -c user.email=builder@local commit -qm "patch: $(basename "$p")"
done

echo "--- dp4a patch (unlicensed upstream: fetched, hash-checked, exact-match applied)"
DP4A_URL=https://raw.githubusercontent.com/zzzprojectpage/P100-Strata-Special-Kernels/main/inkling2/llama.cpp-sm60-xmad-dp4a.patch
curl -sL -o /tmp/dp4a.patch "$DP4A_URL"
python3 - "$TREE/ggml/src/ggml-cuda/common.cuh" /tmp/dp4a.patch <<'PY'
import sys, hashlib
f, p = sys.argv[1:3]
L = open(p).read().split('\n')
old = [l[1:] for l in L if l.startswith('-') and not l.startswith('---')]
new = [l[1:] for l in L if l.startswith('+') and not l.startswith('+++')]
assert hashlib.sha256(open(p,'rb').read()).hexdigest().startswith("dabcba281ed609e2"), "dp4a.patch hash mismatch"
t = open(f).read()
o = "\n".join(old) + "\n"
assert t.count(o) == 1, "old block count = %d" % t.count(o)
open(f, "w").write(t.replace(o, "\n".join(new) + "\n"))
print("dp4a applied (exact-match, ONE occurrence)")
PY

echo "--- configure + build (60;61)"
cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="60;61" \
      -DCMAKE_CUDA_COMPILER=/bin/nvcc -DCMAKE_BUILD_TYPE=Release \
      -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_UI=OFF > /tmp/cmake.log 2>&1
cmake --build build -j6 --target llama-server > /tmp/make.log 2>&1 || { tail -n 25 /tmp/make.log; exit 1; }
ls -la build/bin/llama-server
echo "BUILD-OK $(date -Is)"
