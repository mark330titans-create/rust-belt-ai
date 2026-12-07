# Buyer checklist — run before you click Buy

Copy this, fill it in per listing.

**Listing URL:** ____  **Price:** ____ + ship ____  **Return policy:** ____

## Listing integrity
- [ ] Opened the actual listing (not just the search result)
- [ ] No price range / no variant dropdown, **or** I selected the exact variant and the price changed to match
- [ ] Item Specifics: CPU ____ · RAM ____ · Storage ____ · GPU ____
- [ ] Photos show what the title claims (RAM labels, CPU, ports)
- [ ] Seller rating ≥ 98 % and returns accepted

## Platform
- [ ] Exact model + board revision: ____
- [ ] **Above-4G Decoding** is supported (proven-list model, ReBAR vendor list, or BIOS screenshot)
- [ ] CPU generation: ____ (E5 v1/v2 = no AVX2; fine for GPU-resident inference)
- [ ] Not Westmere/pre-AVX
- [ ] Has real PCIe x16 (electrical) for the GPU: slot ____
- [ ] Video-out plan: onboard / BMC / display card ($25)
- [ ] Remote management: none / WoL / iDRAC / iLO / IPMI

## Memory
- [ ] Platform's official table says: UDIMM / RDIMM / ECC required? ____
- [ ] RAM in the listing matches (type, speed, ranks, ECC)
- [ ] Not relying on RAM from another machine without checking its dialect

## Power
- [ ] PSU in the machine, wattage ____ (≥ 700 W for 1 Tesla + 1 extra GPU)
- [ ] If OEM board + external ATX PSU: adapter has the required converter / pinout is verified
- [ ] GPU power connector on the card: **EPS 8-pin** (Tesla) vs PCIe — cable ordered accordingly
- [ ] Model-specific riser→EPS cable (Dell servers)

## Cooling
- [ ] Passive card → fan wall (server) or shroud + fan ordered
- [ ] Clearance for a 10.5" card

## GPU
- [ ] Return window long enough to run a 30-minute thermal test
- [ ] Not "for parts / untested"
- [ ] Price near the current floor for that card (see `data/gpu-prices.json`, refreshed weekly; a P100 was $191–250 delivered on 2026-12-07). Compare delivered price including import fees, and ignore SXM2 adapter boards
- [ ] Driver plan: 580.x pinned; CUDA 12.x

## Total cost
Host ____ + GPU ____ + RAM ____ + adapters/cables ____ + cooling ____ + display card ____ = **$____**

If any box is unchecked and you can't resolve it from a manual or the seller, **don't buy yet.**
