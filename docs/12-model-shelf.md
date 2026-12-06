# 12 — The model shelf: what runs on this bench, with numbers

*Everything in this chapter is **[measured]** on my machine unless labeled
otherwise. Hardware: Tesla P100-PCIE-16GB + GTX 1070 8GB, served by
llama-swap — one endpoint, one model loaded at a time, models swap on request.
[Patch stack experiments](11-patch-stack-harvest.md) are covered separately.*

## The shelf

15 GGUF files, 127 GB of a 177 GB store. Speeds from the initial measured
roster (Oct–Nov runs, single stream):

| Model | Size | Runs on | Role | Measured |
|---|---|---|---|---|
| Ornith-1.5-35B-A3B | 21.7 GB | pool (both GPUs), 96k ctx | daily driver #1; the 64k model my agent stack requires | ~45.8 tok/s [measured] |
| Flint | 18.5 GB | pool, 64k ctx | second pool seat (thinking + no-think twins) | [unmeasured speed; codebench below] |
| Qwen3.6-35B-A3B | 16.9 GB | pool, 96k ctx | daily driver A/B vs Ornith; best repo-reader in my tests | ~42.8 tok/s [measured] |
| Qwen4-35B-A3B | 29.7 GB (Q3_K_M) | pool, 128k f16 (loads to 262k) | second pool arm; ties Ornith on retrieval, newer-llama.cpp build required | ~38 tok/s [measured]; see [13](13-qwen4-35b-a3b.md). A UD-IQ4_XS quant (32 GB, 2 files) tied it on every test: [15](15-qwen4-iq4xs-vs-q3.md) |
| Gemma-4-26B-A4B | 12.7 GB | pool 98k **and** solo 64k | **coding seat** (replaced Tiel-Coder 2026-11-24) | ~41–48 tok/s [measured] |
| Gemma-4-12B | 9.8 GB | P100 solo, 32–64k | small chat/agentic; thinking + no-think twins | [unmeasured speed; codebench below] |
| Qwen3-14B | 9.0 GB | P100 solo, 32k | mid-size slot | [unmeasured speed] |
| Ornith-1.5-9B | 6.6 GB | P100 solo, 192k ctx | multimodal (vision projector) | [unmeasured speed] |
| PrismAgent-9B | 5.8 GB | P100 solo | small slot | [unmeasured] |
| SenseNova-Loop-9B | 5.8 GB | P100 solo (needs mainline build) | looped-architecture experiment | [unmeasured] |
| Qwen3.5-9B | 5.7 GB | P100 solo, 32k | small text-agentic alternative | [unmeasured speed; codebench below] |
| Ornith-tools | 5.6 GB | P100 solo, 32k | agentic + multimodal small | [unmeasured speed] |
| Foundation-Sec-8B | 4.9 GB | P100 solo, 8k | security triage judge (base) | 2–8 s/finding [measured] |
| Foundation-Sec-1.1-8B-Instruct | 4.9 GB | P100 solo, 8k | security triage judge (instruct) | ~5.9 s/finding [measured] |
| Ling-3.0-tiny | 4.9 GB | P100 solo, 32k (mainline build) | looped-arch experiment | [unmeasured] |
| nomic-embed-text | 0.3 GB | P100 | retrieval embedder (always warm) | — |

## The serving-variant lab

The part people never see: the **same Gemma-26B GGUF file is served six ways**
from my model server, so any change A/Bs against identical weights:

| Variant | Build | Thinking | Why it exists |
|---|---|---|---|
| `pool` | TurboQuant, both GPUs, 98k | as served | production coding seat |
| `solo` | TurboQuant, P100, 64k | as served | fast solo variant |
| `solo-nothink` | mainline, P100, 64k | off | benchmark twin |
| `solo-ml` | mainline, P100 | as served | build A/B |
| `solo-ml-dp4a` | mainline + dp4a patch (P100-only build) | as served | patch A/B |
| `solo-q18` / `solo-mp` | patch-stack builds (see [11](11-patch-stack-harvest.md)) | off | harvest A/B |

Same file, same quant — every speed or quality delta is then attributable to
the build or flags, not the weights. That discipline is how the patch-stack
gains in [11](11-patch-stack-harvest.md) were measured cleanly.

## The initial measured run (Oct–Nov) — what earned a seat and what didn't

- 35B-class MoE models (3B active) are the sweet spot for a 24 GB pool:
  ~41–47 tok/s across three different families, all Q4-class quants.
- **Dense 27B-class does not work here**: Qwen3.8-27B ran ~10 tok/s with broken
  tool output — pulled from the shelf [measured].
- A dedicated coding model (Tiel-Coder-35B-A3B) lost its seat to Gemma-4-26B in
  a head-to-head codebench (10/24 vs 18/24) — the generalist won [measured].
- MoE routing: the 30B-A3B class model ran 49/49 layers on GPU with zero CPU
  fallback at Q4_K_M — the pool fits ~21 GB models with 96k context.

## Codebench scoreboard (8 tasks × 3 attempts)

From the 2026-11-23/24 runs — all **pre-dating** a checker-environment break on
2026-12-02 (see [11](11-patch-stack-harvest.md)), so these numbers are valid:

| Model | Score | Note |
|---|---|---|
| Gemma-4-26B-A4B (pool) | **18/24** | local champion, coding seat |
| Qwen3.6-35B-A3B | 16/24 | |
| Gemma-4-12B | 12/24 | |
| Ornith-35B | 12/24 | |
| Flint (thinking) | 11/24 | |
| Tiel-Coder-35B | 10/24 | retired: lost to Gemma |
| Qwen3.5-9B | 5/24 | |
| Ornith-tools | 4/24 | |
| Flint (no-think) | 4/24 | thinking flag matters |
| Qwen3-14B | 3/24 | |
| Ornith-9B | 2/24 | |
| Ling-3.0-tiny | 0/24 | **harness limit**, not a model verdict — agentic-trained looped architectures break single-shot harnesses by design |
| *cloud refs:* muse-spark-1.3 / haiku-5.5 / deepseek-v4.1 / glm-5.3 | 24 / 23 / 21 / 20 | what local models are chasing |

Re-run note: the pool arm re-scored **12/24** on 2026-12-02 — after the visual
checker broke, so its 9 visual points are void; the 12/15 harness-task subset
was valid and is compared in [11](11-patch-stack-harvest.md).

## Honest limits

- Speeds marked [unmeasured] have no paired run yet; codebench scores marked
  "void" measure a broken checker, not the model.
- One model loads at a time; a swap costs a cold start from disk (the 21.7 GB
  model takes ~a minute).
- Model sources are public GGUF repos; the two Foundation-Sec judges are Cisco's
  Foundation-Sec (Apache-2.0 base, Llama 3.1 Community License for the Instruct
  lineage — checked before publishing).
