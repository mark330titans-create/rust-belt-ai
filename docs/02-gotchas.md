# 02 — Gotchas: what stops a build cold

Ordered by how likely they are to waste your money. Almost none are about speed.

## 1. Above-4G Decoding (the #1 killer)

Datacenter GPUs expose huge BARs (memory windows). **The P100's is 16 GB; the P40's is 24 GB.** If the board firmware can't map a window that large above the 4 GB line, the card either doesn't initialize or `lspci` shows it with no assigned memory.

- **"DDR3 vs DDR4" predicts nothing.** Some DDR3 boards (Dell T3610, HP Z620) have it; some DDR4 boards (AMD B450) don't. It is a **firmware era and vendor** property. [measured across 5+ boards in my hunt]
- Boards that failed for me, in the order I learned: an ASUS X79 board (option hidden in a UEFI variable), two Intel Z97 boards (chipset code hard-limits MMIO to 16 GB — *exactly* the P100's BAR, so it fails by one byte), an AMD 990FX board (one published success after months of firmware reverse-engineering), and a Dell OptiPlex 990 (needed BIOS modding; never booted the card).
- **Safe rule:** buy a board whose vendor lists **Resizable BAR** support (Intel Z490/B460/Z590/B560+, AMD X570/B550/A520+). ReBAR *requires* 4G decoding. For older enterprise gear, buy a **model with community-confirmed Tesla success** (HP Z420/Z620/Z820 for P40/P100, Dell R720/R730, T620/T630, HPE DL380p Gen8, Supermicro X9 boards).
- **Verify on arrival:**
  ```bash
  lspci -nn | grep -i nvidia
  lspci -vv -s <addr> | grep -E "Region|Memory at"   # BAR1 must be above 0x100000000
  dmesg | grep -iE "BAR|failed to assign|no space for"
  ```
  Failure looks like `no space for [mem size 0x400000000 64bit pref]`.
- **Fix order if it fails:** enable "Above 4G Decoding" in BIOS → add `pci=realloc` to the kernel command line → (rarely) `pci=nocrs` → reduce installed RAM only as a last resort.

## 2. RAM: the DDR3 "dialect" problem

DDR3 comes in incompatible flavors. Buying "DDR3 1600" is not a spec.

| Type | Works in | Notes |
|---|---|---|
| Non-ECC UDIMM | Consumer desktops | Cheap, plentiful; **does NOT boot in an HP Z420** [measured] |
| **ECC UDIMM** | **HP Z420** with a low-end CPU like my E5-1620 | What I run: 4×8 GB matched 2Rx8 sticks in 4 slots (32 GB). Larger totals need larger sticks [measured for 4×8 GB] |
| ECC RDIMM (registered) | **HP Z620/Z820**, Dell T3610/T7500/R720, most servers | Cheapest per GB. The Z420 *may* take RDIMM with a higher-end CPU; my E5-1620 does not, so I never tested it [unverified: confirm in HP's table for your CPU] |
| LRDIMM | Some servers | Avoid unless the platform explicitly lists it |

Rules:

- **Read the platform's official memory table** (HP calls it the *Maintenance & Service Guide*). Don't trust forum posts, and *especially* don't trust listing titles.
- **Reusing RAM from another machine is a trap.** I assumed my old OptiPlex's non-ECC UDIMMs would carry over. They didn't boot. I also repeatedly evaluated a Dell T7500 as a chassis without noticing it takes registered ECC and my spare RAM was unbuffered non-ECC.
- Seller listings are frequently wrong ("non-ECC / 1066 MHz" boilerplate on ECC-1600 sticks). Photograph-verify the label, or message the seller. Mine confirmed and corrected the ad.
- Population order matters on quad-channel boards. Fill the platform manual's recommended order, and use a uniform matched set to get all channels. The Z420 has 4 slots, one per channel, so populate all four.
- 1.35 V (PC3L) sticks generally work in 1.5 V platforms. [HP documents it for the Z420.]

**Price reality (Sept 2026):** 4×8 GB ECC UDIMM matched ≈ **$33–75**; 8×8 GB ≈ $100–165; Z620-class 64 GB RDIMM ≈ $120–200 (as part of a machine); 4×32 GB RDIMM kits ≈ $140. These move; use them as a sanity band, not a quote.

## 3. Video output: the "black screen with a $100 card" problem

- **The HP Z420 has no onboard video.** Xeon E5 LGA2011 has no iGPU. **Tesla cards have no display outputs.** A Z420 with only a Tesla boots to nothing and you can't reach the BIOS.
- **Solution:** put a cheap display card (GTX 1070-class, or a $25 Quadro K620/P400) in the **primary** x16 slot and the Tesla in a **secondary** x16 slot. If the BIOS picks the lowest-numbered slot as primary, a Tesla there = black screen.
- Server boards (Dell iDRAC, HP iLO, Supermicro IPMI) give you remote video for free. This is the real advantage of servers over workstations.

## 4. Power: three separate traps

1. **Tesla P100 / P40 / V100 use an 8-pin EPS (CPU-style) connector, not PCIe 8-pin.** They look identical and are wired differently. **Forcing a PCIe 8-pin cable can destroy the card and the board.** Use the dedicated EPS cable (Dell/HP riser→EPS cables are model-specific).
2. **Proprietary motherboard power:**
   - **HP Z-series** uses +11 V standby. Using a standard ATX PSU needs a 24→18-pin adapter **with a buck-boost converter** (a visible black lump mid-cable; ~$11 on eBay). A ~$20 adapter without it won't power on. Verify with a multimeter *before* connecting the board: one pin on the 18-pin output should read ≈11 V standby.
   - **Dell T3610/T5610/T5810** have an ATX-shaped 24-pin that is **not ATX-wired**. Plugging a standard PSU risks frying the board. They need Dell's own PSU, power-distribution board, and harness (~$35 kit). I nearly planned around this wrongly.
   - Rule: **if it's an OEM board, keep it in the OEM chassis with the OEM PSU** unless you have a verified pinout and adapter.
3. **Budget wattage honestly:** P100 250 W TDP (observed ~50–60 W in active inference, higher on prompt processing and far higher on fine-tuning). A 700 W unit covers P100 + 1070 (~550 W peak). Dual PSUs in servers need both populated for GPU rated power.

## 5. Cooling

Datacenter cards are **passive** (no fan). They expect a server's fan wall.

- In a tower/bench: you need a **shroud + a fan that moves real air** (server-style 80 mm, or a 120 mm). **A P100 with no forced air thermal-throttles in ~15 minutes** under load. [community + my plan; I verified fan-on before any load test]
- Servers (R720, DL380p, T620) cool passive Teslas natively; check for the vendor's GPU fan/airflow option and solid slot covers.
- **Inference is light; training/fine-tuning is not.** Inference holds ~50–60 W; QLoRA runs hours at 150–200 W. Burn-in with your real workload and watch `nvidia-smi` temperatures before trusting the rig unattended.
- Ex-mining and ex-datacenter cards may have thermal wear. Test the card on arrival.

## 6. PCIe slots and lanes

Physical x16 ≠ electrical x16. Check the board's slot table.

On the Z420: slots 2 and 5 are real x16 Gen3; slot 4 is x8 electrical; slots 1 and 3 are x1/x4 (open-ended). Put the Tesla in a true x16.

For inference you don't need a lot of PCIe bandwidth if the weights are GPU-resident. It does matter for (a) load time, (b) layer-splitting across cards, (c) streaming from RAM.

Idle GPUs may report Gen1 at idle (power state); they train up under load. Don't panic.

## 7. Form factors that don't work

| Form | Verdict |
|---|---|
| **Blade servers** (Dell M-series, HP c7000) | ❌ No PCIe slots |
| **Multi-node sleds** (Dell C6220, Supermicro Twin) | ❌ density box, not a GPU box |
| **1U rack servers** | ❌ for double-wide cards |
| SFF / USFF / mini-ITX desktops | ❌ no room, no spare 250 W |
| 2U servers, tower servers, workstations | ✅ |

## 8. Software traps (Pascal)

- **Pascal (P100/P40/1070/1080) is a legacy architecture.** Newest CUDA 13 dropped it. Pin the **580.x driver** and CUDA 12.x. [measured on my bench]
- **P100 = compute capability 6.0 (sm_60), unusual among Pascal.** Mainline llama.cpp routes sm_60 through a FAST_FP16 path that **silently degrades math accuracy** (reported KL divergence ~2000× worse; roughly 1 in 20 greedy tokens flips) [community, issue #25593]. The fix is a 3-line carve-out that is **not merged upstream as of Sept 2026.** Use a build that has it (TurboQuant+, buun, or PXA — see [setup](06-setup-guide.md#3-inference-engine)). GTX 1070/1080 (sm_61) are unaffected. P40 is sm_61 and unaffected.
- **Ollama pins:** versions ≥ 0.32.11 stopped shipping the Pascal CUDA runner, so cards silently fall back to Vulkan/CPU. Bench-safe window I used: **0.32.5–0.32.10.** [measured/verified from GitHub issues] Or build llama.cpp yourself with `-DCMAKE_CUDA_ARCHITECTURES="60;61"`.
- **No Flash Attention** on Pascal in Ollama; no tensor cores; no FP8.
- **Don't quantize the KV cache** on Pascal without a measured test: q8 KV was 21–42 % slower at 72k context in a community 545-run suite. Keep KV f16. [community]
- **Q3_K quants are slower than Q4_0 on Pascal** despite being smaller (no dp4a). Q4-class is the floor. [community]
- PyTorch / ComfyUI on newer stacks are less reliable. llama.cpp legacy paths keep working.

## 9. Wake/sleep and BIOS "helpful" screens

- Workstations like the Z420 have **no BMC**. Wake-on-LAN is flaky across VLANs, and an F1 "hardware warning" POST screen (open-air builds trip fan/header sensors) will **halt unattended boot.** Disable "Halt on errors"/POST messages in BIOS.
- Servers with iDRAC/iLO/IPMI can be powered on remotely regardless of OS state. This is the best argument for a $100 R720.
- Set "AC power recovery" deliberately.

## 10. Marketplace traps

1. **eBay multi-variant listings ("$X to $Y"):** the shown price is the **floor config** (often no CPU, no RAM, no drives, no GPU); the title advertises the **top config**. I fell for this *twice*. Open every listing, check Item Specifics → RAM/CPU, and look for a variant dropdown.
2. **Never quote or compare prices from a search-results page.** Search is for discovery only.
3. **Photo-verify RAM labels and read the seller's description against them.**
4. **Tesla cards sold "for parts/untested"** are a coin flip; prefer sellers with returns.
5. Prices drift. Re-check before buying; use the numbers in this repo as a band.

## One-line checklist

> 4G decoding? · RAM dialect? · Video out? · EPS power? · Board power adapter? · Forced airflow? · Real x16 slot? · Driver/CUDA pin? · Fixed-config listing?

The printable version lives in [`checklists/buyer-checklist.md`](../checklists/buyer-checklist.md).
