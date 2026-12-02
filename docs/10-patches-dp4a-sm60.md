# 10 — Patch log: dp4a fallback for the P100 (sm_60)

> **Status: tested, small win on the safe build, quality check pending.**
> Everything below is **[measured]** on my bench unless labeled otherwise. Two runs per arm, so treat differences under ~5% as noise.
> **TODO: come back to the quality check** (see [what's not done](#whats-not-done)).

## What the patch does

The P100 is compute capability 6.0. The `dp4a` instruction (four int8 multiplies and a sum, used by llama.cpp's quantized matmul kernels) arrived with 6.1, so on a P100 llama.cpp falls back to a byte-by-byte loop. A community patch replaces that loop with a sign-extend (`PRMT`) plus four 16-bit multiply-adds that compute the same integers. Only the fallback body of `ggml_cuda_dp4a` in `ggml/src/ggml-cuda/common.cuh` changes. 3 lines out, 18 lines in.

- **Source:** the `inkling2/llama.cpp-sm60-xmad-dp4a.patch` file in the P100-Strata-Special-Kernels repo (GitHub, `zzzprojectpage`). Suggested to me by u/Relative-Ingenuity15 in a reply to the Rust Belt AI post on r/LowEndLocalAI. **[community]**
- **Not redistributed here.** The source repo has no license file I could find, so I link to it instead of copying the patch. Review it yourself before applying.
- **Scope:** it only touches the P100's sm_60 code path. The GTX 1070 (sm_61) has native `dp4a` and is unaffected.

## How I checked it before trusting it

1. **Reviewed the diff.** One function body, no behavior change intended.
2. **Emulated the new instruction sequence in Python** against the reference byte-wise loop: 0 mismatches over about 200,000 random inputs.
3. **Applied it to a *copy* of each build** (never to the one I serve from) with an exact-match replace that expects one occurrence and checks a hash of the patch body. It applied cleanly to both builds below.
4. **Compared output hashes** between patched and unpatched runs at temperature 0. They were identical in every pair. **The patch is bit-exact on real hardware.**

## Results

Setup: Gemma-4-26B-A4B (MoE, ~4B active) Q3_K_M unless noted; 12k-token prompt for prefill, 256-token decode, temperature 0, `-fa on`; interleaved A/B/A/B runs.

### On the build I serve from (TurboQuant fork, has the sm_60 FP16 carve-out)

| Placement | Model | Prefill | Decode |
|---|---|---|---|
| P100 alone | Gemma-26B Q3_K_M | **+1%** | **+3%** |
| Pool (P100 + 1070, 16:8) | 35B MoE "A" Q4_K_M | **+3%** (inside run-to-run spread) | **+2.3%** |
| Pool (P100 + 1070, 16:8) | 35B MoE "B" Q3_K_XL | **+1%** | **+2.5%** |

**Verdict: real but small.** About +2–3% decode everywhere I measured, and prefill within noise. Not worth a second build to maintain, on its own.

### On unpatched upstream mainline (has **no** sm_60 carve-out, see warning)

| Placement | Model | Prefill | Decode |
|---|---|---|---|
| P100 alone | Gemma-26B Q3_K_M | **+13%** (550 → 621 tok/s) | **+4%** (50.9 → 53.0) |
| P100 alone | Gemma-12B dense | −2% (noise) | +0.5% |

Dense models never reach the patched function (they take a different matmul path), so they gain nothing. The patch only helps MoE on the quantized-matmul path.

## ⚠️ A warning I almost missed: mainline vs TurboQuant

Same model, same file, same flags (`-c 65536 -fa on`), P100 alone:

| Build | Prefill | Decode |
|---|---|---|
| TurboQuant (carve-out present) | 324 tok/s | 48.5 |
| Mainline | **550 tok/s (+70%)** | 50.9 |
| Mainline + dp4a | **621 tok/s (+92%)** | 53.0 |

That +70% looks like a free win. **It may not be.** As [02 — Gotchas](02-gotchas.md#8-software-traps-pascal) notes, mainline routes the P100 through a FAST_FP16 path that reportedly degrades accuracy [community, issue #25593]. I confirmed in source that TurboQuant has the carve-out and mainline does not. The two builds also produced **different output text** on the same prompt (identical within each build, so it is not run-to-run noise). I have **not** established that the speed difference comes from the FP16 path, or that the text difference is harmful. It is a hypothesis to test, not a result. **[unverified]**

**Until the quality check is done, do not treat mainline's prefill speed as a gain on the P100.** The honest takeaway from this page is the first table.

## What's not done

- [ ] **Quality check (the main TODO).** Run a task benchmark (not just speed) on mainline vs TurboQuant for the same model, to see whether the FP16 path costs correctness. Ideally add KL divergence against a reference. Until then, mainline entries on the P100 are labeled experimental in my config.
- [ ] Mainline on the **pool** entries (including the long-context coding seat). Unmeasured.
- [ ] Patch on **dense** and **dual-card** workloads beyond the two pool models above.
- [ ] More than two runs per arm. Prefill varied up to ~10% between identical runs on mainline.
- [ ] Combine with other patches (in progress). Effects may not stack; I will measure each one incrementally.

## Reproduce it

1. Copy your build tree (exclude `build/`) to a new directory. **Don't patch the build you serve from.**
2. Apply the patch to `ggml/src/ggml-cuda/common.cuh`. The old block must appear exactly once.
3. Build `llama-server` with `-DCMAKE_CUDA_ARCHITECTURES="60"` for a P100-only binary, or `"60;61"` if the same binary must run both cards. Expect 30–60 minutes on an old Xeon.
4. Follow the [benchmark methodology](07-models-and-benchmarks.md#benchmark-methodology-copy-this): same prompts, temperature 0, interleaved order, compare output hashes.

*Measured Dec 2026. Labels: [measured] = my bench, [community] = someone else, [unverified] = hypothesis.*
