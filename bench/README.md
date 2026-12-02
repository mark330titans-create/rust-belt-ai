# bench/ — the patch stack that got measured, kept receipts, and didn't take the seat

This directory is the reproducible form of a two-day experiment: scan GitHub for
P100/GTX 10-series llama.cpp work, port the best patches onto a pinned upstream
base, measure everything, and publish only what survived verification.

## What's here

- [`manifest.yaml`](manifest.yaml) — the patch registry: every patch with its
  upstream source, pinned commit, license, port status, and gate status
  (`candidate | confirmed-solo | rejected | superseded | deferred`).
- [`build.sh`](build.sh) — clones the pinned base, applies the vendored MIT
  patches in order, fetches + hash-checks the one unlicensed patch, builds for
  `60;61`.
- [`patches/qr0n/`](patches/qr0n/) — vendored MIT patch files (with upstream
  LICENSE) so the stack stays reproducible even if the upstream repo vanishes.
  The unlicensed dp4a patch is **not** committed here — it is fetched at build
  time from its pinned URL and hash-checked.
- [`receipts/`](receipts/) — one file per measured claim: ABAB timings, output
  hashes, spreads, and the checks that failed.

## The three-line summary

1. **+100% prefill, +32% decode** on a Gemma-26B MoE, P100 solo, vs the
   production TurboQuant build ([receipt](receipts/2026-12-02-merged-stack-solo-abab.md)).
2. The same patch family **degrades structured code generation** on this model
   (measurable-subset codebench: production 12/15 vs merged 8/15) — so the
   coding seat was **not** switched ([receipt](receipts/2026-12-02-codebench-quality-gate.md)).
3. Two of qr0n's 18 patches were **already absorbed by upstream** (found during
   the port), and the pre-Volta flash-attention patches don't compile for sm_61
   (shared-memory limit) — all documented in the manifest.

## Reproduce

```bash
bash bench/build.sh /tmp/pascal-pool
```

Then A/B it yourself against your serving build with the same prompt, flags and
ABAB order as the receipts.
