# Rust Belt AI

**Run real local AI on old enterprise hardware for roughly $300–$500, not $2,000.** (December 2026 prices. I built mine for about $210–270 in September, before used P100s roughly tripled. Live prices: [GPUs](docs/04-gpus.md#live-prices-updated-weekly).)

A field guide to building inference machines from DDR3-era workstations and servers (HP Z-series, Dell Precision/PowerEdge, Supermicro X9, X79 boards) plus cheap datacenter GPUs (Tesla P100, P40, V100, M40). Written from a real build, with the mistakes left in.

> **Status:** v0.1 draft. Prices and benchmarks are dated snapshots (Aug–Dec 2026). GPU prices refresh weekly. Every claim carries a confidence label: **[measured]** = I ran it on my own bench, **[community]** = reported by someone else, single source, **[unverified]** = plausible, check before relying on it.

---

## The thesis in five lines

1. **For inference, the GPU does the work. The CPU and RAM generation barely matter** as long as the whole model fits in VRAM. A 12-year-old DDR3 Xeon can host a modern GPU just fine.
2. **VRAM per dollar is the only spec that matters.** A Tesla P100 (16 GB HBM2) costs about $190–250 delivered as of December 2026 (I paid $80 in September). Nothing new comes close.
3. **Mixture-of-Experts (MoE) models are the cheat code.** A 35B-parameter MoE with ~3B active parameters ran at **~40–46 tokens/sec** on a pooled-GPU rig I built for about $200 in September. A dense 27B on the same rig managed ~10.
4. **The traps are not about speed, they are about whether the machine boots at all**: Above-4G decoding, ECC vs. non-ECC RAM, proprietary power connectors, no video output, passive-card cooling. Most of this repo is a map of those traps.
5. **Be honest about the ceiling.** This rig is a great private assistant, RAG backend, and small-task agent. It is *not* a replacement for a frontier cloud model on multi-file coding work. See [honest limits](docs/07-models-and-benchmarks.md#honest-limits).

## Who this is for

- You want local/private AI and have a **$300–$600** budget.
- You are comfortable with Linux and a screwdriver, or you have an AI agent that is.
- You'd rather understand *why* a part is a good or bad buy than follow a shopping list that will be stale in 3 months.

## Who this is NOT for

- You want plug-and-play. Buy a Mac mini or a used RTX 3090 box.
- You need low idle power. Datacenter cards idle at 8–45 W each, and old servers at 100 W+.
- You need CUDA 13 / the newest PyTorch stack on Pascal. You will fight it. See [gotchas](docs/02-gotchas.md#software-traps-pascal).

## Using this repo with an AI agent

Point your agent at **[`AGENT.md`](AGENT.md)**. It contains an interview script, a decision tree, verification rules (including how *not* to get fooled by eBay listings), and a read-only diagnostic script ([`scripts/check-machine.sh`](scripts/check-machine.sh)) that tells the agent what your existing machine can do before you spend a dollar.

Suggested prompt:

> Read AGENT.md in this repo. Interview me, run the diagnostic script on my machine, and tell me whether it is a good inference host, what to buy to fix it, and what it will cost.

## The 60-second answer

| Budget | Build | What you get |
|---|---|---|
| **~$260–345** | Used HP Z420/Z620-class workstation + **1× Tesla P100 16 GB** + a cheap display card + fan shroud | 16 GB VRAM. 7–14B dense models at 30–60 t/s, small MoE models fit. |
| **~$360–495** | Same host + **P100 16 GB + a spare 8 GB card** (GTX 1070-class) | 24 GB pooled. **30–35B MoE models at ~40–46 t/s.** This is the sweet spot and what I run. |
| **~$575–890** | Dell R720/T620/Supermicro X9 + **2× P100** or **1× P40 24 GB** + a pile of cheap ECC RAM | 32 GB (2× P100) or 24 GB single-card. Room for bigger MoE and long context. Louder, hungrier. |
| **Not worth it** | CPU-only DDR3 inference of anything above ~4B dense | 1–3 t/s on big models. Fine for tiny always-on tasks only. |

Budgets are December 2026 estimates: my September build costs plus the current P100 price (about $190–250 instead of $80), and about $275–290 for a P40. They are arithmetic, not new builds. Current GPU asks are in [`data/gpu-prices.json`](data/gpu-prices.json).

Details: [candidate hardware](docs/03-candidate-hardware.md) · [GPUs](docs/04-gpus.md) · [my build](docs/05-reference-build.md) · [setup guide](docs/06-setup-guide.md).

## Contents

| Doc | What's in it |
|---|---|
| [`AGENT.md`](AGENT.md) | Instructions for an AI agent helping you choose or set up a machine |
| [01 — Why DDR3 works](docs/01-why-ddr3-works.md) | Bandwidth math, what the CPU does and doesn't do, AVX vs AVX2, MoE |
| [02 — Gotchas](docs/02-gotchas.md) | The checklist of things that stop a build cold |
| [03 — Candidate hardware](docs/03-candidate-hardware.md) | Hosts ranked by price/performance, with fit and risk |
| [04 — GPUs](docs/04-gpus.md) | P100 vs P40 vs V100 vs M40 vs others, with prices |
| [05 — Reference build](docs/05-reference-build.md) | Exactly what I built, what it cost, what went wrong |
| [06 — Setup guide](docs/06-setup-guide.md) | BIOS → driver → llama.cpp → model server |
| [07 — Models & benchmarks](docs/07-models-and-benchmarks.md) | What runs, measured speeds, quant rules, honest limits |
| [08 — Power, cooling, ops](docs/08-power-cooling-ops.md) | Running costs, thermals, sleep/wake patterns |
| [09 — Mistakes](docs/09-mistakes.md) | Things I got wrong so you don't |
| [10 — Patch log: dp4a for P100](docs/10-patches-dp4a-sm60.md) | Tested community patch, measured gains, mainline-vs-TurboQuant warning. Quality check pending |
| [11 — Patch stack harvest](docs/11-patch-stack-harvest.md) | Full P100 patch port: +100% prefill measured, quality cost documented, reproducible in `bench/` |
| [12 — The model shelf](docs/12-model-shelf.md) | Every model the bench runs: sizes, roles, measured speeds, codebench scoreboard |
| [13 — Qwen4-35B-A3B](docs/13-qwen4-35b-a3b.md) | New-architecture 35B MoE on the 24 GB pool: side-build recipe, three layouts, context ladder to 262k, retrieval bench vs the incumbent, the output-cap lesson |
| [14 — What Qwen4 built](docs/14-qwen4-build-tests.md) | Two one-shot builds (a Tetris-style game and a status board), both published, with an independent browser test of each and the bugs I found |
| [15 — Qwen4: IQ4_XS vs Q3_K_M](docs/15-qwen4-iq4xs-vs-q3.md) | Does a Q4 quant beat Q3 on the same pool? Context ladder, retrieval bench, code bench, VRAM cost, and a thinking-setting trap that faked a win |
| [16 — Kmic-68's P100 fork](docs/16-kmic-p100-fork.md) | Adapting a community P100 fork: speed A/B against what I actually served, codebench quality gate, which models moved to it and which did not, and what I skipped (perplexity) |
| [Buyer checklist](checklists/buyer-checklist.md) | One page to run before you click "Buy It Now" |
| [Contributing](CONTRIBUTING.md) | How to submit your own build and benchmarks |

## Credits

This bench stands on other people's published work. Where I adapted it, it is pinned, licensed,
and named here:

- **[Kmic-68](https://github.com/Kmic-68/llama.cpp)** (Kaden) — the `p100-optimizations` llama.cpp fork
  (MIT): Pascal-specific CUDA kernels, MoE paths, and the measurement discipline in its docs. See
  [chapter 16](docs/16-kmic-p100-fork.md) and [`bench/build-kmic.sh`](bench/build-kmic.sh).
- **[qr0n](https://github.com/qr0n/p100-llama-cpp)** — the p100-llama-cpp patch series (MIT), vendored
  in [`bench/patches/qr0n/`](bench/patches/qr0n/). See [chapter 11](docs/11-patch-stack-harvest.md).
- **ggml-org/llama.cpp** — the upstream everything above builds on (MIT).

If I used your work and mis-described it, open an issue and I will fix it.

## Contributing

Built a machine like this? Submit it — see [`CONTRIBUTING.md`](CONTRIBUTING.md). The value of this repo is the number of distinct, real builds in it.

## License

MIT. See [`LICENSE`](LICENSE). No warranty. You are connecting 250 W cards to 12-year-old power supplies; that risk is yours.
