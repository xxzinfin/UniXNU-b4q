# UniXNU-b4q · Galaxy Z Flip4

[中文说明](README.zh-CN.md) · [Port source](https://github.com/xxzinfin/xiaomi-pad6max-macos/tree/db526459ddff34bf8a5f358d0e4f909244585a6e/b4q) · [Sources and credits](UPSTREAM.md) · [QEMU trace summary](evidence/qemu.json)

Can the Snapdragon 8+ Gen 1 work from the Xiaomi Pad 6 Max project be reused on the Samsung Galaxy Z Flip4? This repository collects the adaptation, tests and lab notes for the unfolded **1080 × 2640 inner panel**.

**Current result** — The macOS 27.3 (26C5035r) development kernel reached `IOFindBSDRoot` on QEMU virt. It waited for a root device. The test used synthetic storage. There is no mounted macOS root, native Flip4 boot, confirmed panel output or desktop.

**Do not flash this project.** The inherited Xiaomi installer, partitions, firmware and release images are unsafe for a Flip4. No phone image is distributed here.

## Run a local check

Use Git, Python 3.9+ and a C11 compiler. The check runs offline after checkout. It needs no phone, root access, Apple software images or submodule download.

```sh
git clone https://github.com/xxzinfin/UniXNU-b4q.git
cd UniXNU-b4q
python3 -B tools/public_check.py
```

This runs six mocked device checks and compiles the actual port's C diagnostics in a temporary directory. It tests READ(10) against fake EFI media, ten simultaneous touches, fold cancellation, and three cycles of simulated A730 page mapping and release. It does not run XNU.

To browse the full Yudi-based source locally, run `git submodule update --init sources/b4q-macos`. The [standalone patch](patches/yudi-b4q-inner.patch) contains the same changes against [Yudi e2a7c89](https://github.com/a414339491-source/xiaomi-pad6max-macos/commit/e2a7c895f39b3beb2853afc6fcd0fd52752d90cc). The check also compares its extracted B4Q files with the submodule when present.

## Where work stands

| Area | Observed | Next useful contribution |
| --- | --- | --- |
| Boot | Android userspace parses and copies Mach-O segments. QEMU reaches BSD root discovery. | Validate firmware handoff and memory ownership on the exact Samsung bootloader revision. |
| Inner panel | Buffer bounds and coordinate tests pass. | Confirm inherited scanout address, stride and color order before changing panel state. |
| Storage | Synthetic GPT, SHNGROOT v2 and read-only UFS callbacks exercised in the lab. | A read-only block provider visible to XNU, with tests for short reads and media changes. |
| Adreno 730 | A730v3, 16 KiB to 4 KiB mapping and PM4 NOP tested in memory. | Validate GMU power, firmware, SMMU and interrupts on Samsung hardware. |
| STM touch | FIFO decoding and cancellation simulated. | Connect QUP I²C and IRQ delivery to IOHID. |

The test handset reports an F721N bootloader and F7210 software identifiers. Do not infer board or bootloader compatibility from Android's model field. The cover panel is out of scope. [USB-C research](external-display/README.md) is separate. HPD was observed, native DisplayPort video remains unconfirmed.

## Reproducing the lab work

The [Phase 4 handoff](phase4/README.md), [earlier XNU experiments](bringup/README.md) and [Yudi port build notes](https://github.com/xxzinfin/xiaomi-pad6max-macos/blob/db526459ddff34bf8a5f358d0e4f909244585a6e/b4q/README.md) describe different stages. The recorded [QEMU result](evidence/qemu.json) is a filtered prior run. The full build needs an Apple Silicon Mac, pinned upstream sources, SDKs, matching Apple inputs and device-specific captures. The public checkout alone cannot reproduce that kernel build. The original Mac launchers assume a populated workspace and some interact with a USB handset. Read the [lab notes](LAB.zh-CN.md) before using them.

[Open an issue](https://github.com/xxzinfin/UniXNU-b4q/issues) with a small reproducible case, the commit used, and whether the result came from a host test, QEMU, Android userspace or native hardware. Please omit serials, raw logs, firmware, partition dumps, device trees and keys. [Upstream attribution](UPSTREAM.md) identifies the original authors and which parts changed here.
