# Receipt: Kmic-68 P100 fork, quality gate and promotion run

- Date: 2026-12-05 to 2026-12-06
- Fork: [Kmic-68/llama.cpp](https://github.com/Kmic-68/llama.cpp), branch `p100-optimizations`, commit
  `2db901e8d` (MIT), built sm_60 only ([`bench/build-kmic.sh`](../build-kmic.sh)). Run on the P100 alone
  (`CUDA_VISIBLE_DEVICES=0`).
- Follows [receipt 1](2026-12-05-kmic-fork-solo-abab.md), which compared the fork with mainline builds only.

## What was run

1. **Speed round 2**: production TurboQuant build versus the chapter 11 patch stack versus the fork,
   Gemma-4-26B-A4B UD-Q3_K_M, 64k, flash attention on, temperature 0, 3 interleaved rounds.
2. **Codebench, Gemma-4-26B-A4B**: h1 to h5 harness tasks and g1 to g3 visual tasks, k=6 attempts per task,
   thinking off, temperature 0.6. TurboQuant 29/48, fork 32/48 (harness 17/30 versus 17/30, visual 12/18
   versus 15/18).
3. **Smoke test, other solo models**: load, answer the same prompt, decode not slower than 95% of the live
   build. Two interleaved rounds. Quality is not tested by this step.
4. **Codebench, four small models**: same eight tasks, k=6, 48 attempts per arm. Rule set before running:
   the fork passes if it scores at least the live build minus 5 of 48.

## Not run

- **Perplexity.** Waived by me. The reference build would have rebuilt the libraries that serve
  production, and the script's guard refused to do it.
- **Visual judge.** The visual tasks have a pass/fail checker only.
- **Thinking-on quality** of the Gemma seat.

## Codebench, small models (full passes of 48, average share of checks passed)

| Model | Live build | Fork | Rule (fork >= live - 5) |
|---|---|---|---|
| Qwen3-14B | 5, 77% | 6, 76% | pass |
| Qwen3.5-9B | 6, 76% | 8, 77% | pass |
| Ornith-9B | 10, 70% | 11, 82% | pass (one live attempt was cut off by a length limit) |
| Ornith-tools | 8, 74% | 7, 70% | pass; held anyway, one task fell from 3/6 to 1/6 |

Scores sit near the floor, so only large drops are detectable.

## Raw output: speed round 2 (verbatim)

```
kmic A/B round 2 vs PRODUCTION + merged stack  gemma-4-26B-A4B UD-Q3_K_M, P100 solo, 64k, fa on, temp 0, interleaved x3

r1 gemma-4-26b-a4b-solo             prefill 337.3 t/s (n=1528)  decode 49.44 t/s (n=512)  gpu[t,sm,W] pre=39, 1328, 38.26 post-pf=44, 1328, 56.31 post-gen=48, 1328, 57.49
r1 gemma-4-26b-a4b-solo-mp          prefill 670.2 t/s (n=1528)  decode 65.18 t/s (n=512)  gpu[t,sm,W] pre=40, 1189, 32.97 post-pf=46, 1328, 57.70 post-gen=48, 1328, 59.14
r1 gemma-4-26b-a4b-solo-kmic        prefill 714.7 t/s (n=1528)  decode 66.49 t/s (n=512)  gpu[t,sm,W] pre=41, 1189, 33.23 post-pf=45, 1328, 90.83 post-gen=48, 1328, 61.02
r2 gemma-4-26b-a4b-solo             prefill 337.6 t/s (n=1528)  decode 49.42 t/s (n=512)  gpu[t,sm,W] pre=42, 1328, 39.44 post-pf=47, 1328, 62.67 post-gen=51, 1328, 62.90
r2 gemma-4-26b-a4b-solo-mp          prefill 672.3 t/s (n=1528)  decode 65.37 t/s (n=512)  gpu[t,sm,W] pre=42, 1189, 33.46 post-pf=47, 1328, 55.82 post-gen=49, 1328, 56.95
r2 gemma-4-26b-a4b-solo-kmic        prefill 712.7 t/s (n=1528)  decode 66.45 t/s (n=512)  gpu[t,sm,W] pre=42, 1189, 33.23 post-pf=46, 1328, 57.43 post-gen=49, 1328, 62.18
r3 gemma-4-26b-a4b-solo             prefill 337.3 t/s (n=1528)  decode 49.43 t/s (n=512)  gpu[t,sm,W] pre=42, 1328, 39.44 post-pf=48, 1328, 61.73 post-gen=52, 1328, 64.06
r3 gemma-4-26b-a4b-solo-mp          prefill 671.3 t/s (n=1528)  decode 65.26 t/s (n=512)  gpu[t,sm,W] pre=42, 1189, 33.46 post-pf=47, 1328, 55.54 post-gen=49, 1328, 60.54
r3 gemma-4-26b-a4b-solo-kmic        prefill 715.7 t/s (n=1528)  decode 66.51 t/s (n=512)  gpu[t,sm,W] pre=42, 1189, 33.46 post-pf=47, 1328, 59.83 post-gen=49, 1328, 62.86

MEDIANS
gemma-4-26b-a4b-solo             prefill 337.3 t/s   decode 49.43 t/s   (n=3)
gemma-4-26b-a4b-solo-mp          prefill 671.3 t/s   decode 65.26 t/s   (n=3)
gemma-4-26b-a4b-solo-kmic        prefill 714.7 t/s   decode 66.49 t/s   (n=3)

GREEDY OUTPUT CHECK (round 1, same prompt, first 160 chars each; differences in low-order digits are expected across builds)
--- gemma-4-26b-a4b-solo
The first twelve prime numbers are: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, and 37.  By definition, a prime number must have exactly two distinct positive divis
--- gemma-4-26b-a4b-solo-mp
The first twelve prime numbers are: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, and 37.  By definition, a prime number must have exactly two distinct positive divis
--- gemma-4-26b-a4b-solo-kmic
The first twelve prime numbers are: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, and 37.  By definition, a prime number must have exactly two distinct positive divis

DONE
```

## Raw output: smoke test (verbatim)

```
kmic step 4 - seat checks + smoke of fork vs live build on the other P100-solo models; 2 rounds interleaved, temp 0

--- SEAT CHECKS (repointed entries must load and answer)
seat gemma-4-26b-a4b-solo               OK   decode=66.3  
seat gemma-26b-fast                     OK   decode=66.3  
seat gemma-26b-code                     OK   decode=66.2  
seat gemma-4-26b-a4b-solo-nothink       OK   decode=66.2  
seat gemma-4-26b-a4b-solo-tq            OK   decode=50.1  

--- SMOKE (live build vs fork)
r1 gemma-4-12b-it               prefill 267.9 t/s  decode 17.48 t/s
r1 gemma-4-12b-it-kmic          prefill 429.5 t/s  decode 38.43 t/s
r1 qwen3-14b                    prefill 231.1 t/s  decode 21.95 t/s
r1 qwen3-14b-kmic               prefill 429.8 t/s  decode 48.13 t/s
r1 qwen3.5-9b                   prefill 423.0 t/s  decode 33.5 t/s
r1 qwen3.5-9b-kmic              prefill 751.9 t/s  decode 73.0 t/s
r1 ornith-1.5-9b                prefill 441.0 t/s  decode 30.19 t/s
r1 ornith-1.5-9b-kmic           prefill 759.2 t/s  decode 68.77 t/s
r1 ornith-tools                 prefill 421.8 t/s  decode 33.3 t/s
r1 ornith-tools-kmic            prefill 745.3 t/s  decode 74.1 t/s
r1 foundation-sec-8b            prefill 457.0 t/s  decode 36.88 t/s
r1 foundation-sec-8b-kmic       prefill 729.8 t/s  decode 80.58 t/s
r1 ling-3.0-tiny                prefill 1430.5 t/s  decode 104.14 t/s
r1 ling-3.0-tiny-kmic           prefill 1786.5 t/s  decode 115.8 t/s
r1 prismagent-9b                LOAD/ASK ERROR HTTP Error 500: Internal Server Error
r1 prismagent-9b-kmic           prefill 757.3 t/s  decode 75.0 t/s
r2 gemma-4-12b-it               prefill 276.3 t/s  decode 16.89 t/s
r2 gemma-4-12b-it-kmic          prefill 430.5 t/s  decode 38.43 t/s
r2 qwen3-14b                    prefill 230.5 t/s  decode 21.95 t/s
r2 qwen3-14b-kmic               prefill 427.8 t/s  decode 48.11 t/s
r2 qwen3.5-9b                   prefill 422.8 t/s  decode 33.49 t/s
r2 qwen3.5-9b-kmic              prefill 730.9 t/s  decode 73.11 t/s
r2 ornith-1.5-9b                prefill 441.6 t/s  decode 31.79 t/s
r2 ornith-1.5-9b-kmic           prefill 738.4 t/s  decode 68.8 t/s
r2 ornith-tools                 prefill 422.1 t/s  decode 32.21 t/s
r2 ornith-tools-kmic            prefill 751.2 t/s  decode 74.11 t/s
r2 foundation-sec-8b            prefill 456.8 t/s  decode 36.89 t/s
r2 foundation-sec-8b-kmic       prefill 729.8 t/s  decode 80.78 t/s
r2 ling-3.0-tiny                prefill 1430.5 t/s  decode 103.85 t/s
r2 ling-3.0-tiny-kmic           prefill 1801.5 t/s  decode 115.51 t/s
r2 prismagent-9b                LOAD/ASK ERROR HTTP Error 500: Internal Server Error
r2 prismagent-9b-kmic           prefill 762.4 t/s  decode 74.99 t/s

--- VERDICT (smoke only: loads, answers the prime question, decode not slower than 95%% of live). Quality is NOT tested here.
gemma-4-12b-it       PASS  decode x2.24  prefill x1.58  answer_ok=True  (live 272.1/17.2 -> fork 430.0/38.4 pf/dec)
qwen3-14b            PASS  decode x2.19  prefill x1.86  answer_ok=True  (live 230.8/22.0 -> fork 428.8/48.1 pf/dec)
qwen3.5-9b           PASS  decode x2.18  prefill x1.75  answer_ok=True  (live 422.9/33.5 -> fork 741.4/73.1 pf/dec)
ornith-1.5-9b        PASS  decode x2.22  prefill x1.70  answer_ok=True  (live 441.3/31.0 -> fork 748.8/68.8 pf/dec)
ornith-tools         PASS  decode x2.26  prefill x1.77  answer_ok=True  (live 421.9/32.8 -> fork 748.3/74.1 pf/dec)
foundation-sec-8b    FAIL  decode x2.19  prefill x1.60  answer_ok=False  (live 456.9/36.9 -> fork 729.8/80.7 pf/dec)
ling-3.0-tiny        FAIL  decode x1.11  prefill x1.25  answer_ok=False  (live 1430.5/104.0 -> fork 1794.0/115.7 pf/dec)
prismagent-9b        FAIL  decode x0.00  prefill x0.00  answer_ok=True  (live 0.0/0.0 -> fork 759.9/75.0 pf/dec)

DONE
```
