# 15 — Qwen4-35B-A3B: does a Q4 quant beat Q3_K_M on a 24 GB Pascal pool?

> **Update 2026-12-20:** the verdict below ("Q3_K_M stays the default") is
> superseded. A later same-session A/B put ISTA's IQ3_XXS in that seat (ties on
> quality, +32k context, -2.2 GB VRAM) and the Q3_K_M file is gone; see
> [12](12-model-shelf.md#qwen4-became-the-front-runner-by-tying-not-by-winning).
> The IQ4_XS-vs-Q3_K_M comparison itself is unchanged.

*Everything here is **[measured]** on my machine unless labeled otherwise.
Hardware: Tesla P100-PCIE-16GB + GTX 1070 8GB, served by llama-swap. Same stock
upstream llama.cpp build (`a274a39`) and the same flags as [13](13-qwen4-35b-a3b.md).
Single runs. Read the [caveats](#caveats-read-before-you-quote-anything) first.*

> **Verdict: no evidence that Q4 helps.** I tested Unsloth's `UD-IQ4_XS` against the
> `Q3_K_M` from [13](13-qwen4-35b-a3b.md) on retrieval, closed-book calibration and a
> code-generation bench. Everything tied within noise. IQ4_XS costs about 2 GiB more
> VRAM at similar context and gives up context headroom. **Q3_K_M stays the default.**
> What this does *not* test: long-horizon agent work or hard reasoning. See the limits.

## Why I ran it

[13](13-qwen4-35b-a3b.md) ended with "Qwen4 ties the incumbent; not an upgrade", on a
Q3 quant. The obvious objection: *Q3 is where a model gets dumber, so a tie at Q3 might
hide a win at Q4.* Unsloth publishes the only Q4 quants of this model that can fit a
24 GB pool, because they split the large per-layer embedding table into its own file:

| Quant | File 1 (the part that needs VRAM) |
|---|---|
| UD-Q3_K_XL | 19.4 GB |
| **UD-IQ4_XS** | **20.5 GB** |
| UD-IQ4_NL | 21.6 GB |
| UD-Q4_K_S | 22.7 GB |
| UD-Q4_K_M | 23.7 GB |
| UD-Q4_K_XL | 24.7 GB (too big for this pool) |

File 2 (the embedding table) is 11.5 GB for IQ4_XS. There are no smaller Q4 quants of
this model; I checked four major GGUF publishers.

I picked **IQ4_XS** because it leaves the most VRAM for context. `Q4_K_S` would have
left about 1.3 GB spare against about 3.5 GB (file arithmetic, before KV cache).

**A caveat on the choice:** IQ-quants use a different kernel path from K-quants, and
the P100 (`sm_60`) lacks the DP4A instruction that path likes (the 1070 has it). I expected a speed penalty. I did not see
one (below), but I only tested IQ4_XS, so I can't say the same for other i-quants.

**Files** (`unsloth/Qwen4-35B-A3B-GGUF`, folder `UD-IQ4_XS`):

| File | Bytes | sha256 |
|---|---|---|
| `...UD-IQ4_XS-00001-of-00002.gguf` | 20,516,282,464 | `513d029c8c267ee07c9d6742dd9958629bb73d4046604524ce3a6734b813120c` (**published hash; I did not verify my copy**: size matches, model loads and answers) |
| `...UD-IQ4_XS-00002-of-00002.gguf` | 11,520,258,240 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` (verified) |

## Serving it

No new build and no table-offload flags. Same stock `a274a39` build as the Q3 arm, same
flags, pointed at file 1 (llama.cpp finds file 2 itself). I added two llama-swap
entries:

```yaml
"qwen4-iq4xs-pool":            # f16 KV, 98k
  cmd: >
    /home/you/llama-cpp-qwen4/build/bin/llama-server
    -m /models/qwen4-iq4xs/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf
    --host 127.0.0.1 --port ${PORT} -ngl 99 --jinja --metrics --parallel 1 --no-warmup
    --tensor-split 16,8 -c 98304 -fa on --alias qwen4-iq4xs-pool
  ttl: 600
"qwen4-iq4xs-pool-q8kv":       # q8_0 KV, 131k
  cmd: >
    (same, but) -c 131072 --cache-type-k q8_0 --cache-type-v q8_0
```

Validate with `llama-swap -config config.yaml -validate` before restarting; a restart
unloads whatever is loaded, so check nothing is mid-run.

I did not start on a patched fork build. The fork I had was compiled for the P100 only
(`sm_60`) so it could not drive the two-card pool, and arm A ran on stock. Changing the
build and the quant at once would have ruined the A/B. Revisiting it with a `60;61`
fork build is a separate experiment.

## VRAM and context

Smoke load at 98k f16 (after one short prompt):

| | P100 | GTX 1070 |
|---|---|---|
| Used | 15,779 / 16,384 MiB | 7,151 / 8,192 MiB |

About 1.65 GiB spare across both cards. A ~540 MiB unrelated process was resident on
the P100 at the time, so real spare is a bit better than that. For comparison, the Q3
entry at 96k f16 used 13.7 + 6.4 GiB ([13](13-qwen4-35b-a3b.md#how-far-can-context-go));
IQ4_XS at 98k used about 22 GiB total. So the Q4 quant costs roughly **2 GiB more**
at similar context, and Q3 reached 160k f16 where I'd expect IQ4_XS to stop well short
(not measured: I only tested up to 131k).

Context ladder, same method as 13 (fresh load, prompt filled to ~90% of the window,
one passcode buried at the midpoint, temperature 0):

| Context | KV | Prompt | Recalled | Prefill | Decode | Spare VRAM |
|---|---|---|---|---|---|---|
| 98k | f16 | 88,160 | yes | 464 tok/s | 28.4 tok/s | ~1.6 GiB |
| 131k | q8_0 | 118,127 | yes | 358 tok/s | 16.5 tok/s | ~1.6 GiB |

Q3 reference from 13: 91.7k f16 prefill 448 / decode 27.0; 123k f16 prefill 352 /
decode 24.6. Prefill and decode at depth look the same as Q3 at similar depth. The
131k row also changed KV type, so don't read its slowdown as depth alone. I never ran
IQ4_XS above 131k, and one needle shows recall, not quality.

Short-prompt decode on the first smoke test was **39.2 tok/s**, in line with Q3's 38 to
39. No i-quant penalty showed up at short or long prompt length.

## Quality: same 66-question retrieval bench as 13

Thinking off, k=5, 1,500-token cap, temperature 0, 66 questions in each of two modes.
One run per row.

| | Q3_K_M | IQ4_XS |
|---|---|---|
| **RAG correct** | 54/66 | **56/66** |
| RAG hallucinated | 6 | 4 |
| RAG abstained / trap leaks | 17 / 0 | 18 / 0 |
| Retrieval hits | 47 | 47 |
| **Closed-book correct** | 7/66 | 6/66 |
| Closed-book hallucinated | 38 | **27** |
| Closed-book abstained | 27 | 37 |
| Decode | 39.0 tok/s | 40.1 to 40.3 tok/s |

- **RAG: a tie.** +2 questions is within the noise band (about ten points on a set this
  size). The only differences were two questions IQ4_XS got right and Q3 got wrong.
- **Closed-book: same correct count, different behavior.** IQ4_XS says "I don't know"
  more often and invents less (27 vs 38 fabrications). If your pipeline ever calls the
  model without retrieval, that is a real if modest advantage. It is calibration, not
  knowledge.
- **A trap in my own first run.** My first IQ4_XS pass used the harness default
  (thinking on), not `off`, so it wasn't comparable. It scored 55/66 RAG and **16/66
  closed-book**, with 361 completion tokens per answer against 74. That closed-book
  jump comes from thinking, not from the quant. Turning thinking off gave 6/66, matching
  Q3. Always check the thinking setting is the same on both arms before comparing.

## Code bench: 8 tasks x 6 attempts

My code bench scores generated artifacts with executable checks (a game, a site, a CLI
tool, a compose file, a Dockerfile, a deploy script, a repurposing task and a YAML
task). Both arms ran think off, temperature 0.6, top-p 0.95, top-k 20, 8,192-token cap,
6 attempts per task (48 attempts per arm).

| Task | IQ4_XS | Q3_K_M |
|---|---|---|
| g1 game | 2/6 | 2/6 |
| g2 site | 6/6 | 6/6 |
| g3 tool | 6/6 | 6/6 |
| h1 compose | 6/6 | 6/6 |
| h2 Dockerfile | 6/6 | 6/6 |
| h3 deploy script | **4/6** | 6/6 |
| h4 repurpose | 6/6 | 6/6 |
| h5 YAML | 6/6 | 6/6 |
| **Total** | **42/48** | **44/48** |

- **A tie.** The whole gap is two failures on the deploy-script task, both on the check
  that a name conflict must not touch an existing container. 2 vs 0 failures out of 6
  is not distinguishable from chance.
- **Same speed and length:** about 42 to 45 s and about 1,590 tokens per attempt; no
  attempt hit the token cap.
- **Where both fail:** the game task. Both arms mostly missed the "dash" mechanic in the
  spec (the dash checks), identically often. That is a model limit shared by both quants,
  not a quantization effect.
- **Most tasks are saturated (6/6)**, so the bench can't resolve a small quality gap.
  It would have caught a big loss at Q3, and it found none.

For scale: Gemma-4-26B-A4B scored 29/48 on this harness in an earlier session. Don't
read that as a verified ranking, because it ran in a different session on a different
build and the bench had a checker break in between (see below). The two Qwen4 arms are
only comparable to each other.

## What I conclude

| Test | Result |
|---|---|
| Retrieval (RAG), think off | 56 vs 54: tie |
| Closed-book | same correct; IQ4_XS better calibrated |
| Code bench | 42 vs 44: tie |
| Decode / prefill | no i-quant penalty seen |
| Cost | ~2 GiB more VRAM at similar context; shorter context ceiling |

Q3_K_M gives the same measured quality, more context headroom, and no extra download.
**I'm keeping Q3 as the default** and leaving IQ4_XS on disk until I need the space.

## Caveats (read before you quote anything)

- **Single run per row.** No variance estimate. Differences under about ten points on
  66 questions are noise; 2 of 48 on the code bench is noise.
- **The benches can't see what Q4 usually fixes.** Quantization damage tends to show on
  long-horizon agent work and hard reasoning first. My benches are retrieval over short
  sets and one-shot code generation. "No difference here" is weaker than "no difference".
- **Code bench visuals.** My earlier note in [12](12-model-shelf.md) says visual-task
  checks broke on 2026-12-02. The three visual tasks (game, site, tool) still run here
  and still discriminated between attempts, but I did not re-validate the checker, so
  the five non-visual tasks (h1 to h5: IQ4_XS 28/30, Q3 30/30) are the safer
  subset. The conclusion is the same on either subset.
- **IQ4_XS file 1 hash unverified** (see the files table).
- **Q3 not re-measured at 98k.** Context comparisons use the numbers from 13, taken at
  slightly different window sizes.
- **Thinking setting matters more than quant**, as shown above; keep it identical across
  arms.
- **Stock upstream build, not Pascal-patched**, as in 13.

## Reproduce

1. Build the stock llama.cpp side build from [13](13-qwen4-35b-a3b.md#it-needs-a-newer-llamacpp-than-mainline-had).
2. Download both `UD-IQ4_XS` files into one directory; check the hashes above.
3. Add the two llama-swap entries, validate, restart, smoke-test with one short prompt.
4. Run the benchmark steps from [07](07-models-and-benchmarks.md#benchmark-methodology-copy-this)
   with thinking **off** on both arms.
