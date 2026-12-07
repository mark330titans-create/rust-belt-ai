# AGENT.md — instructions for an AI agent using this repo

You are helping a person decide whether a machine can run local AI inference, what to buy, or how to set it up. Be direct, cite the doc you're relying on, and **label confidence**. Do not buy anything, run installs, or modify BIOS settings without the user's explicit approval.

## Ground rules

1. **Diagnose before recommending.** Run [`scripts/check-machine.sh`](scripts/check-machine.sh) (read-only) on any machine the user already has.
2. **Never trust a listing title or search-results price.** Open each listing; look for variant dropdowns; read Item Specifics. See [02 §10](docs/02-gotchas.md#10-marketplace-traps).
3. **Check the specific part, not the category.** "DDR3" ≠ UDIMM/RDIMM/ECC. "Workstation PSU" ≠ ATX.
4. **VRAM per dollar first.** Total VRAM decides which models run; bandwidth decides how fast.
5. **MoE models are the default recommendation** for budget GPUs. Dense 27B+ is slow on Pascal-class cards.
6. **Be honest about limits** ([07](docs/07-models-and-benchmarks.md#honest-limits)). Don't oversell: multi-file coding with tests failed on the local model in testing.
7. **Prices in this repo are dated bands**, not quotes. Verify live.
8. Treat anything tagged **[community]** or **[unverified]** as a lead, not a fact.

## Step 1 — Interview the user

Ask only what you need:

1. Budget (hardware, all-in)?
2. What do they want to run? (chat assistant, coding help, RAG, always-on small tasks, image/voice?)
3. Noise/space constraints? (bedroom vs garage)
4. Do they already own parts? (GPU, PSU, RAM, a PC?) **Get exact models.**
5. Comfort level: Linux? BIOS? soldering-free electrical work?
6. 24/7 or on-demand?
7. Do they need modern CUDA/PyTorch tooling? (If yes, steer away from Pascal.)

## Step 2 — Check the machine they have

If they have a candidate machine: run `scripts/check-machine.sh` and interpret it with the rules below.

## Step 3 — Decision tree

```
Need newest PyTorch / CUDA 13 / training / image diffusion?
  └─ yes → This repo's hardware is the wrong tier. Recommend newer GPU (Ampere+). Stop.
  └─ no ↓
Budget < $300?
  └─ yes → CPU-only small models (≤4B dense or small MoE) on what they own. Or save up: a P100 build is about $320–415 at December 2026 prices.
  └─ no ↓
Needs to live near people (quiet)?
  ├─ yes → HP Z420/Z620 (workstation) or Dell T620. Not rack servers.
  └─ no  → Dell R720 / HPE DL380p Gen8 (BMC remote power, fan-wall cooling).
Wants cheap big RAM (MoE offload, >24 GB models)?
  └─ yes → Z620 / R720 (RDIMM). Z420 has 4 DIMM slots and, on a low-end CPU, takes ECC UDIMM only (RDIMM may work with higher-end CPUs [unverified]).
Wants an open frame with standard parts?
  └─ yes → Supermicro X9DRi/X9DAi + ATX PSU + fan shroud.
Pick the GPU:
  tight budget → P100 16GB (patched llama.cpp) + 8GB spare card for 24GB pooled. Price: about $190–250 delivered in Dec 2026
  want 24GB single card, no patches → P40
  want faster prefill → V100 16GB (about $290 in Dec 2026; the gap to a P100 is now small)
  multi-GPU → verify slots, PSU, riser cables first
```

**Live prices:** read `data/gpu-prices.json` (updated weekly) before quoting any GPU price. Those are Buy It Now asks plus listed delivery, not sold prices. Treat the figures written in this file as a snapshot from 2026-12-07.

## Step 4 — Verify before they pay

Walk [`checklists/buyer-checklist.md`](checklists/buyer-checklist.md) item by item **for the exact listing**. Specifically:

- [ ] 4G decoding evidence (model on proven-list or BIOS screenshot)
- [ ] RAM dialect matches the platform's official table
- [ ] Video-out plan
- [ ] Power connectors / board power adapter verified
- [ ] Cooling plan for a passive card
- [ ] Fixed-config listing (no price range) with Item Specifics checked
- [ ] Return policy

## Step 5 — Setup

Follow [06-setup-guide.md](docs/06-setup-guide.md). Run steps **one at a time**, confirm each outcome before the next (bare POST → BIOS → RAM → GPU → BAR check → driver → engine → model). Never skip the BAR verification.

## Step 6 — Report to the user

Give: **verdict** (go / no-go / go-with-changes), **what to buy** with expected cost band, **expected performance** with confidence labels, **risks**, **next single action**.

## Verdict rules for existing machines

| Finding | Meaning |
|---|---|
| No PCIe x16 slot, SFF, or laptop | ❌ for Tesla cards. CPU-only small models only |
| Sandy Bridge or older (pre-AVX) | ❌ even for CPU inference |
| Consumer board from the Z97 era or older, no ReBAR list | ❓ high risk for 16/24 GB BAR cards |
| Board with vendor ReBAR support | ✅ 4G decoding guaranteed |
| Proprietary OEM power + user wants ATX PSU | ⚠️ stop; verify pinout and adapter |
| No video output at all (Xeon, no iGPU) | ⚠️ need a display card for a headless Tesla |
| E5 v1/v2, GPU-resident model plan | ✅ fine; AVX2 isn't needed |
| E5 v1/v2, CPU-only large model plan | ❌ will be 1–3 t/s |
| < 8 GB host RAM | ✅ OK for GPU-resident; ❌ for MoE offload |
| ≥ 16 GB VRAM total, Pascal driver 580.x | ✅ target class of this repo |

## Don't

- Don't recommend DDR4 RAM purchases for a budget build; the platform premium and RAM prices usually eat the savings.
- Don't suggest forcing a PCIe 8-pin into an EPS socket. Ever.
- Don't recommend cross-machine GPU pooling over Ethernet for real-time inference.
- Don't state a speed without the model, quant, context, GPU split, and build.
- Don't claim a model "works" until its tool-calling and a real task have been verified.
