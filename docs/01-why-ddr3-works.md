# 01 — Why DDR3 hosts work (and when they don't)

## The core idea: where does the model live?

Token generation reads (roughly) every active weight once per token. Speed is therefore bounded by **the bandwidth of the memory the weights sit in**:

| Memory the weights live in | Typical bandwidth | Notes |
|---|---|---|
| **Tesla P100 HBM2** | ~730 GB/s theoretical, **~300 GB/s practical** for quantized models [community] | The reason a $80 card punches way above its price |
| Tesla P40 GDDR5 | ~350–400 GB/s | 24 GB, but slow compute |
| GTX 1070 GDDR5 | ~256 GB/s | Fine as a second card |
| Quad-channel DDR4-2400 (CPU) | ~77 GB/s theoretical, 40–65% achieved | [community] |
| **Dual-channel DDR3-1600 (CPU)** | ~25 GB/s theoretical | Desktop-class |
| **Quad-channel DDR3-1600 (Z420/X79/Z620)** | ~51 GB/s theoretical | Realistic: half or less |
| PCIe 3.0 x16 link | ~16 GB/s | The bottleneck if you stream weights from RAM to GPU |

**Consequence:** if the whole model is in VRAM, the DDR3 never gets touched during generation. The host just feeds prompts and shuffles data. That is why the CPU generation is nearly irrelevant for a GPU-resident build.

The moment weights spill to system RAM, you are limited by DDR3 speed *and* CPU compute, and speed collapses.

## What the CPU still has to do

- Tokenization, sampling, HTTP server, scheduling: trivial.
- **Prompt processing for layers that are on the CPU**: slow without AVX2.
- Feeding PCIe: needs enough lanes (see slot notes in [gotchas](02-gotchas.md#pcie-slots-and-lanes)).

### AVX vs. AVX2 — the one CPU spec worth checking

| CPU generation | Instruction set | Examples |
|---|---|---|
| Sandy Bridge (2011–12) | AVX only | Xeon E5-16xx / 26xx **v1**, HP Z420 v1 |
| Ivy Bridge (2013–14) | AVX only | Xeon E5-16xx / 26xx **v2** |
| **Haswell (2014+)** | **AVX2** | Xeon E5 **v3** (DDR4, LGA2011-3), i7-4770 (DDR3 desktop) |

**E5 v1 and v2 (Sandy/Ivy Bridge) have AVX but no AVX2** [architecture fact; the Z420's CPU line was checked against this]. Check your exact CPU before assuming otherwise. Westmere-era boxes (e.g. HP Z800) predate even AVX and are a poor buy.

- **GPU-resident model:** AVX2 is irrelevant. My bench has none and runs 35B MoE at ~42–46 t/s. [measured]
- **CPU-only or CPU-offload:** no AVX2 hurts. I have not benchmarked CPU-only inference on my Z420, so treat the CPU-side numbers below as community data. [unverified for E5 v1/v2]
- **Practical rule:** don't pay a premium for AVX2 if you're buying a GPU host. Do insist on it if you plan to run models from RAM.

## CPU-only reality check

From a community benchmark thread on CPU-only inference [community]:

| Platform | Model | Prompt (t/s) | Generation (t/s) |
|---|---|---|---|
| Quad-channel DDR4-2400, 14-core Xeon | 27B dense Q4 | 11–14 | **1–3** |
| Same | **35B MoE (3B active)** Q4 | 47–74 | **4–13** |
| i5-4570S, **single-channel DDR3**, AVX2 | 8B-total/1.3B-active tiny MoE, Q4 | ~65 | usable, low |
| 8-channel DDR4-3200 EPYC, 48 cores | 35B MoE Q4 | 358 | 6 |

Takeaways:

1. **Dense models on CPU are painful**; MoE models are the only viable CPU-side play.
2. Old CPUs are **compute-bound before they are bandwidth-bound** — more cores helps; faster RAM alone doesn't.
3. DDR3 will be *slower* than the DDR4 numbers above. Plan on the low end.
4. In that thread, someone eyeing a $500 DDR3 server with 512 GB RAM was warned to expect disappointment. Big cheap RAM lets you *load* huge models; it doesn't make them fast.

**When cheap RAM pays off:** MoE expert offload (`--n-cpu-moe` in llama.cpp) lets a 16–24 GB GPU run models that are bigger than VRAM, with the experts living in RAM. You pay in speed, but it can turn "doesn't fit" into "runs at 10–17 t/s." More RAM = more headroom for that and for long-context KV cache.

## Why MoE changes the economics

A dense 27B model reads ~27B parameters per token. A "35B-A3B" MoE reads ~3B active parameters per token (plus routing). Same quality class, ~10× less bandwidth per token.

Measured on my pooled P100+1070 (24 GB) [measured]:

| Model type | Example | Speed |
|---|---|---|
| MoE, ~3B active | 30–35B-A3B, Q4 | **~41–46 t/s** |
| Dense | 27B, Q4 | **~10.6 t/s** |
| Dense | 14B, Q4 | ~22 t/s |
| Dense | 9B, Q4–Q5 | ~32–33 t/s |

For a bandwidth-limited old GPU, **MoE ≈ 4× the speed at the same size class.** Build your whole model strategy around it.

## Summary

- GPU-resident inference → DDR3 host is fine.
- Spilling to RAM → DDR3 host hurts; use MoE and keep expectations low.
- The *real* constraints on old hosts are physical and firmware-level, not speed. Go read [02 — Gotchas](02-gotchas.md).
