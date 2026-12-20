# 13 — Qwen4-35B-A3B on a 24 GB Pascal pool: config, context ceiling, benchmarks

> **Update 2026-12-20:** the Q3_K_M file this chapter tests has been removed. The
> `qwen4-pool` entry now serves ISTA's IQ3_XXS quant at 192k context, which tied
> Q3_K_M on quality and gained 32k of context and 2.2 GB of VRAM; see
> [12](12-model-shelf.md#qwen4-became-the-front-runner-by-tying-not-by-winning).
> Everything below is a measurement of Q3_K_M and stays valid for that quant.

*Everything here is **[measured]** on my machine unless labeled otherwise.
Hardware: Tesla P100-PCIE-16GB + GTX 1070 8GB, served by llama-swap (one endpoint,
one model loaded at a time). Single runs, temperature 0, one stream. Read the
[caveats](#caveats-read-before-you-copy-anything) before quoting a number.*

> **Status: tested, one pass.** Quality ties my current daily driver; it is not
> better. It runs on a **stock upstream llama.cpp build, not the Pascal-patched
> build** from [11](11-patch-stack-harvest.md), and I have not yet run a
> known-model drift control against my patched build. Treat speeds as "stock
> upstream on Pascal", not as a ceiling.
>
> **Follow-up:** I tested a Q4 quant against this Q3 and it also tied; see
> [15](15-qwen4-iq4xs-vs-q3.md).

**Model file:** [bartowski/Qwen4-35B-A3B-GGUF](https://huggingface.co/bartowski/Qwen4-35B-A3B-GGUF), file `Qwen4-35B-A3B-Q3_K_M.gguf`
(29,715,747,104 bytes, sha256 `e36621e05ecf7f35b40ed0b774fed9a0875f7862956842c3b3cb22fe2899b713`).
Every number on this page used that exact file; check your download against the hash.

## The 60-second answer

| Question | Answer |
|---|---|
| Does it fit 24 GB? | Yes, Q3_K_M (27.7 GiB file) split across P100 + 1070 with **no CPU experts**: 12.5 GiB on the P100, 5.8 GiB on the 1070 at 16k |
| Speed | **~38 tok/s** decode on short prompts; falls as context fills (table below) |
| Context | Loads and recalls at its **full 262k**. **128k at f16 KV is the practical setting**; 160k f16 is the memory ceiling |
| Quality | RAG bench **81.8%** vs 80.3% for the incumbent: a **tie** (one question) |
| Weak spot | Invents answers roughly **2× as often** as the incumbent when given no retrieval |
| Worth a seat? | A viable second arm, not an upgrade |

## It needs a newer llama.cpp than mainline had

The GGUF architecture is `qwen4exp` with `tokenizer.ggml.pre = qwen4`. The mainline
checkout I had (commit from late November) refused it: no `qwen4` tokenizer type and
no 40-layer case. Upstream fixed both in
[PR #33626](https://github.com/ggml-org/llama.cpp/pull/33626) (merged 3 Dec 2026).
I built current master (`a274a39`) **beside** my existing builds, not over them:

```bash
git clone --depth 1 https://github.com/ggml-org/llama.cpp ~/llama-cpp-qwen4
cd ~/llama-cpp-qwen4
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON \
  -DCMAKE_CUDA_ARCHITECTURES="60;61" -DGGML_CUDA_FA=ON -DGGML_CUDA_GRAPHS=ON -DGGML_NATIVE=ON
nice -n 19 cmake --build build -j3 --target llama-server
```

Clean build, zero errors, on 4 cores. `60;61` covers P100 (sm_60) and GTX 1070 (sm_61).
Side-building matters: your last working build stays untouched if the new one regresses.

## Where the 27.7 GiB goes

| Part | Size |
|---|---|
| Per-layer token-embedding table (loaded lazily) | 10.7 GiB |
| Routed experts | 14.2 GiB |
| Everything else | ~2.8 GiB |

41 blocks in the file: 40 layers plus 1 multi-token-prediction block. The embedding
table is why this file looks bigger than its VRAM footprint.

## Three ways to serve it (same file, same build)

| Layout | CPU expert layers | Decode (prose / code / JSON) | Prefill, 2.3k prompt |
|---|---|---|---|
| P100 only | 18 | 12.3 / 13.5 / 15.3 tok/s | not measured |
| P100 only | 10 | 16.0 / 19.4 / 21.3 tok/s | 360 tok/s |
| **P100 + 1070 split 16,8** | **0** | **37.8 / 38.2 / 38.0 tok/s** | **666 tok/s** |

Rule that held: the moment any expert layers fall back to DDR3 system RAM, decode
drops by more than half. The pool layout keeps everything on GPU and is the only one
worth running. (Cold-load time with the file already in page cache: 15 to 17 s.)

### llama-swap entry

```yaml
"qwen4-pool":
  env:
    - "LD_LIBRARY_PATH=/home/you/llama-cpp-qwen4/build/bin"
  cmd: >
    /home/you/llama-cpp-qwen4/build/bin/llama-server
    -m /models/Qwen4-35B-A3B-Q3_K_M.gguf
    --host 127.0.0.1 --port ${PORT} -ngl 99 --jinja --metrics --parallel 1 --no-warmup
    --tensor-split 16,8 -c 131072 -fa on --alias qwen4-pool
  ttl: 600
```

No output-token cap is set anywhere. That is deliberate for build tasks (see the rig
section for why a cap hurts), but it means a runaway reasoning loop has no ceiling: a
stuck run at ~35 tok/s takes about an hour to fill the window.

## How far can context go?

Each size was loaded fresh, then given a prompt filled to ~90% of the window with one
passcode buried in the middle of repetitive log lines. All five recalled it correctly.

| Context | KV cache | Prompt tested | Prefill | Decode | P100 | 1070 |
|---|---|---|---|---|---|---|
| 64k | f16 | 62.7k | 547 tok/s | 30.0 | 13.4 GiB | 6.2 GiB |
| 96k | f16 | 91.7k | 448 tok/s | 27.0 | 13.7 GiB | 6.4 GiB |
| **128k** | f16 | 123k | 352 tok/s | **24.6** | 14.4 GiB | 6.7 GiB |
| 160k | f16 | 155k | 304 tok/s | 22.7 | 15.0 GiB | 7.0 GiB |
| 192k | q8_0 | 186k | 270 tok/s | 12.2 | 14.4 GiB | 7.1 GiB |
| 256k (full) | q8_0 | 249k | 221 tok/s | 9.9 | 15.4 GiB | 7.6 GiB |

- **Short prompts stay fast at any window size.** At `-c 131072` I measured 38.3 tok/s
  decode on a 38-token prompt and 37.1 on 2.3k, the same as the 16k config. You pay for
  tokens actually in context, not for the window you reserved.
- **128k f16 is the setting I run.** It leaves about 1.6 GiB spare on the P100.
- **160k f16 is the ceiling.** Under 1 GiB spare.
- **q8_0 KV buys context and costs decode.** Decode halves between 160k f16 and 192k
  q8_0. That is more than context length alone explains, so I suspect q8_0 on this older
  GPU, but I did not isolate it.
- **Big prompts are not cheap.** One 249k prompt took ~19 minutes to read in; 155k took
  ~8.5.
- **The test is recall, not reasoning.** One needle in repetitive filler shows the model
  loads and finds a fact at depth. It does not show quality across a full window.

## Quality: 66-question retrieval bench

Thinking off, retrieval k=5, 1,500-token cap, temperature 0, 66 questions across three
of my own knowledge sets, scored in two modes: **closed-book** (no retrieval) and **RAG**.
One run per model.

| | Qwen4-35B-A3B (Q3_K_M) | Ornith-1.5-35B-A3B (Q4_K_M) | Qwen3.6-35B-A3B (UD-Q3_K_XL) |
|---|---|---|---|
| **RAG accuracy** | **81.8%** (54/66) | 80.3% (53/66) | 74.2% (49/66) |
| RAG hallucinations | 6 | 6 | 8 |
| Closed-book accuracy | 10.6% | 13.6% | 6.1% |
| Closed-book hallucinations | **38** | 17 | 61 |
| Decode | 39.0 tok/s | 48.5 tok/s | 44.0 tok/s |
| Time to first token (RAG) | **2.3 s** | 4.2 s | 4.4 s |

By question type, Qwen4 and the incumbent differ on exactly one question out of 66 (a
multi-hop question: 6/11 vs 5/11). Lookup is identical (38/45 both). Both passed all 10
**unanswerable** questions, so the trap questions do not separate them.

How to read it:

- **RAG: a tie.** One question is 1.5 points; with 66 questions the noise band is about
  ten.
- **Closed-book: Qwen4 abstains less** (27 vs 47 "I don't know" answers), so it
  invents more. If your pipeline ever calls it without retrieval, that is the real cost.
- **Speed: ~20% slower decode** than the incumbent, but a faster first token.

## Agent-task rig: the cap lesson

A small rig of agent-style tasks (tool-call fidelity, brainstorm, architecture design,
research with a retrieval tool, multi-step orchestration). The score table is the useful
part: **the same model scored 9/24 or 17/24 depending only on output settings.**

| Run | Settings | Score |
|---|---|---|
| Original | 16k context, thinking on, 4k-token cap | 9/24 |
| A | 64k context, same settings | 9/24 |
| B | 64k, thinking on, **16k cap** | **17/24** |
| C | 64k, **thinking off**, 4k cap | **17/24** |

- **Context size changed nothing** (A matches the original); the rig prompts are short.
- **The 9/24 was the cap, not the model.** Thinking ate the whole 4k budget and left an
  empty answer on the architecture task. A model that runs out its cap is *unmeasured*,
  not bad.
- **Thinking off reached the same score about three times faster** than raising the cap
  (~2.5 min vs ~8.5 min for the full rig).
- **Still weak:** the research task stayed at 1/4 in every run (tool use is fine; the
  model answers "not in my sources"), and orchestration scores low partly because it asks
  clarifying questions instead of acting, which the rig counts as a miss.
- Tool calling itself passed: valid call, valid arguments.

## Caveats (read before you copy anything)

- **One run per row, temperature 0.** No variance estimate. Differences under ~10
  points on 66 questions are noise.
- **Stock upstream build, not Pascal-patched.** No drift control against my patched build
  yet; the incumbent rows were measured on a different build.
- **The two CPU-expert layouts and the pool layout produced different text at
  temperature 0** on the same prompt. Likely different numeric paths (CPU vs GPU kernels),
  unconfirmed. Score one layout, don't mix.
- **Strict-JSON prompts come back wrapped in a code fence** on every layout. Expect it
  in tool-output parsing.
- **Context test = one needle.** See above.
- **Rig numbers are not comparable to the other models' rows** unless those are re-run
  with the same cap and thinking settings; I have not done that.

## Reproduce

1. Build current llama.cpp master beside your existing build (commands above).
2. Add the llama-swap entry, run `llama-swap -config config.yaml -validate`, restart,
   smoke-test with a one-line prompt. Send `chat_template_kwargs: {"enable_thinking": false}`
   for short answers, or they come back empty.
3. Read [Benchmark methodology](07-models-and-benchmarks.md#benchmark-methodology-copy-this)
   and submit your numbers with the [build report template](../templates/build-report.md).
