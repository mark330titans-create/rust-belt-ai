# 07 — Models & benchmarks

All numbers are from a **P100 16 GB + GTX 1070 8 GB pool**, llama.cpp-based server, f16 KV, Oct–Nov 2026, single stream. [measured] unless noted. "P100 solo" = fits on one card.

## Measured roster

| Model (HF repo) | Quant / size | Context | Placement | Speed (t/s) | Notes |
|---|---|---|---|---|---|
| [Ornith-1.5-35B-A3B](https://huggingface.co/ornith-ai/Ornith-1.5-35B-A3B-GGUF) | Q4_K_M, 21.7 GB | 96K | both cards | **~45.8** | Daily driver; *failed* a multi-file coding task (below); one 502 on a real request, unverified since |
| [Qwen3.6-35B-A3B](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF) | UD-Q3_K_XL, 16.9 GB | 96K | both | **~42.8** | Best repo-reader in my tests; tools OK |
| [Tiel-Coder-35B-A3B](https://huggingface.co/peculiar-ragdoll/Tiel-Coder-35B-A3B-GGUF) | UD-IQ4_XS, 17.7 GB | 32K | both | **~41.2** | Coding quality unmeasured (later lost its seat to Gemma-4-26B, see [12](12-model-shelf.md)) |
| [Qwen3-Coder-30B-A3B-Instruct](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF) | Q4_K_M, ~18 GB | | both | **46.7** | First pooled run; 49/49 layers on GPU, 0 CPU fallback |
| [Qwen3.8-27B](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) | UD-Q4_K_XL, 17.6 GB | 32K | both | **~10.6** | Dense = slow on this class; pulled from the shelf for it |
| [Qwen3-14B](https://huggingface.co/unsloth/Qwen3-14B-GGUF) | Q4_K_M, 8.4 GB | 32K | P100 solo | ~22 | |
| [Gemma-4-12B-it](https://huggingface.co/unsloth/gemma-4-12b-it-GGUF) | Q6_K, 9.8 GB | 32K | P100 solo | ~17 | |
| [Ornith-1.5-9B](https://huggingface.co/ornith-ai/Ornith-1.5-9B-GGUF) | Q5_K_M, 6.2 GB | **192K** | P100 solo | ~32 | Large-context reader, vision projector |
| [Qwen3.5-9B](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF) | Q4_K_M, 5.7 GB | 32K | P100 solo | ~33 | |
| [DeepSeek-R1-8B](https://huggingface.co/models?search=DeepSeek-R1-Distill) (distill) | Q4_K_M, 4.9 GB | 32K | P100 solo | ~36 | **Does not call tools; fabricates answers. Never route agentic jobs to it.** Exact distill variant pulled 2026-10 not recorded [unverified] |

**Prompt-processing (prefill)** on the 35B MoE measured 77–140 t/s for short prompts. Expect long prompts to be slow; see community numbers below.

## Community comparison points (not mine) [community]

| Rig | Model | Speed |
|---|---|---|
| 2× P100 + custom Pascal fork | 27B Q6_K | 55 t/s @ 0 ctx, 21 t/s @ 262K ctx |
| 6× P100 | 27B | 25–30 t/s |
| 2× P100 | 35B | 130K ctx, 230 t/s prefill, 50 t/s generation |
| 2× P100 | 27B | ~20 t/s |
| 3× P100 | 27B | 10–12 t/s (multi-GPU scaling is not linear) |
| 14-core DDR4 Xeon, CPU only | 35B MoE Q4 | 4–13 t/s |
| 8-channel EPYC, CPU only | 35B MoE Q4 | ~6 t/s |
| mini PC, DDR4 dual channel | 4B Q4 | 6.5 t/s |

## What fits in which VRAM (rule of thumb)

| VRAM | Comfortable | Stretch |
|---|---|---|
| **8 GB** (1070) | 7–8B Q4 | |
| **16 GB** (P100) | 9–14B Q4–Q6; small MoE | 27B Q4 with reduced context; 35B MoE at Q3 / IQ3 |
| **24 GB** (P100+1070 or P40) | **30–35B MoE Q4**, 27B Q4 | longer context (96K f16) |
| **32 GB** (2× P100) | 35B MoE Q5–Q6, 27B Q6 | 120B-class MoE with CPU-offload |

Model size ≈ params × bits/8; add context cost. **Calculate KV for your exact architecture**: a hybrid MoE with only 1-in-4 layers carrying KV needed ~20 KiB/token (f16); a dense model can cost many times more. I once used a generic VRAM calculator that was 4× wrong.

## Quant rules that held on Pascal

1. **Keep KV f16.** Quantized KV was 21–42 % *slower* at long context. [community]
2. **Q4_0 / Q4_K_M is the floor.** Q3_K was ~15 % *slower* than Q4_0 while 18 % smaller. [community] I still run one Q3_K_XL MoE successfully; benchmark before assuming.
3. **More parameters beats more bits.** A compressed 8B beat a native 4B at similar size. [community]
4. **Speculative decoding / MTP is a dial:** short bursts on, long-context agentic off. 110 t/s headline numbers are MTP-assisted; turning MTP off bought ~160K context at ~40 t/s on 16 GB. [community, single user]
5. **PXQ-format quants load only in the PXA engine.** Stock GGUFs work everywhere.

## Honest limits

What I measured the hard way:

- **Single-file, self-contained tasks:** the rig handles them.
- **Multi-file work with an existing test suite: 0 for 2.** A ~3B-active MoE read 20 files, wrote a *plan*, and ended its turn with **0 files created**, twice, with two different prompt strategies. A cloud model finished the same job (10 files, 134 passing tests) in ~11 minutes. **The harness worked; the model ran out of budget before writing.** Route multi-file, test-bearing, or contract-critical work to a stronger model.
- **Tokens/sec is not capability.** Time-to-completion on a fixed task set is the number to track.
- **Dense models above ~14B are too slow** on 16–24 GB of Pascal HBM/GDDR for interactive use.
- **Prefill on long contexts is slow.** Plan for minutes on 50K+ prompts.
- **Cold swaps cost 8–60+ s.** Every model change evicts the last one.
- **CPU-only inference of anything big is a trap on DDR3** (see [01](01-why-ddr3-works.md)).

What this class of hardware **is** good for:

- A private chat assistant on a 30–35B MoE at conversational speed.
- RAG/embedding backends, speech-to-text, small classifiers.
- Single-file coding jobs, scripting, config/log review.
- Always-on small-model workers (2–4 GB models on any old PC at near-zero power).

## Benchmark methodology (copy this)

1. Fixed prompt, `stream:false`, record `predicted_per_second` and `prompt_per_second` from the server's timings. Don't time a cold load.
2. Capture `nvidia-smi` memory and utilization during the run.
3. Run a fixed multi-task set; record **completions** and **time to completion**, not just t/s.
4. Run at least one hour-long session to catch repetition collapse.
5. Read logs for tool-call verdicts, not exit codes.
6. Record driver version, build/commit, quant, context, KV type, `--tensor-split`.

Submit results with [`CONTRIBUTING.md`](../CONTRIBUTING.md) and the template in [`templates/build-report.md`](../templates/build-report.md).
