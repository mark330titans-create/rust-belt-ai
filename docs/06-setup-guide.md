# 06 — Setup guide

Target: a Linux box (Debian/Ubuntu/Arch/Proxmox) with a Pascal-class Tesla, serving an OpenAI-compatible API.

> Commands are examples. Pin versions; Pascal support is in a narrowing window.

## 0. Before you power anything on

- [ ] Run [`scripts/check-machine.sh`](../scripts/check-machine.sh) on any machine you already own to see what it can do.
- [ ] Walk the [buyer checklist](../checklists/buyer-checklist.md).
- [ ] Verify standby voltage on any HP 24→18-pin adapter with a multimeter (~11 V on one pin) **before** connecting the board.
- [ ] Confirm the P100's power cable is an **EPS 8-pin**, not PCIe.

## 1. Hardware bring-up (one variable at a time)

1. **Bare POST:** CPU + heatsink, **one** RAM stick, display card in the **primary** x16 slot. Monitor on the display card. Power-on may need a screwdriver across the case-header power pins if there's no case button.
2. **BIOS:**
   - Record the **boot-block date** (affects CPU upgrade options only).
   - **Enable Above-4G Decoding.** This is the one that matters.
   - Slot Settings → Limit PCIe Speed = **Auto**.
   - Disable **Halt on error / POST messages** (otherwise headless boot hangs).
   - Set AC power recovery as you prefer.
3. **Fill RAM** in the platform's population order, boot and confirm total.
4. **Install the Tesla** in a secondary x16 slot. **Mount the shroud + fan and confirm it spins.** Connect EPS. Physically support the far end.
5. **Verify BAR:**
   ```bash
   lspci -nn | grep -i nvidia
   lspci -vv -s <addr> | grep -iE "Region|Memory at"      # want an address above 0x100000000
   dmesg | grep -iE "BAR|failed to assign|no space for"
   ```
   If it fails: confirm 4G decoding is really on → add `pci=realloc` to the kernel cmdline → only then consider `pci=nocrs` or removing RAM.

## 2. Driver

```bash
# Pascal ends at the 580.x legacy branch. Pin it.
nvidia-smi          # should list the P100 with ~16 GB
```

- Stay on **580.x** and **CUDA 12.x** (12.4 is the combination in the upstream issue).
- Hold the driver package so unattended upgrades don't replace it.
- If you virtualize (Proxmox LXC), install the driver on the **host** and pass `/dev/nvidia*` to containers.

## 3. Inference engine

