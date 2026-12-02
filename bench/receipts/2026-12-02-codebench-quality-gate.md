# Receipt — codebench quality gate for the patch-stack builds (2026-12-02)

- Date: 2026-12-02
- Harness: 8 coding tasks × 3 attempts (game / interactive site / HTML tool via
  headless Chrome; compose / Dockerfile / deploy / CT-repurpose / YAML harness
  tasks), temperature 1.0, max_tokens 8192, identical sampling mirrored from the
  baseline arm; every arm served with identical entry flags (`-c 65536 -fa on
  --reasoning off`).

## Results (pass counts)

| Task | TurboQuant pool (era baseline) | TurboQuant pool (re-run) | plain mainline solo | merged stack solo | qr0n18 solo |
|---|---|---|---|---|---|
| h1_compose | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| h2_dockerfile | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 |
| h3_deploy | 0/3 | 1/3 | 0/3 | 0/3 | 1/3 |
| h4_repurpose | 3/3 | 3/3 | 2/3 | 2/3 | 0/3 |
| h5_yaml | 1/3 | 3/3 | 1/3 | 0/3 | 0/3 |
| **h1-h5 total** | **10/15** | **12/15** | **9/15** | **8/15** | **7/15** |

## Visual tasks (g1/g2/g3) are VOID on 2026-12-02

The headless-Chrome checker on the scoring host broke between the era baseline
(2026-11-24) and this re-run: the g1_game **reference solution itself** now fails
`page-completes` with chrome timeouts (90-120 s). Every build scores 0/9 on
visuals today, including the reference — those columns measure the checker, not
the models. Do not compare them across dates.

## What survives the broken checker

- On the measurable subset, the production TurboQuant pool config beats every
  patch-family arm (12/15 vs 8-9/15) and also beats the era baseline (10/15).
- The patch-family regressions are checker-independent: a h4 bash script with a
  duplicated `else` branch (verified with `bash -n`), h5 YAML field misses.
  Same failure signature on both patch bases (b10660 and mainline), so the
  degradation follows the patch arithmetic, not the build vintage.
- **Decision: the Gemma-26B coding seat stays on the production TurboQuant
  build.** The patch stack is a measured speed upgrade, not a seat upgrade.

## Follow-ups

- Fix the Chrome checker on the scoring host, then re-measure the visual tasks
  (9 points per arm are currently unmeasured, not failed).
- A spec-decoding/MTP variant of the merged stack is untested.
