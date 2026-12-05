# 15 — Kmic-68's P100 fork: what applies to a P100 + GTX 1070 bench, and what doesn't

*Credit first: this chapter exists because of [Kmic-68](https://github.com/Kmic-68/llama.cpp)
(Kaden), who published a heavily tuned llama.cpp fork for the Tesla P100 under the MIT license, with
unusually honest documentation: an optimization log, a build guide, a measurement-traps list, and a
handoff doc written for coding agents. Everything below that is good about the fork is his work. The
measurements are mine.*

Same method as [chapter 11](11-patch-stack-harvest.md): find work aimed at this exact hardware, read it,
pin it, A/B it on my machine, and say what it did not prove. Anything labeled **[author]** is from
the fork's own docs and I did not reproduce it; **[measured]** is my bench.

## What the fork is — [author]

A long-running branch (`p100-optimizations`) on top of upstream llama.cpp with Pascal-specific CUDA
work. Its headline target is **two matched P100s running a dense Qwen3.8-27B with its built-in MTP
head**, tensor-split across both cards with a direct card-to-card (P2P) link: the author reports about
33 tok/s plain decode and 54 tok/s with MTP, ~490 tok/s prefill, and the full 262k context. Its MoE work
(a Pascal tile GEMM for expert matmuls, short-row IQ4_NL / q8_0 matvec, MoE CUDA graphs, chunked prefill
for the hybrid models) lives in the same line now.

## What does not carry over to a mixed P100 + GTX 1070 pool

- **The tuning needs an sm_60-only build.** The fork's BUILD.md says its Pascal paths only compile in
  when the CUDA architecture list is exactly `60`. Add `61` for the GTX 1070 and the tuning switches
  itself off. A pool binary therefore cannot carry it. I treat the pool as out of reach until shown
  otherwise.
- **The two-card tricks assume a matched pair.** Tensor split, the P2P AllReduce, and the threaded MoE
  dispatch all assume two identical cards with P2P. A 16 GB + 8 GB pool with a consumer card is neither.
- **P2P can hang or corrupt a mixed pair.** The fork's docs describe hangs and garbage output when P2P
  is not clean. Do not set the P2P environment variable on a pool without a controlled test.
- **Fork-only environment variables** (P2P, pre-Volta CUDA graphs, the speculative-decode knobs) do
  nothing on a mainline or TurboQuant build.
- **q4_0 KV cache** is used to reach 262k context; the author's own data shows f16 KV decodes faster.
  If your context fits in f16, keep f16.

## What does carry over: a P100-solo build — [measured]

Built sm_60-only from the pinned commit ([`bench/build-kmic.sh`](../bench/build-kmic.sh)), using the fork's
own recommended flags, then A/B'd on the P100 alone against two builds that were already serving.
Gemma-4-26B-A4B (MoE), 64k context, interleaved 3 rounds, medians
([receipt](../bench/receipts/2026-12-05-kmic-fork-solo-abab.md)):

| Build | Prefill t/s | Decode t/s |
|---|---|---|
| mainline | 579.6 | 51.64 |
| mainline + dp4a | 673.0 | 53.60 |
| **Kmic fork** | **713.7** | **66.52** |

**+24% decode and +6% prefill over the best build I already ran**, with no throttling and identical
clocks across builds. The fork loaded Gemma-4 on a P100 and answered correctly with no flags beyond the
usual. Decode is where it wins; the prefill gain is modest.

## What I have not checked

- **Quality.** Chapter 11 found that a fast patch family cost real coding accuracy on this same model.
  I have not run perplexity or the coding benchmark on the fork, so **the serving seat did not change**.
  Speed without that gate is only a candidate.
- **Other models.** One MoE, one card, one context size. Dense models, Qwen4, and Ornith-class hybrids
  are untested on this build.
- **The author's headline numbers.** The dense-27B-on-two-P100s figures are his, on a rig I do not have.
  A second matched P100 would make them reachable; that is a hardware decision, not a tuning one.
- The fork keeps moving. The pinned commit is `2db901e`; the author pushed more after it.

## Cheap lessons borrowed from the fork's docs — [author], consistent with my own runs

- Cool the cards before each run and interleave the A/B in one session.
- Generate at least 512 tokens for decode numbers; short runs flatter whichever build warms up first.
- Run a perplexity pass before trusting any build.
- Power cap matters for prefill on the P100; check what yours is actually set to before blaming a build.

## How this repo credits adapted work

When this bench adapts someone else's configuration, patch, or fork, the entry carries the upstream URL,
pinned commit, license, and what was and was not measured, in [`bench/manifest.yaml`](../bench/manifest.yaml)
and a receipt; MIT work is vendored or built pinned, and the author is named in the README credits. The
measurements stay mine; the engineering stays theirs.