Use a build with the **sm_60 fix** (the P100 only; the 1070/P40 don't need it).

| Option | Notes |
|---|---|
| **TurboQuant+ llama.cpp** fork | Has the fix (KL divergence ~0.0023 → ~0.000001). **Build from source**; Linux prebuilts are CPU/Vulkan only |
| **buun-llama-cpp** | Same fix lineage; build from `main` |
| **PXA** (fork of ik_llama.cpp) | Built specifically for P100/V100/1080 Ti. Prebuilt tarball or container. Reported +61 % prefill over mainline on 2×P100 [community] |
| Mainline llama.cpp / vanilla Ollama | ❌ for the P100 until upstream merges the carve-out (issue #25593) |

Optional patch for MoE models on the P100: see [10 — Patch log (dp4a)](10-patches-dp4a-sm60.md). Gain on the safe build is small (~2–3% decode).

Build:

```bash
cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="60;61" -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release -j$(nproc)
```

If you use **Ollama** anyway (easiest): stay on versions **0.32.5–0.32.10** and verify both cards appear in `nvidia-smi` after any update. Newer builds quietly fall back to CPU.

## 4. First inference (sanity)

```bash
./build/bin/llama-server -m /models/model.gguf -ngl 999 -c 32768 --port 8080
```

- Start with a **small** model (7–9B Q4) to prove the stack works.
- Then a 30–35B **MoE** Q4 across both cards:
  ```bash
  llama-server -m moe-35b-a3b-Q4_K_M.gguf -ngl 999 --tensor-split 16,8 -c 98304 --port 8080
  ```
  `--tensor-split` weights by VRAM (16 GB : 8 GB). Check `nvidia-smi` for both cards at ~90 % full.
- Keep **KV cache f16** (don't pass `--cache-type-*`).
- Keep the **Q4_0/Q4_K_M** floor; avoid Q3_K on Pascal.
- Watch temperatures while it runs.

**Context sizing (measured on a hybrid MoE with few KV layers):** 96K context f16 KV ≈ 1.9 GiB; 128K ≈ 2.5 GiB. Dense models with all layers carrying KV cost far more. Compute yours before choosing a context.

## 5. Serving multiple models

One model resident at a time on 24 GB. Use **llama-swap** to present a single OpenAI-compatible endpoint that starts/stops `llama-server` processes on demand and evicts the incumbent.

Minimal `config.yaml` idea:

```yaml
models:
  big-moe:
    cmd: llama-server --port ${PORT} -m /models/moe-35b-a3b-Q4_K_M.gguf -ngl 999 --tensor-split 16,8 -c 98304
    ttl: 0            # keep warm
  small-9b:
    cmd: llama-server --port ${PORT} -m /models/9b-Q5_K_M.gguf -ngl 999 --device CUDA0 -c 32768
    ttl: 600          # unload after 10 min idle
hooks:
  on_startup:
    preload: [big-moe]
```

Why: a 22 GB model sitting at idle occupies the whole pool; a systemd unit per model can never coexist. Small models get `--device CUDA0` (the P100 alone, faster than splitting).

Validate: `llama-swap -config config.yaml -validate`. Test eviction by requesting a small model while the big one is resident (mine answered in ~8 s).

**Reusing Ollama models:** the `image.model` blob in `~/.ollama/models/blobs` *is* the GGUF. Copy it out (via the manifest's mediaType `application/vnd.ollama.image.model`) instead of redownloading. Don't run a long copy under an SSH `timeout`; run it with `nohup`.

## 6. Front-ends

- **Open WebUI** pointed at the OpenAI-compatible endpoint.
- **Coding agents** (opencode, etc.) as an OpenAI-compatible provider. Mark `tool_call: false` for any model that can't call tools.

## 7. Verify it's actually good (do this before you trust it)

1. **Tool-call test:** ask each model to read a file whose contents it can't know. Read the *log*, not the exit code. A model that invents a plausible answer is the dangerous one. (One 8B reasoning model did.)
2. **Task completion over tokens/sec.** A community bake-off showed a 59 t/s model finishing **0/25** tasks while a 14 t/s model finished **21/25.** Record both.
3. **Long-session stability:** run an hour-class session. 5-minute peak benches hide repetition collapse.
4. **Thermals:** a 30–60 min sustained run, with the fan on.

## 8. Power management (optional)

See [08](08-power-cooling-ops.md). Short version: shut down after N idle minutes; wake with IPMI (servers) or WoL/smart-plug (workstations).

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Black screen, no BIOS | Tesla in the primary slot; no display card |
| No POST, no fans | Adapter lacks buck-boost (HP); wrong power adapter (Dell) |
| 2-blink thermal code at POST | CPU fan plug half-seated or in wrong header |
| Memory not detected | Wrong RAM dialect (non-ECC in a board that needs ECC; RDIMM in a UDIMM-only board) |
| `no space for [mem size 0x400000000 64bit pref]` | 4G decoding off or unsupported |
| GPU visible but inference on CPU | Ollama version too new, or llama.cpp built without `60;61` architectures |
| Weird/garbled quality on the P100 only | Mainline sm_60 FP16 bug; use a patched build |
| Thermal throttle in ~15 min | No forced air over a passive card |
| Unattended boot hangs | F1 hardware-warning screen; disable halt-on-error |
| 502 / crash on large requests | Model + KV exceeds pool; lower context |
