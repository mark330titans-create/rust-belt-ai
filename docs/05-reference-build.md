# 05 — Reference build: Z420 + P100 + GTX 1070

The machine this guide is based on. Everything here was done on real hardware between Sept and Nov 2026.

## Bill of materials

| Part | Notes | Cost |
|---|---|---|
| HP Z420 (618263-001), Xeon E5-1620, HP heatsink, 4 GB | 99.9 % seller feedback | $63 |
| 24→18-pin PSU adapter **with buck-boost converter** | The $20 one without it was rejected | $11 |
| Tesla P100 16 GB PCIe | Passive, 8-pin EPS. Paid in September; about $190–225 delivered as of 2026-12-07 ([chapter 4](04-gpus.md)) | ~$80 |
| GTX 1070 8 GB | Display card + second pool member (owned) | $0 |
| 4×8 GB DDR3-1600 **ECC UDIMM**, matched (A-Tech, 2Rx8) | After the first RAM attempt failed (below) | $33 |
| 700 W ATX PSU, dedicated EPS cable for the P100 (owned) | | $0 |
| Shroud + 80 mm fan for the P100 | | ~$20–40 |
| Spare 512 GB SSD for models; HDD for backups | Model load matters: 18 GB ≈ 35 s SSD vs ≈ 3 min HDD | owned |

**Total out-of-pocket: roughly $210–270** at what I paid. Swapping in today's P100 price (about $190–225 delivered instead of $80) puts the same build at roughly $320–415. The other lines are September prices and have not been rechecked.

## Physical layout

Open-air bench build: the Z420 board on a cut-down case tray, rear PCIe bracket section retained to anchor the 10.5" shrouded P100, tray laid flat so gravity seats the cards.

Slot map (verified):

| HP slot | Electrical | Role |
|---|---|---|
| 2 | PCIe 3.0 x16 | **GTX 1070** (primary display) |
| 5 | PCIe 3.0 x16 | **P100** (secondary) |
| 4 | PCIe 3.0 x8 | not a GPU home |
| 1, 3 | x1 / x4 | open-ended slots; skip |

## Bring-up (summary; full procedure in the setup guide)

0. Verify the adapter reads ~11 V on the standby pin before touching the board.
1. POST with only: CPU, **one** RAM stick, the display card.
2. BIOS: record boot-block date, enable Above-4G Decoding, set Limit PCIe Speed = Auto, disable halt-on-error.
3. Install full RAM.
4. Install the P100 with fan on, EPS cable, physical support.
5. Verify BAR1 above `0x100000000` with `lspci`.
6. Driver, thermals, inference.

## What went wrong (so you don't repeat it)

| # | Mistake | Cost |
|---|---|---|
| 1 | Bought the plan around a motherboard (ASUS X79) later found to hide 4G decoding. Three more candidate boards also failed on it | weeks |
| 2 | Assumed the old OptiPlex's non-ECC UDIMMs would boot in the Z420. **They don't.** Ran on a single 8 GB stick for ~2 weeks | ~$33 + delay |
| 3 | Almost bought a Dell T3610 with a stock ATX PSU. The 24-pin is not ATX-wired | avoided a fried board |
| 4 | Misread eBay multi-variant listings **twice**, planning around a $140 "loaded" box that was actually a floor config | bad recommendations |
| 5 | Wrote "6-pin CPU fan header" in my own procedure. It's 4-pin PWM. A half-seated plug throws a thermal fault at POST | debugging time |
| 6 | Left a "VERIFY per listing" note, then a later summary upgraded it to "RESOLVED" with no verification | bad plan of record |
| 7 | Planned for Ollama; vanilla builds carry the sm_60 bug, and newer versions dropped the Pascal runner | pinned versions |

## What it does now

Daily driver: a ~35B-parameter MoE at **~42–46 tok/s** with 96K context on the pooled 24 GB, plus a rotating roster of smaller models. See [07](07-models-and-benchmarks.md).

## RAM matters less than you think (for this build)

Running on **8 GB** of host RAM worked fine for GPU-resident inference: all layers on card means the host RAM isn't touched. The extra 24 GB only buys MoE-offload headroom (for >24 GB models) and room for a concurrent VM. Don't let a RAM shortage block you from starting.

## Ops notes

- Powers down after ~30 idle minutes; wakes on demand. (Wake-on-LAN is flaky on this class; see [08](08-power-cooling-ops.md).)
- Models live on SSD; archive on a NAS.
- Everything behind **one OpenAI-compatible endpoint** via llama-swap; clients (chat UI, coding agents) all point there.
