# 12 — The model shelf: what runs on this bench, with numbers

*Everything in this chapter is **[measured]** on my machine unless labeled
otherwise. Hardware: Tesla P100-PCIE-16GB + GTX 1070 8GB, served by
llama-swap — one endpoint, one model loaded at a time, models swap on request.
[Patch stack experiments](11-patch-stack-harvest.md) are covered separately.*

## The shelf

Seven models plus the embedder, as of 2026-12-20. Speeds are single-stream decode
on this bench. The December cleanup retired ten models in three rounds
(Qwen3.8-27B and Inkling-2-Mini; Qwen3.5-9B, Gemma-4-12B and Qwen3.6-35B-A3B;
then Gemma-4-26B, Ling-3.0-tiny, Nemotron-Lightning-30B, Ternary-Nemotron and
Ornith-tools) and swapped the Qwen4 quant. Their scores stay in the scoreboard
below; the files are gone.

| Model | Size on disk | Runs on | Role | Measured |
|---|---|---|---|---|
| Qwen4-35B-A3B, ISTA GSQ-RCO IQ3_XXS | 15.5 GB + 21.8 GB n-gram table | pool (both GPUs), **192k ctx** | **front runner**; best all-rounder on the codebench; the fallback model for my agent stack | ~38 tok/s; ~23 tok/s at 117k depth; needle found at 175k. See [13](13-qwen4-35b-a3b.md), [15](15-qwen4-iq4xs-vs-q3.md) |
| Muse Glimmer 1.5 30B, Meta INT4 Q4_K | 15.7 GB | pool, 128k or 256k ctx | **slow quality arm** for walk-away work; dense, so not a daily driver | 12.6 tok/s short; 10.8 at 109k depth; 10.1 at 218k depth |
| Ornith-1.5-35B-A3B | 21.7 GB (+0.9 GB projector) | pool, 96k ctx | daily driver #2; the 64k model my agent stack requires | ~45.8 tok/s [measured 2026-12-06] |
| Ornith-1.5-9B | 6.6 GB (+0.9 GB projector) | P100 solo, 192k ctx (Kmic fork) | multimodal (vision projector) | 68.3 tok/s on the fork [measured]; vision path and 192k ctx on the fork not yet tested |
| gpt-oss-20b | 11.7 GB (Q5_K_M) | P100 solo | small reasoning model, fast turns | [unmeasured in this revision] |
| Foundation-Sec-1.1-8B-Instruct | 4.9 GB | P100 solo, 8k | security triage judge | ~5.9 s/finding [measured] |
| Foundation-Sec-8B (base) | 4.9 GB | P100 solo, 8k | previous triage judge, superseded by the Instruct; kept only until removed | 2–8 s/finding [measured] |
| nomic-embed-text | 0.3 GB | P100 | retrieval embedder (always warm) | — |

The shelf volume is 190 GB; about 105 GB is used and 85 GB is free.

## Qwen4 became the front runner by tying, not by winning

The Q3_K_M quant that held the Qwen4 seat since early December lost it to ISTA's
IQ3_XXS on a re-run, same session, thinking off, same sampling:

| | Q3_K_M | ISTA IQ3_XXS |
|---|---|---|
| Retrieval bench, correct (66 questions) | 54 | 55 |
| Closed-book hallucinations | 35 | 19 |
| Codebench 8×6 | 41/48 (fresh control; 44 on 12-06) | 44/48 |
| Decode | 38.3 tok/s | 38.1 tok/s |
| VRAM at 128k (P100 / 1070) | 14.7 / 6.9 GB | 12.5 / 6.2 GB |
| Largest context tested | ~160k | **192k** (needle found at 175k) |

The codebench gap is inside noise: Q3_K_M scored 41 and 44 on two runs of the
same file. The swap was made for context headroom (+32k) and 2.2 GB of VRAM, not
for a quality win. Caveats: every row is a single run; the 192k result is one
needle; the n-gram table is the Q8_0 file because the BF16 one (41 GB) does not
fit the shelf, and the authors have not benchmarked Q8_0 **[unverified]**.

## Glimmer: smarter on correctness, much slower

Meta's Muse Glimmer 1.5 (30B dense, Apache-2.0) was added as a quality ceiling.
It cannot turn reasoning off; the template takes `reasoning_effort` of low,
medium, high or xhigh, defaulting to xhigh. The bench arm uses `low` with a 16k
token budget.

| Arm | Codebench 8×6 | Game | Site | Tool | Deploy | Avg attempt | Visual judge mean |
|---|---|---|---|---|---|---|---|
| Glimmer 1.5 Q4_K, effort low | **46/48** | 6/6 | 5/6 | 6/6 | 5/6 | 131 s | 6.8 |
| Qwen4 ISTA IQ3_XXS | 44/48 | 3/6 | 6/6 | 6/6 | 5/6 | 47 s | **8.1** |

- The 2-point gap is inside noise. Glimmer's one clear win is the game task
  (6/6 against 3/6).
- On looks, Glimmer is behind: its dashboard page passed every check and scored
  5.0 of 10 from the visual judge (one best attempt per page, two samples; treat
  gaps under ~1 point as noise).
- It pays for that with time: about 2.8× the wall-clock per attempt, 138 tok/s
  prefill, and 10 tok/s decode at depth. A 109k-token needle takes 13 minutes;
  a 218k one takes 34. It finds both.
