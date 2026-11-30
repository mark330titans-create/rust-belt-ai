# 08 — Power, cooling, and running costs

## Power draw (what I know)

| State | Draw |
|---|---|
| Tesla P100 active inference | **~50–60 W** [measured, per GPU] (TDP 250 W; do not size the PSU on this) |
| P100 under heavy prefill / fine-tuning | 150–250 W |
| P40 idle | 8–9 W [community] |
| V100 PCIe idle | 40–45 W (no low-power states) [community] |
| 2U server with GPU, on and idle | ~100–150 W |
| 2U server "off" (BMC alive) | 10–20 W |

**PSU sizing:** P100 + 1070 peaks near 550 W; a 700 W ATX unit covers it with margin.

## The not-running-24/7 playbook

Servers and workstations have no sleep state worth using. The menu is ON or OFF. Cold boot takes **2–4 minutes of POST** before the OS starts.

Recommended pattern:

1. **Keep the always-on stuff on a cheap low-wattage box** (mini PC, thin client). DNS, reverse proxy, automation, chat UI.
2. **The GPU node sleeps.** It earns its keep by being off.
3. **Wake:** IPMI/iDRAC/iLO (`ipmitool chassis power on`) on servers; Wake-on-LAN or a smart plug + BIOS auto-power-on on workstations.
4. **Sleep:** a systemd timer that shuts the machine down when `nvidia-smi` utilization ≈ 0 and no active sessions for 30–60 minutes.
5. **Wait for readiness** (poll the API) before sending a request, then notify.

Rough economics: a 4 h/day duty cycle vs 24/7 saves ~2.5–3 kWh/day, around $10–15/month at typical US electricity rates. A $100 R720 pays its own power bill if you're disciplined.

**Never put DNS/automation/anything that wakes the node on the node that turns off.**

## Wake-on-LAN reality

- Works from full shutdown only, and is unreliable across VLANs.
- BIOS "hardware warning" screens will stop an unattended boot even if WoL works. Fix: disable halt-on-error / POST messages.
- A server BMC is the proper solution. A workstation without a BMC needs WoL plus patience, or a smart plug.

## Cooling

- Passive Tesla = needs forced airflow. Server fan walls do it natively; towers/benches need a shroud + fan. **No load tests until the fan is verified spinning.**
- Watch: `nvidia-smi --query-gpu=temperature.gpu,power.draw,utilization.gpu --format=csv -l 1`
- Fine-tuning is a different thermal class from inference. Burn in at 150 W+ for 2 hours before committing.
- Dust and steel filings are conductive: clean thoroughly if you cut a case.

## Noise

| Host | Noise |
|---|---|
| Z420/Z620 | Quiet (until you add a loud fan on the GPU) |
| T620/T630 | Office-tolerable |
| R720 / DL380 | Loud. Garage/basement |
| 4U GPU chassis | Very loud |

## Storage

- Put models on an SSD: an 18 GB model loads in ~35 s from SSD vs ~3 min from HDD.
- NAS-backed cold archive is fine for storage, not for loading (≈110 MB/s on 1 GbE).
- If you use LVM thin or similar, watch free space. A volume group with 4 MB free blocked growing a container disk for me. Bind-mount a host directory instead.
