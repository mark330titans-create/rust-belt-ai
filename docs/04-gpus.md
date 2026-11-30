# 04 — GPUs: what to put in the box

**Rule #1 (community): get whichever option gives you the most total VRAM.** Smaller models run on any card; you can't run bigger ones without the memory.

## Comparison

| Card | VRAM | Bandwidth | Compute notes | Price (used) | Idle | Notes |
|---|---|---|---|---|---|---|
| **Tesla P100 16 GB** | 16 GB HBM2 | ~730 GB/s (≈300 practical) | sm_60, fast FP16, **no tensor cores, no DP4A** | **$75–100** | n/a | Best $/GB-bandwidth. **Needs a patched llama.cpp build.** |
| Tesla P40 24 GB | 24 GB GDDR5 | ~350–400 GB/s | sm_61, ~11 TFLOPS, no fast FP16 | ~$100 (2 yrs ago) → check now | 8–9 W | More VRAM, slower. Bigger BAR (24 GB). Titan Xp / P6000 silicon |
| Tesla V100 PCIe 16 GB | 16 GB HBM2 | 900 GB/s | **Tensor cores**, sm_70 | $230–250 | 40–45 W | ~7× faster prefill than P100; ~3× the price; ~2.5–3× P40 in compute |
| V100 32 GB | 32 GB HBM2 | 900 GB/s | Tensor cores | $350–600 | | Premium pick |
| GTX 1070 / 1080 | 8 GB | ~256 GB/s | sm_61 | $50–100 | | Good display card + second pool member |
| AMD MI50 | 16–32 GB | ~1 TB/s | ROCm only | check | | ~25 % faster than P40; needs ROCm [community] |
| AMD V620 | 32 GB | | ROCm only | ~$350 | | Watch candidate [community] |
| Tesla P4 | 8 GB | | 75 W | cheap | | Low-power sidecar |
| Tesla M40 | 12/24 GB | | sm_52 (Maxwell) | cheap | | Older still; CUDA support ending sooner |

## Pick by budget

- **~$100 GPU budget → P100.** ($80 in my case.) Best choice if you're willing to use a patched llama.cpp.
- **~$250 → V100 16 GB.** Notably faster for long prompts. Same VRAM as a P100, so only worth it if prefill speed matters.
- **Need 24 GB single-card → P40.** Costs speed. No Flash Attention, no fast FP16.
- **Two P100s** (~$160–200) = 32 GB with 1.46 TB/s combined. Community reported ~50 t/s on a 35B MoE and ~20–55 t/s on a 27B depending on quant and fork. [community]
- **Add a spare 8 GB card** (1070-class) to a single P100 for 24 GB pooled. That's my build.

## P100 vs P40 in one paragraph

P40 gives you 24 GB for a cheap price and runs mainline llama.cpp without patches. P100 gives you 16 GB, roughly double the memory bandwidth, and a much better price per token/s, but it needs a patched build, and its fast-FP16 hardware has no DP4A so quant choices matter. If your target is 30–35B MoE at Q4, both work: the P100 via two cards or a 16 GB + 8 GB pool, the P40 alone. A gaming-oriented comparison found the **P40 ~10 % faster on a single workload and the P100 ~16 % faster when sharing between two VMs.** [community] For LLMs, bandwidth wins: favor P100 if you can apply the fix.

## The future problem

CUDA 13 dropped Pascal. Anything older than **Ampere** may be a dead end for newer frameworks. I accepted that: llama.cpp keeps working on CUDA 12.x, the 580 driver branch, and forks that target these cards. If you want to run the newest PyTorch tooling, buy newer silicon. [community, with my own agreement]

## Multi-card notes

- **Layer split across mismatched cards works better than expected.** My P100 (732 GB/s) + 1070 (256 GB/s) pool ran a 30B MoE at **46.7 t/s with 0 CPU fallback**, contradicting my own pre-build assumption that the slower card would bottleneck. [measured, Ollama API, single run]
- Pooling pays off when a model is bigger than one card; when it fits on one card, run it there.
- Don't try to pool across machines over Ethernet. LAN latency of 1–50 ms per round trip per layer boundary adds tens of ms per token.
- With a one-model-resident-at-a-time server (see [setup](06-setup-guide.md#5-serving-multiple-models)), small models use the faster card alone, and the big MoE splits across both.

## Test your card on arrival

```bash
nvidia-smi                                   # full VRAM present?
nvidia-smi --query-gpu=temperature.gpu,power.draw,utilization.gpu --format=csv -l 1
lspci -vv -s <addr> | grep -E "Region|LnkSta"
```
Run a sustained load with the shroud fan spinning for 30+ minutes before trusting it. Ex-mining cards can have thermal wear.