- Verdict: a second opinion for jobs where I'll walk away, not a seat.

## Why Gemma-4-26B left

It held the coding seat from 2026-11-24 to 2026-12-20 on an 18/24 win over a
dedicated coding model. The fresh 8×6 re-run (thinking off, Kmic fork, P100
solo) scored **33/48**: fine at pages (site 6/6, game 4/6, tool 5/6, compose
6/6) and fast (31 s per attempt), but **0/6 on the deploy task and 1/6 on YAML**
— the ops tasks closest to my real work. Qwen4 does the same page tasks with a
better visual score and wins on deploy and YAML. Earlier same-file runs show
how sensitive that arm is to serving choices: the pool entry with thinking on
scored 25/48 because 17 of 48 attempts hit the 8,192-token cap mid-reasoning —
truncation, not wrong answers — and that run is not used anywhere.

The Gemma serving-variant lab (the same GGUF served five ways to isolate build
and flag effects) is how the [patch-stack gains](11-patch-stack-harvest.md) and
the [Kmic fork](16-kmic-p100-fork.md) were measured cleanly. Those chapters
remain accurate as history; the entries they name are retired.

## The initial measured run (Oct–Nov) — what earned a seat and what didn't

- 35B-class MoE models (3B active) are the sweet spot for a 24 GB pool:
  ~38–47 tok/s across four families, all Q3/Q4-class quants.
- **Dense 27B-class does not work here for daily use**: Qwen3.8-27B ran
  ~10 tok/s with broken tool output — pulled from the shelf [measured]. Glimmer
  (dense 30B) lands at the same speed, which is why it is a slow arm only.
- A dedicated coding model (Tiel-Coder-35B-A3B) lost its seat to Gemma-4-26B in
  a head-to-head codebench (10/24 vs 18/24) — the generalist won [measured].
- MoE routing: the 30B-A3B class ran 49/49 layers on GPU with zero CPU
  fallback at Q4_K_M — the pool fits ~21 GB models with 96k context.

## Codebench scoreboard

Two shapes. **8 tasks × 6 attempts** (December) is the current one; the 8×3
table below it is from November and is kept as history. They are not directly
comparable, and a 2-point gap on the 8×6 is noise.

### 8×6 (2026-12-06 to 2026-12-20)

| Model | Score | Note |
|---|---|---|
| Muse Glimmer 1.5 Q4_K (effort low) | **46/48** | slow; best on game and deploy correctness |
| Qwen4 ISTA IQ3_XXS | 44/48 | front runner; best visual mean |
| Qwen4 UD-IQ4_XS | 42/48 | tied the Q3_K_M quant; removed |
| Qwen4 Q3_K_M (fresh control) | 41/48 | 44/48 on 12-06; removed |
| Gemma-4-26B-A4B, no-think, Kmic fork | 33/48 | 0/6 deploy, 1/6 YAML; retired |

### 8×3 (2026-11-23 to 2026-11-24)

From the November runs — all **pre-dating** a checker-environment break on
2026-12-02 (see [11](11-patch-stack-harvest.md)), so these numbers are valid:

| Model | Score | Note |
|---|---|---|
| Gemma-4-26B-A4B (pool) | 18/24 | was the local champion; retired |
| Qwen3.6-35B-A3B | 16/24 | removed |
| Gemma-4-12B | 12/24 | removed |
| Ornith-35B | 12/24 | on the shelf; re-scored 12/24 on 12-02, with its 9 visual points void |
| Flint (thinking) | 11/24 | removed |
| Tiel-Coder-35B | 10/24 | retired: lost to Gemma |
| Qwen3.5-9B | 5/24 | removed |
| Ornith-tools | 4/24 | retired |
| Flint (no-think) | 4/24 | thinking flag matters; removed |
| Qwen3-14B | 3/24 | removed |
| Ornith-9B | 2/24 | on the shelf as the multimodal arm |
| Ling-3.0-tiny | 0/24 | **harness limit**, not a model verdict — agentic-trained looped architectures break single-shot harnesses by design; retired |
| *cloud refs:* muse-spark-1.3 / haiku-5.5 / deepseek-v4.1 / glm-5.3 | 24 / 23 / 21 / 20 | what local models are chasing |

The fork quality gate in [16](16-kmic-p100-fork.md) used a different set (five
harness tasks and three visual ones, six attempts each), so its scores are not
comparable to these tables. It compared the live build and the fork on the same
tasks, which is what the promotion rule needed.

## Honest limits

- Speeds marked [unmeasured] have no paired run yet; codebench scores marked
  "void" measure a broken checker, not the model.
- Every December A/B row is a single run. The Qwen4 and Glimmer scores are close
  enough that I would not rank them on this data; the speed and context gaps are
  large and real.
- One model loads at a time; a swap costs a cold start from disk (Glimmer takes
  about 90 s; the 21.7 GB Ornith about a minute).
- Glimmer's visual judge column rests on two samples per page.
- Model sources are public GGUF repos; the two Foundation-Sec judges are Cisco's
  Foundation-Sec (Apache-2.0 base, Llama 3.1 Community License for the Instruct
  lineage — checked before publishing). Glimmer is Apache-2.0.
