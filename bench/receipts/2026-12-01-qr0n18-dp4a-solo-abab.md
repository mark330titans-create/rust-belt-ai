# Receipt — qr0n 18-patch tree (b10660 base) + dp4a, P100 solo ABAB

- Date: 2026-12-01 (night run)
- Build: qr0n/p100-llama-cpp bundled tree (upstream b10660 + 18 patches,
  independently re-derived and diff-verified) + Strata dp4a (exact-match,
  body-hash verified)
- Harness: llama-server `--device <P100> -c 16384 -fa on --reasoning off`,
  12k-token prompt + 256-token prompt, temperature 0, ABAB order (base/patched
  ×2), timings from the server's own response block
- Model: Gemma-4-26B-A4B (MoE, ~3B active) UD-Q3_K_M and Gemma-4-12B (dense) Q6_K

## Gemma-26B (MoE)

| Metric | Base | Patched | Change |
|---|---|---|---|
| Prefill, 12k prompt | 328 t/s | 546 t/s | **+66%** |
| Prefill, short | 107 t/s | 128 t/s | +20% |
| Decode (256 tok) | 49.6 t/s | 62.6 t/s | **+26%** |

- Output md5: 12k prompt **identical across all builds**; 256-token generations
  differ per build (fp16-path arithmetic order), deterministic within a build.
- Base-vs-base spread: near-zero (327.9/328.0), patched spread 523-569 (range).

## Gemma-12B (dense)

| Metric | Base | Patched | Change |
|---|---|---|---|
| Prefill, 12k | 212 t/s | 318 t/s | **+50%** |
| Decode (256 tok) | 15.9 t/s | 22.5 t/s | **+42%** |

- 12k-prompt output md5 identical across builds.
- Dense models gain via the mmvq/fp16 patches — the patched path also covers
  IQ4_XS/IQ4_NL, which unlocks ~4.25 bpw quants on the P100.

## Cross-check (same harness, different builds)

| Build | Prefill 12k | Decode 256 |
|---|---|---|
| mainline plain | 577 | ~51 |
| mainline + dp4a | 631-664 | 53.0 |
| qr0n18 + dp4a | 546 | 62.6 |

The b10660 base gives up some of mainline's prefill edge but wins decode —
motivating the merged port (see the 2026-12-02 receipt).
