# 04 — GPUs: what to put in the box

**Rule #1 (community): get whichever option gives you the most total VRAM.** Smaller models run on any card; you can't run bigger ones without the memory.

## Comparison

Prices are eBay Buy It Now asks checked on 2026-12-07, delivered where shipping is shown, with SXM2 adapter boards, parts-only and variant-range listings removed. They are asks, not sold prices (see the note under the table). Earlier price bands in this chapter ran about half of today's P100 figure.

| Card | VRAM | Bandwidth | Compute notes | Price (used) | Idle | Notes |
|---|---|---|---|---|---|---|
| **Tesla P100 16 GB** | 16 GB HBM2 | ~730 GB/s (≈300 practical) | sm_60, fast FP16, **no tensor cores, no DP4A** | **~$220–250** (12-23; was $75–100) | n/a | Best $/GB-bandwidth. **Needs a patched llama.cpp build.** Passive: no fan, needs a shroud or blower |
| Tesla P40 24 GB | 24 GB GDDR5 | ~350–400 GB/s | sm_61, ~11 TFLOPS, no fast FP16 | ~$275–290 | 8–9 W | More VRAM, slower. Bigger BAR (24 GB). Titan Xp / P6000 silicon |
| Tesla V100 PCIe 16 GB | 16 GB HBM2 | 900 GB/s | **Tensor cores**, sm_70 | ~$290 (one clean listing found) | 40–45 W | ~7× faster prefill than P100; now only ~1.3× the P100 price; ~2.5–3× P40 in compute |
| V100 32 GB | 32 GB HBM2 | 900 GB/s | Tensor cores | ~$690–700 (V100S PCIe, US sellers) | | Premium pick. The only listings I found were V100S from sellers with no feedback, so treat the number as thin |
| GTX 1070 / 1080 | 8 GB | ~256 GB/s | sm_61 | $75–100 working; ~$50–70 parts-only | | Good display card + second pool member |
| AMD MI50 | 16–32 GB | ~1 TB/s | ROCm only | check | | ~25 % faster than P40; needs ROCm [community] |
| AMD V620 | 32 GB | | ROCm only | ~$350 | | Watch candidate [community] |
| Tesla P4 8 GB | 8 GB GDDR5 | ~192 GB/s | sm_61, DP4A yes | ~$105–130 (12-23) | ~7–10 W | Low-profile, 75 W, passive (small shroud). Pricier than a used 1070 but half the power draw |
| Tesla M40 24 GB | 24 GB GDDR5 | ~288 GB/s | sm_52 Maxwell, no DP4A, no fast FP16 | ~$200 (12-23) | | **Cheapest 24 GB today — cheaper than a P100.** A VRAM bucket, not a speed card. Watch the "12/24 GB" variant-range listings; passive, needs a shroud; Maxwell drivers sunset before Pascal |
| Tesla T4 16 GB | 16 GB GDDR6 | ~320 GB/s | sm_75 Turing, tensor cores, DP4A yes | ~$460–540 (12-23) | ~7 W | Runs current CUDA/drivers — but ~2× a P100 now. Buy it for support, not value |
| Tesla M4 8 GB | 8 GB GDDR5 | | sm_52 | rarely listed | | Low-profile Maxwell sidecar; almost never on eBay — the P4 is the practical pick |
| Quadro P5000 16 GB | 16 GB GDDR5 | ~288 GB/s | sm_61 | desktop cards scarce | | The cheap P5000 listings are MXM laptop modules — not usable in a desktop build |

### Pricing note (2026-12-07)

- **The P100 has roughly tripled since I bought mine.** I paid $80. The cheapest real PCIe card today is $191 delivered ($186 plus $5 shipping, open box, shipped from China, Best Offer on, 40 sold). The next tier is about $220–228 for several China-shipped listings, one of them with 171 sold. A US-based, tested, repasted card is $250 shipped. Cards bundled with a fan shroud and power adapter run about $230–250.
- **These are asks.** Sold-price filters on eBay need a signed-in session, so I could not check what cards actually cleared at. The sold counts on individual listings (171 and 71 on the two cheapest) show the listings are moving, but not what price they moved at.
- **Traps in the P100 search results.** Most of the cheapest rows are SXM2-to-PCIe adapter boards at $52–95, which are not a GPU. Also dropped: V100 SXM2 lots with a price range, a "12/16GB" blower-fan kit listed as a range, and liquid-cooler bundles.
- **Shipping and fees.** Most cheap cards ship from China, and the listings say import fees are included. The older "$75–100 each" figure in community threads predates this.

