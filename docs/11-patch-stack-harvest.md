# 11 — Patch stack harvest: +100% prefill on the P100, and why I didn't switch the coding seat

> **Update 2026-12-20:** Gemma-4-26B-A4B, the model this chapter measures and
> the coding seat it asks about, has been retired. A clean 8×6 re-run scored
> 33/48 (0/6 on deploy, 1/6 on YAML) and Qwen4 took the seat; see
> [12](12-model-shelf.md#why-gemma-4-26b-left). The patch-stack results below
> stay valid as measurements of those builds, but the Gemma entries they name no
> longer exist on my shelf.

*Companion to [10 — Patch log: dp4a for P100](10-patches-dp4a-sm60.md), which
covers the dp4a patch alone and left its quality check pending — this chapter
answers that with a full codebench run.*

## The experiment

In December 2026 I scanned GitHub for llama.cpp work targeting my exact
hardware (Tesla P100 16GB + GTX 1070 8GB), found an active patch ecosystem,
then ported the best patches onto a pinned upstream base and measured
everything with paired A/B runs. Everything here is **[measured]** on my
machine unless labeled otherwise.

The stack that came out of it (all MIT-licensed parts vendored, unlicensed
patch linked and hash-pinned):

- Base: llama.cpp `94f3af3d0` (newer than both my serving fork and the patch
  authors' bases)
- From `qr0n/p100-llama-cpp` (MIT): patches 0001, 0002, 0003, 0007, 0008, 0014,
  0017 — the P100 fp16 matrix-vector path, the GP100 MMVQ row table, the Pascal
  AllReduce spin backoff, the recurrent-state clear fix, and buffer fixes
- One unlicensed dp4a patch (PRMT/XMAD `__dp4a` fallback for sm_60), applied by
  exact-match with a pinned body hash

Reproduce it: [`bench/`](../bench/README.md) — manifest, build script, receipts.

## What it bought — [measured]

Gemma-4-26B-A4B (MoE, ~3B active) on the P100 alone, 16k context, paired ABAB
runs, medians:

| | TurboQuant (production) | Patch stack | Change |
|---|---|---|---|
| Prefill, 12k prompt | 328 tok/s | **656 tok/s** | **+100%** |
| Decode, 256 tok | 49.7 tok/s | **65.3 tok/s** | **+32%** |

For scale: a 12k-token agent prompt drops from ~37 s to ~18 s of prefill.

The patches also help **dense** models: a Gemma-4-12B went +50% prefill / +42%
decode on the earlier patch build. The fp16 matrix-vector path covers IQ4_XS,
which means ~4.25-bit quants become usable on the P100 — more model or more
context in the same 16 GB.

## What it didn't buy — [measured], and the reason the seat didn't move

I run a coding benchmark against this model family: 8 tasks × 3 attempts (a
game, an interactive site, an HTML tool checked in headless Chrome, plus five
harness tasks — compose files, Dockerfiles, deploys, container repurposing,
YAML). On the five harness tasks:

| | Production build | Patch stack |
|---|---|---|
| h1–h5 total | **12/15** | 8/15 |

The patch-stack builds write worse bash and YAML — a script with a duplicated
`else` branch, missed YAML fields — the same signature on two different base
builds, so it's the patch arithmetic, not the build vintage. Long factual
answers stay bit-identical across builds; it's the long code generations that
diverge.

**So the coding seat stayed on the production build.** The patch stack is a
measured, reproducible speed build — it just isn't a quality upgrade, and a
2× prefill gain is worth less than a working deploy script when the model's job
is writing infrastructure code.

Honest caveats: my benchmark's visual-task checks broke between the two
measurement dates (the reference solution itself started failing), so only the
five harness tasks are comparable — 9 visual points per arm are unmeasured, not
failed. And the codebench measures code generation; a chat/summarizing workload
might not pay this quality cost. [unverified either way]

## What the port taught me — [measured]

- Two of the 18 patches I ported were **already merged upstream** (a vectorized
  convert path, delta-net state plumbing) — upstream had absorbed the same
  optimizations. Reading upstream's diff before porting saves hours.
- One patch targeted a file upstream had **deleted** (a flash-attention
  restructure) — obsolete, dropped.
- The pre-Volta flash-attention patches **don't compile for the GTX 10-series**:
  their attention tile needs 62 KB of shared memory and sm_61 allows 48 KB.
  They're P100-only unless someone retunes the tile — which is why the final
  build is `60;61` and skips them.
- The fp16 patch path is **more** numerically accurate than the stock int8 path
  (lower KLD against a reference) — and still changed sampled tokens enough to
  alter long code generations. Accuracy and usefulness are different axes.

## Community sources [community]

- [`qr0n/p100-llama-cpp`](https://github.com/qr0n/p100-llama-cpp) (MIT) — the
  18-patch series and the bundled verified tree
- [`shinbunbun/llama-cpp-p100-patches`](https://github.com/shinbunbun/llama-cpp-p100-patches)
  (MIT) — 43 scope-tagged patches, candidate for a later port
- [`TheTom/llama-cpp-turboquant`](https://github.com/TheTom/llama-cpp-turboquant)
  (MIT) — the TurboQuant lineage my production build serves from
- The dp4a patch — see [10](10-patches-dp4a-sm60.md) for its source and terms
