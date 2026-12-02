# Receipt — merged stack (mainline 94f3af3d0 + 7 qr0n patches + dp4a), P100 solo ABAB

- Date: 2026-12-02
- Build: ggml-org/llama.cpp @ 94f3af3d0 + qr0n patches 0001/0002/0003/0007/0008/
  0014/0017 (ported, each behind its own commit) + Strata dp4a (body-hash
  verified). Dual-arch 60;61 build.
- Harness: identical to the 2026-12-01 receipt (same prompt, same flags, ABAB,
  medians of 2 runs per arm).

## Gemma-4-26B-A4B (MoE) — the headline

| Metric | TurboQuant (production) | Merged stack | Change |
|---|---|---|---|
| Prefill, 12k prompt | 328 t/s | **656 t/s** | **+100%** |
| Prefill, short | 106 t/s | 171 t/s | +61% |
| Decode (256 tok) | 49.7 t/s | **65.3 t/s** | **+32%** |

- Beats both parents: prefill matches plain mainline+dp4a (621-664) AND decode
  beats the b10660 harvest (62.6) — the port captured both gains.
- Output md5: 12k prompt identical across ALL builds (bit-identical answers);
  256-token generations deterministic per build, differ across builds (fp16
  arithmetic order).
- Within-arm spreads: turboquant 327.9-328.2 / 49.59-49.69; merged 634-664 /
  65.21-65.43.

## Why not production (see the codebench receipt)

The same patch family degrades structured code generation on this model — the
coding seat stayed on the production TurboQuant build. Speed findings and the
quality trade are documented separately; this stack is measured, reproducible,
and not promoted.
