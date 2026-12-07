# 03 — Candidate hardware (hosts)

Ranked by **price/performance for a GPU-resident inference rig**, not by raw specs. Prices are Aug–Sep 2026 street ranges for used units from eBay-class markets [community + my own searches]; always re-verify.

Legend: ✅ validated by me · 🔶 community-validated · ❓ plausible, verify.

## Tier 1 — Recommended

### HP Z420 workstation — ✅ *what I built on*
| | |
|---|---|
| **Price** | **$63** for a Z420 + Xeon E5-1620 + HP cooler + 4 GB [measured: what I paid] |
| **RAM** | **4 DIMM slots.** DDR3-1600 **ECC UDIMM** is what ran on my E5-1620 [measured]; non-ECC UDIMM did not boot [measured]. 32 GB with 4×8 GB sticks is what I run; 64 GB would need 4×16 GB sticks, which I have not sourced. Registered DIMMs may work on the Z420 with higher-end CPUs, but my CPU doesn't support them [unverified: check HP's memory table for your exact CPU] |
| **GPU slots** | 2× true PCIe 3.0 x16 (slots 2 and 5) + x8 + x4 |
| **4G decoding** | ✅ present; the Z-series is a community-proven Tesla P40 host, and the P100's BAR is smaller |
| **Video** | ❌ none onboard. Needs a display card in slot 2 |
| **Power** | Proprietary board header (+11 VSB). Use the in-chassis PSU, or a ~$11 buck-boost 24→18-pin adapter plus any ATX PSU for a bench build |
| **CPU** | LGA2011, E5 v1/v2, no AVX2. 4–8 cores typical |
| **Remote mgmt** | None (Wake-on-LAN only; flaky) |
| **Verdict** | Cheapest known-good Tesla host. Quiet. Single GPU + 1 small card. |

### HP Z620 — 🔶
- $100–170 base, $250+ with 64–128 GB RAM; ~54 listings seen in one sweep, so supply is deep.
- **Takes registered ECC RDIMM** (cheap per GB: ~$0.93/GB for 4×32 GB kits). Dual-socket option (2× Xeon E5-26xx).
- Same HP power-header quirks. Better RAM headroom than Z420 (up to 192 GB class).
- Choose over Z420 if you want **lots of cheap RAM** for MoE expert offload.

### Dell PowerEdge R720 (2U) — 🔶 *best turnkey Tesla host for DDR3*
- **$80–150** loaded. 24 DIMM slots of cheap ECC RDIMM. E5-2600 v2.
- Native cooling for passive Teslas via fan wall. iDRAC7 for remote power and console.
- Needs the model-specific GPU riser power cable (Dell riser → EPS) and ideally an 1100 W PSU config for two GPUs.
- Loud, ~100–150 W idle with a GPU. **Great in a garage; bad in a bedroom.**
- Skip R720xd (storage variant trades riser space for drive bays).

### Dell T620 (tower) — 🔶
- $100–200, DDR3, dual PSU, tower = "office-tolerable noise." Choose over R720 if it must live near people.

### HPE ProLiant DL380p Gen8 — 🔶
- $70–140, the R720 equivalent. Needs GPU enablement + a high-performance fan kit. iLO4.

## Tier 2 — Good with caveats

| Host | Why | Caveat |
|---|---|---|
| **Supermicro X9DRi-LN4F+ / X9DAi + any ATX case** | Standard ATX/EEB parts, standard 24-pin, BIOS has 4G decoding + MMIO sizing, 16–24 DIMMs | Board only; you supply case, PSU, cooling. Best **open-frame** class [community] |
| **HP Z820** | Z620 big brother; bigger PSU; community P40 host | Heavy, OEM power |
| **Dell T3610 / T5610** | DDR3, 4G decoding confirmed | **Proprietary power** — needs Dell PSU + PDB + harness (~$35 kit). Do not plug in a stock ATX PSU |
| **Chinese X79/X99 boards** (Huananzhi, Machinist, Jingsha) | Cheapest combos; some X99 take DDR3 | 4G decoding hit-or-miss on X79. **Get a BIOS screenshot per listing.** Some boards have only one x16 |
| **ASUS Z9PE-D8 WS** | 4× x16, loved multi-GPU board | Priced accordingly |

## Tier 3 — DDR4 options worth knowing about

DDR4 predicts nothing about 4G decoding, but a **bundled** DDR4 box can cost the same as DDR3 because the RAM ships with it. Don't buy DDR4 RAM separately for a budget build; prices are elevated.

| Host | Price | Notes |
|---|---|---|
| Dell R730 | $150–250 | Best-documented P100 host overall; needs GPU riser config + 1100 W PSU |
| HPE DL380 Gen9 | $140–250 | R730 equivalent |
| Dell T630 | $180–300 | Tower, up to 4 GPUs in some configs |
| HP Z440 / Dell T5810 | ~$150–250 | Beware multi-variant listings (floor config is often CPU-less) |

## Do not buy

- HP Z800 or any **Westmere** (pre-AVX) system.
- Anything on the Z97 chipset for a 16 GB-BAR card.
- Any blade, sled, or 1U box for a double-wide card.
- Dell OptiPlex/SFF desktops for P100/P40 (no 4G decoding without BIOS modding; no space; limited PSU).
- **"Complete workstation" listings with a price range** until you've verified the exact variant.

## Quick selector

| If you... | Buy |
|---|---|
| Want the cheapest known-good, quiet, 1–2 GPUs | **HP Z420** (+ cheap display card) |
| Want cheap RAM for MoE offload | **HP Z620** (RDIMM) |
| Want turnkey, remote power, garage-friendly | **Dell R720** |
| Need it near people | **Dell T620** |
| Want standard parts and an open frame | **Supermicro X9DRi/X9DAi** |
| Want the best documentation and don't mind DDR4 | **Dell R730** |
| Plan 4+ GPUs | **Supermicro 4U GPU chassis** ($300–600); hold for a real deal |

## Cost sheet — my actual build

| Item | Cost |
|---|---|
| HP Z420 + E5-1620 + cooler | $63 |
| 24→18-pin adapter with buck-boost | $11 |
| Tesla P100 16 GB | ~$80 (what I paid in September; about $190–225 delivered as of 2026-12-07, see [chapter 4](04-gpus.md)) |
| 4×8 GB ECC UDIMM matched | $33 (with coupon) |
| Display card (GTX 1070, already owned) | $0 (or ~$25 for a Quadro K620/P400) |
| PSU (700 W ATX, already owned) | $0 (new ~$50–70) |
| Fan shroud / fan for passive card | $20–40 |
| **Out-of-pocket total** | **≈ $210–270 as I built it; roughly $320–415 if you buy the P100 at December 2026 prices** |

Used-card pricing check: a community thread confirmed P100s at **$75–100** each from multiple buyers, with total cost per card including cooling and adapters at $100–140. [community, 2026-09]. That band is out of date: on 2026-12-07 the cheapest real PCIe P100 on eBay was $191 delivered, and most listings sat at $220–250. The live table in [chapter 4](04-gpus.md) is refreshed weekly.
