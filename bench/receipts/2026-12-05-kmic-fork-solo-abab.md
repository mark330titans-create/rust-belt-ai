# Receipt — Kmic-68 P100 fork vs mainline builds, P100 solo, interleaved A/B

- Date: 2026-12-05
- Fork under test: [Kmic-68/llama.cpp](https://github.com/Kmic-68/llama.cpp), branch
  `p100-optimizations`, commit `2db901e8d` (MIT). Built **sm_60 only**, with the fork's own
  recommended flags — see [`bench/build-kmic.sh`](../build-kmic.sh).
- Compared against two builds already serving on the bench, same machine, same model file:
  - `mainline` — upstream llama.cpp, sm_60
  - `mainline + dp4a` — upstream plus the [dp4a fallback patch](../../docs/10-patches-dp4a-sm60.md), sm_60
- Model: Gemma-4-26B-A4B (MoE, ~3B active) UD-Q3_K_M, P100 alone (the fork's server was started with the GTX 1070
  hidden via `CUDA_VISIBLE_DEVICES`), `-c 65536 -fa on`, temperature 0, prompt cache off.
- Workload: ~1.5k-token prefill (n=1528) and a 512-token decode, taken from the server's own
  timings block. Each round loads each model fresh (that load request is discarded), waits 30 s,
  measures, then cools 60 s before the next build. Order interleaved, 3 rounds.
- Cards were not throttling: the SM clock read 1328 MHz after load for every build, GPU temperature 38-50 C across the run, power up to about 65 W. The clocks matched across builds, so the fork's lead is not a cooling artifact.

## Medians (3 rounds)

| Build | Prefill t/s | Decode t/s |
|---|---|---|
| mainline | 579.6 | 51.64 |
| mainline + dp4a | 673.0 | 53.60 |
| **Kmic fork** | **713.7** | **66.52** |

Fork vs mainline + dp4a: **+24% decode, +6% prefill.** Fork vs plain mainline: +29% decode, +23% prefill.
Decode spread across the 3 rounds: fork 0.18 t/s, dp4a 0.13, mainline 0.62 (round 1 was the low one). Prefill spread was under 2.5% for every build.

## All rounds

| Round | Build | Prefill t/s | Decode t/s |
|---|---|---|---|
| 1 | gemma-4-26b-a4b-solo-ml | 578.5 | 51.02 |
| 1 | gemma-4-26b-a4b-solo-ml-dp4a | 673.0 | 53.6 |
| 1 | gemma-4-26b-a4b-solo-kmic | 704.0 | 66.59 |
| 2 | gemma-4-26b-a4b-solo-ml | 580.4 | 51.64 |
| 2 | gemma-4-26b-a4b-solo-ml-dp4a | 673.1 | 53.69 |
| 2 | gemma-4-26b-a4b-solo-kmic | 715.0 | 66.41 |
| 3 | gemma-4-26b-a4b-solo-ml | 579.6 | 51.64 |
| 3 | gemma-4-26b-a4b-solo-ml-dp4a | 670.7 | 53.56 |
| 3 | gemma-4-26b-a4b-solo-kmic | 713.7 | 66.52 |

## What this does not show

- **No quality check yet.** Speed only. The previous patch family cost measurable coding accuracy on
  this same model ([chapter 11](../../docs/11-patch-stack-harvest.md)), so a fast fork is not a
  safe fork until perplexity and the coding benchmark are run. The greedy answer to a short
  prompt matched the other two builds (one extra colon), which proves very little.
- **One model, one card, one context size.** Nothing here speaks for dense models, other MoEs,
  or the P100 + GTX 1070 pool.
- **The pool is out of reach** for this build: sm_60-only means the 1070 cannot run it.
- Not compared against the production TurboQuant build, which earlier receipts used as the base.
- The fork's own headline numbers (dense 27B on two P100s) are the author's and were **not**
  reproduced here.

## Raw output (verbatim from the harness)

```
kmic A/B  gemma-4-26B-A4B UD-Q3_K_M, P100 solo, 64k, fa on, temp 0, interleaved x3

r1 gemma-4-26b-a4b-solo-ml          prefill 578.5 t/s (n=1528)  decode 51.02 t/s (n=512)  gpu[t,sm,W] pre=38, 1189, 32.53 post-pf=43, 1328, 48.50 post-gen=46, 1328, 57.26
r1 gemma-4-26b-a4b-solo-ml-dp4a     prefill 673.0 t/s (n=1528)  decode 53.6 t/s (n=512)  gpu[t,sm,W] pre=40, 1189, 32.99 post-pf=45, 1328, 43.24 post-gen=48, 1328, 59.35
r1 gemma-4-26b-a4b-solo-kmic        prefill 704.0 t/s (n=1528)  decode 66.59 t/s (n=512)  gpu[t,sm,W] pre=41, 1189, 32.99 post-pf=45, 1328, 57.49 post-gen=48, 1328, 59.35
r2 gemma-4-26b-a4b-solo-ml          prefill 580.4 t/s (n=1528)  decode 51.64 t/s (n=512)  gpu[t,sm,W] pre=41, 1189, 33.23 post-pf=46, 1328, 46.82 post-gen=49, 1328, 65.73
r2 gemma-4-26b-a4b-solo-ml-dp4a     prefill 673.1 t/s (n=1528)  decode 53.69 t/s (n=512)  gpu[t,sm,W] pre=41, 1189, 33.23 post-pf=47, 1328, 58.66 post-gen=50, 1328, 62.38
r2 gemma-4-26b-a4b-solo-kmic        prefill 715.0 t/s (n=1528)  decode 66.41 t/s (n=512)  gpu[t,sm,W] pre=42, 1189, 33.23 post-pf=46, 1328, 59.40 post-gen=49, 1328, 61.49
r3 gemma-4-26b-a4b-solo-ml          prefill 579.6 t/s (n=1528)  decode 51.64 t/s (n=512)  gpu[t,sm,W] pre=41, 1189, 32.99 post-pf=47, 1328, 58.66 post-gen=50, 1328, 61.46
r3 gemma-4-26b-a4b-solo-ml-dp4a     prefill 670.7 t/s (n=1528)  decode 53.56 t/s (n=512)  gpu[t,sm,W] pre=42, 1189, 33.47 post-pf=47, 1328, 61.98 post-gen=50, 1328, 63.82
r3 gemma-4-26b-a4b-solo-kmic        prefill 713.7 t/s (n=1528)  decode 66.52 t/s (n=512)  gpu[t,sm,W] pre=42, 1189, 33.23 post-pf=46, 1328, 58.66 post-gen=49, 1328, 60.78

MEDIANS
gemma-4-26b-a4b-solo-ml          prefill 579.6 t/s   decode 51.64 t/s   (n=3)
gemma-4-26b-a4b-solo-ml-dp4a     prefill 673.0 t/s   decode 53.60 t/s   (n=3)
gemma-4-26b-a4b-solo-kmic        prefill 713.7 t/s   decode 66.52 t/s   (n=3)

GREEDY OUTPUT CHECK (round 1, same prompt, first 160 chars each; differences in low-order digits are expected across builds)
--- gemma-4-26b-a4b-solo-ml
The first twelve prime numbers are 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, and 37.  By definition, a prime number must have exactly two distinct positive diviso
--- gemma-4-26b-a4b-solo-ml-dp4a
The first twelve prime numbers are 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, and 37.  By definition, a prime number must have exactly two distinct positive diviso
--- gemma-4-26b-a4b-solo-kmic
The first twelve prime numbers are: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, and 37.  By definition, a prime number must have exactly two distinct positive divis

DONE
```