### Live prices (updated weekly)

A script refreshes this table every week from eBay Buy It Now asks. It also writes `data/gpu-prices.json` (latest snapshot) and `data/gpu-prices-history.csv` (one row per card per week), which scripts and agents can read directly. The script is [`tools/gpu_price_watch.py`](../tools/gpu_price_watch.py).

<!-- gpu-prices:start -->
_Updated automatically, last run 2026-12-23. Asks (Buy It Now plus listed delivery), not sold prices. Multi-variant price ranges, adapter boards, parts-only and accessory listings are filtered out. Machine-readable copy: [`data/gpu-prices.json`](../data/gpu-prices.json); history: [`data/gpu-prices-history.csv`](../data/gpu-prices-history.csv)._

| Card | Cheapest delivered | Median of 5 cheapest | Listings | Cheapest listing |
|---|---|---|---|---|
| Tesla P40 24 GB | $305 | $338 | 5 | [Pre-Owned, ships from China](https://www.ebay.com/itm/318690307877) |
| Tesla P100 16 GB (PCIe) | $219 | $226 | 7 | [Pre-Owned, ships from China](https://www.ebay.com/itm/801053361022) |
| Tesla M40 24 GB | $201 | $212 | 7 | [Pre-Owned, ships from China](https://www.ebay.com/itm/168611480717) |
| Tesla P4 8 GB | $106 | $122 | 4 | [Open Box, ships from China](https://www.ebay.com/itm/389155587813) |
| Tesla T4 16 GB | $462 | $479 | 9 | [Pre-Owned, ships from United States](https://www.ebay.com/itm/147710288334) |
| Tesla V100 16 GB (PCIe) | $386 | $400 | 52 | [Pre-Owned, ships from China, best offer](https://www.ebay.com/itm/920138124053) |
| Tesla V100 32 GB (PCIe) | $735 | $961 | 54 | [Pre-Owned, ships from United States](https://www.ebay.com/itm/198882869337) |
| GeForce GTX 1070 8 GB | $80 | $100 | 48 | [Pre-Owned, location elsewhere](https://www.ebay.com/itm/297688831300) |
<!-- gpu-prices:end -->

## Pick by budget

- **~$200 GPU budget → M40 24 GB.** More VRAM than a P100 for less money, at ~40% of the bandwidth. Worth it as a VRAM bucket — a pooled M40 + P100 buys capacity, not speed from the M40 half. Maxwell means no DP4A and a driver sunset before Pascal's. [community, not bench-tested]
- **~$250 GPU budget → P100.** (I paid $80; that price is gone.) Best $/GB-bandwidth if you're willing to use a patched llama.cpp.
- **~$110–130 → P4 8 GB.** Low-profile 75 W sidecar next to a big card; same sm_61 as the P40, so mainline llama.cpp runs on it.
- **~$290 → V100 16 GB.** Notably faster for long prompts. Same VRAM as a P100. With the P100 now at ~$190–225 delivered, the gap is about $65–100, so for a single-card build the V100 is a closer call than it was; the P100 still wins on a pooled build where you need two cards.
- **Need 24 GB single-card → M40 (~$200) is now cheaper than the P40 (~$305).** The P40 still runs mainline llama.cpp (sm_61) and is faster than the M40; the M40 buys pure VRAM capacity. Both are passive and need shrouds.
- **Two P100s** (~$380–500 at today's prices; ~$160–200 at the old ones) = 32 GB with 1.46 TB/s combined. Community reported ~50 t/s on a 35B MoE and ~20–55 t/s on a 27B depending on quant and fork. [community]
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
