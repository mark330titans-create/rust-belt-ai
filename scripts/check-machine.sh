#!/usr/bin/env bash
# check-machine.sh — read-only inventory for judging a machine as an AI inference host.
# Makes no changes. Run as a normal user; some lines (dmidecode) are fuller with sudo.
set -u

hr() { printf '\n== %s ==\n' "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }

hr "System"
if have dmidecode && [ "$(id -u)" -eq 0 ]; then
  { dmidecode -s system-manufacturer; dmidecode -s system-product-name; dmidecode -s bios-version; dmidecode -s bios-release-date; } 2>/dev/null
else
  cat /sys/devices/virtual/dmi/id/sys_vendor /sys/devices/virtual/dmi/id/product_name \
      /sys/devices/virtual/dmi/id/bios_version /sys/devices/virtual/dmi/id/bios_date 2>/dev/null
fi

hr "CPU"
lscpu | grep -E "Model name|Socket|Core|Thread|Flags" | sed 's/Flags:.*/Flags: (see below)/'
flags=$(grep -m1 '^flags' /proc/cpuinfo)
for f in avx avx2 avx512f fma; do
  if echo "$flags" | grep -qw "$f"; then echo "  $f: yes"; else echo "  $f: NO"; fi
done

hr "Memory"
free -h | head -2
if have dmidecode && [ "$(id -u)" -eq 0 ]; then
  dmidecode -t memory 2>/dev/null | grep -E "Size:|Type:|Type Detail|Speed:|Manufacturer|Part Number|Error Correction" | grep -v "No Module" | sort | uniq -c
else
  echo "(run with sudo for DIMM type/ECC/speed detail)"
fi

hr "PCIe GPUs / 4G decoding signals"
if have lspci; then
  lspci -nn | grep -iE "vga|3d|nvidia|amd/ati" || echo "no GPU found"
  for addr in $(lspci | grep -iE "nvidia|vga|3d" | awk '{print $1}'); do
    echo "--- $addr"
    lspci -vv -s "$addr" 2>/dev/null | grep -E "Region|LnkCap:|LnkSta:" || true
  done
else
  echo "lspci not installed"
fi
echo "-- kernel messages about BAR/resource problems:"
dmesg 2>/dev/null | grep -iE "failed to assign|no space for|BAR .*can't|pci=realloc" | head -10 || true
echo "-- kernel cmdline: $(cat /proc/cmdline)"

hr "NVIDIA driver"
if have nvidia-smi; then
  nvidia-smi --query-gpu=name,driver_version,memory.total,temperature.gpu,power.draw,pcie.link.gen.current,pcie.link.gen.max --format=csv
else
  echo "nvidia-smi not found (driver not installed or no NVIDIA GPU)"
fi

hr "Storage"
lsblk -d -o NAME,SIZE,ROTA,MODEL | head -20
df -h / | tail -1

hr "Remote management"
if have ipmitool; then ipmitool mc info 2>/dev/null | head -5 || echo "no BMC responded"; else echo "ipmitool not installed (BMC unknown)"; fi

hr "Notes for the reviewer (human or agent)"
cat <<'EOF'
- No AVX2 flag is fine for GPU-resident inference, bad for CPU-only.
- A GPU line with no "Region" memory assigned, or "no space for", means 4G decoding failed.
- Xeon with no iGPU and no GPU listed means you need a display card to see BIOS.
- Check the RAM type against the platform's official memory table before buying more.
EOF
