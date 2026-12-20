# 16: Kmic-68's P100 fork: from speed A/B to the default for solo models

> **Update 2026-12-20:** the fork's Gemma-4-26B and Ornith-tools entries have
> been retired along with the Gemma-4-12B (earlier in December); the Gemma rows
> below are historical. The fork is still what serves the remaining P100-solo
> entries (Ornith-9B, gpt-oss-20b, Foundation-Sec). See
> [12](12-model-shelf.md#why-gemma-4-26b-left).

*Credit first: this chapter exists because of [Kmic-68](https://github.com/Kmic-68/llama.cpp) (Kaden),
who published a heavily tuned llama.cpp fork for the Tesla P100 under the MIT license. His docs are
unusually good: an optimization log, a build guide, a list of measurement traps, and a handoff file
written for coding agents. The speed below is his engineering. The measurements and the decisions
are mine.*

Same method as [chapter 11](11-patch-stack-harvest.md): find work aimed at this exact hardware,
read it, pin it, A/B it on my machine, and say what it did not prove. **[author]** marks claims from the
fork's own docs that I did not reproduce. **[measured]** is my bench (Tesla P100-PCIE-16GB + GTX 1070 8GB,
served by llama-swap, single runs unless stated).

> **Verdict.** On the P100 alone, the fork decodes about twice as fast as the build I was serving,
> and it did not lose coding accuracy beyond the noise of my test. Three models now run on it by
> default: Gemma-4-26B-A4B, Ornith-9B and Qwen3.5-9B. It is a P100-solo build and cannot serve the
> two-card pool. I skipped the perplexity gate. Read the [limits](#what-this-does-not-show) before
> quoting any number.

## What the fork is [author]

A long-running branch (`p100-optimizations`) on top of upstream llama.cpp with Pascal-specific CUDA work.
Its headline target is two matched P100s running a dense Qwen3.8-27B with its built-in MTP head, split
across both cards over a direct card-to-card (P2P) link. The author reports about 33 tok/s plain decode,
54 tok/s with MTP, and the full 262k context. Its MoE work (a Pascal tile GEMM for expert matmuls, short-row
IQ4_NL and q8_0 matvec, MoE CUDA graphs, chunked prefill for hybrid models) is in the same line.

## What does not carry over to a P100 + GTX 1070 pool

- **The tuning needs an sm_60-only build.** The fork's BUILD.md says its Pascal paths compile in only when
  the CUDA architecture list is exactly `60`. Add `61` for the 1070 and the tuning switches itself off. A
  pool binary cannot carry it, so the pool stays on the builds it already had.
- **The two-card tricks assume a matched pair.** Tensor split, the P2P AllReduce and the threaded MoE
  dispatch assume two identical cards with P2P. A 16 GB + 8 GB pool with a consumer card is neither.
- **P2P can hang or corrupt a mixed pair** [author]. I did not set the P2P variable anywhere.
- **Fork-only variables** (P2P, pre-Volta CUDA graphs, the speculative-decode knobs, `LLAMA_CKPT_USER_SPLIT`)
  do nothing on a mainline or TurboQuant build.
- **Do not take the q4_0 KV cache.** The fork uses it to reach 262k context, and its own data shows f16 KV
  decodes faster. If your context fits in f16, keep f16.

The fork is pinned to `2db901e` (the build recipe is [`bench/build-kmic.sh`](../bench/build-kmic.sh)).
The author has pushed more since; I have not tested it.

## Step 1: speed, Gemma-4-26B-A4B, P100 alone [measured]

UD-Q3_K_M, 64k context, flash attention on, temperature 0, three interleaved rounds, medians. Two
comparisons, because I first measured against the wrong baseline.

Against the builds already on the bench ([receipt 1](../bench/receipts/2026-12-05-kmic-fork-solo-abab.md)):

| Build | Prefill t/s | Decode t/s |
|---|---|---|
| mainline | 579.6 | 51.64 |
| mainline + dp4a | 673.0 | 53.60 |
| Kmic fork | 713.7 | 66.52 |

That earlier table left out the build I was actually serving, TurboQuant. Round two put it in
([receipt 2](../bench/receipts/2026-12-06-kmic-quality-gate.md)):

| Build | Prefill t/s | Decode t/s |
|---|---|---|
| TurboQuant (what I served) | 337.3 | 49.43 |
| TurboQuant + [chapter 11](11-patch-stack-harvest.md) patch stack | 671.3 | 65.26 |
| Kmic fork | 714.7 | 66.49 |

Against what I served, the fork is +35% decode and +112% prefill. Against my own patch stack from chapter 11
it is +2% decode and +6% prefill. So most of the gain over production was something I had already
found; the fork matches it and then adds a little. My read is that the speed comes from kernels (the dp4a
fallback and the Pascal matvec work) and not from flags, but I did not isolate that.

## Step 2: quality [measured]

Chapter 11 found that a fast patch family cost real coding accuracy on this same model, so speed alone
did not move the seat. The codebench is eight tasks: h1 to h5 are harness tasks (compose files,
Dockerfiles, deploys, container repurposing, YAML), and g1 to g3 are visual tasks (a game, an interactive
site, an HTML tool) checked in headless Chrome. Six attempts per task, 48 attempts per arm, thinking
off, temperature 0.6.

Gemma-4-26B-A4B, TurboQuant versus fork:

| Task group | TurboQuant | Fork |
|---|---|---|
| h1 to h5 (30 attempts) | 17 | 17 |
| g1 to g3 (18 attempts) | 12 | 15 |
| Combined (48) | 29 | 32 |

A tie on the harness tasks and a small lead on the visual ones. Six attempts per task cannot separate a
3-attempt gap from noise, so the honest reading is "no loss found," not "the fork is better."

The tie matters because of chapter 11. The patch stack that matches the fork's speed lost on the same
harness tasks there (12/15 production versus 8/15 patch stack, at three attempts per task and on an
earlier date, so not a controlled comparison). The fork reached that speed without that loss on this test.

**A checker bug nearly voided the visual half.** The checker timed out when I first ran the visual tasks.
The cause was in my setup: the Chrome wrapper the checker launches re-executed itself in a loop, so no
page rendered. I fixed the wrapper and re-ran the visual tasks. This is probably the break chapter 11
describes, where the reference solution itself started failing; I did not prove it. If you build a
browser-checked benchmark, test the checker against a known-good page before you trust any score.

### The perplexity gate was waived

The plan included a perplexity comparison against a mainline reference build. That build would have
rebuilt the libraries that serve production, so the safety guard in my script refused to run it, and I
chose to waive the gate rather than rebuild. Codebench is therefore the only quality evidence here.
Perplexity would catch small numerical drift that a coding test cannot see. Treat that as a hole.

## Step 3: a default for solo models, and the role names

The rule I set before looking at data: **the fork becomes the default build for a P100-solo model only if
it scores at least the live build minus 5 of 48 attempts on that model's own codebench.** The smoke test
(loads, answers, decode not slower) is a gate to run the codebench, not a substitute for it.

Gemma-4-26B-A4B passed and moved first. The seat names are now roles: `gemma-26b-fast` and
`gemma-26b-code` are llama-swap aliases for the fork-backed entries, and the old build stays reachable
as `-tq` so a rollback is one name change.

### The small models

Smoke test first. Same prompt, temperature 0, two interleaved rounds, live build versus fork:

| Model | Decode t/s, live build | Decode t/s, fork | Smoke result |
|---|---|---|---|
| Gemma-4-12B | 17.2 | 38.4 | pass |
| Qwen3-14B | 22.0 | 48.1 | pass |
| Qwen3.5-9B | 33.5 | 73.1 | pass |
| Ornith-9B | 31.0 | 68.8 | pass |
| Ornith-tools | 32.8 | 74.1 | pass |
| Foundation-Sec-8B | 36.9 | 80.7 | **failed the answer check** |
| Ling-3.0-tiny | 104.0 | 115.7 | **failed the answer check**, only +11% |

I did not diagnose the two failures. Foundation-Sec stays where it is; Ling-tiny gains too little to
bother. Then the five-model codebench, full passes out of 48 and average share of checks passed, live
build to fork:

| Model | Full passes | Avg checks | Verdict |
|---|---|---|---|
| Qwen3-14B | 5 to 6 | 77% to 76% | pass |
| Qwen3.5-9B | 6 to 8 | 76% to 77% | pass, promoted |
| Ornith-9B | 10 to 11 | 70% to 82% | pass, promoted |
| Ornith-tools | 8 to 7 | 74% to 70% | pass, **held** |

All four are inside the rule. Ornith-tools is the one I held back: it was the only model where a single
task dropped clearly (`h4_repurpose`, 3 of 6 to 1 of 6), and a 2-attempt move on six tries is exactly the
kind of thing I cannot call noise or signal. One of Ornith-9B's live attempts was cut off by a length
limit and none of the fork's were, which flatters the fork slightly. Gemma-4-12B was left out of the
codebench because its thinking-off configuration does not exist on the fork yet, so it has a speed
number and no quality number.

Qwen3-14B passed too, but I removed it from the shelf afterwards to free disk space, so it is not
served on the fork.

## What this does not show

- **These scores sit near the floor.** Small models passed 6 to 11 of 48. The test only detects large
  drops, and a hidden 3-point loss would not show. It measures code generation, not chat or tool use.
- **No perplexity.** Waived, as above.
- **The visual judge was not run.** The visual scores are pass/fail checks only.
- **Thinking-on quality** of the Gemma seat was not measured; the codebench ran thinking off.
- **Speed is one short prompt** for the small models and three rounds for Gemma-26B. Long-context decode
  on the fork is untested for everything except Gemma-26B at 64k.
- **Ornith-9B's vision path** and its 192k context were not exercised on the fork. The codebench is text only.
- **The author's headline numbers** (dense 27B on two P100s) are his, on a rig I do not have.

## What to copy

If you run a P100 by itself, build the fork sm_60-only from a pinned commit and A/B it against your
current build on your own model. Cool the cards before each run, interleave the builds, generate at least
512 tokens for decode numbers, and put your actual serving build in the comparison. I skipped that last
one the first time and my first table flattered the fork.

## How this repo credits adapted work

When this bench adapts someone else's configuration, patch or fork, the entry carries the upstream URL,
the pinned commit, the license and what was and was not measured, in
[`bench/manifest.yaml`](../bench/manifest.yaml) and a receipt. The author is named in the README credits.
The measurements are mine and the engineering is theirs.
