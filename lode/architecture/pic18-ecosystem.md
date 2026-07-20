# PIC18 Firmware Ecosystem (the other side of the wire)

Every device DeviceManager talks to on the LDG side runs firmware from the operator's
PIC18 ecosystem. This file is a **pointer map** — the authoritative knowledge lives in
the firmware repos' own lodes. Do not duplicate it here.

## Ecosystem Shape

All LDG products run PIC18 microcontrollers (K42/Q41 families), programmed in C (XC8 —
no C++, so ArduinoJUDI is unusable there). Product firmware repos live in
`P:\_LDG\_tuners\<product>\` and share infrastructure via git submodules:

| Submodule | Repo | Contents |
|-----------|------|----------|
| `toolchain/` | DaelonSuzuka/XC8-Toolchain | XC8 build toolchain + python venv |
| `src/os/` | DaelonSuzuka/K42-System-Libraries | Bare-metal superloop OS: tasks, shell, logging, buttons, system_time, **judi/** + **json/** |
| `src/peripherals/` | DaelonSuzuka/K42-Peripheral-Libraries | Header-only peripheral drivers (adc, uart, pps, timers, ...) |

**Each submodule carries its own `lode/`** — e.g.
`P:\_LDG\_tuners\AT-600ProIIv2\src\os\lode\` (judi.md, superloop.md, layers.md,
bug-register.md, ...) and `src\peripherals\lode\`. The operator says the AT-600ProIIv2
checkout is the most recent lode. Read those before touching firmware-adjacent work.

Builds use Makefiles + **cog** code generation (`cogfiles.txt`, `pinmap.py`,
`project.yaml` at repo root).

## Firmware-side JUDI (vs. the PC side)

Same protocol as codex speaks, radically different implementation (see
`src/os/lode/judi.md` in any product repo for depth):

- Inbound: chars accumulate with brace-depth tracking → jsmn tokenizes → keys matched
  by **gperf perfect hash**, regenerated every build by a cog block that regex-scans
  the project's `src/usb/messages.c` for `hash_*` identifiers (write `hash_foo`, next
  build materializes it)
- Outbound: `json_node_t` arrays — const, ROM-resident, pointing at live program
  variables; zero-allocation, no marshaling
- Protocol-specific logic is per-project in `src/usb/messages.c`; the OS judi module
  is project-agnostic
- Firmware lode expands JUDI as "JSON **UART** Device Interface"; the published spec
  says "JSON **Universal** Device Interface" (naming drift, same thing)

## JUDI doesn't ship today (not an invariant)

**All the serial/JUDI functionality is currently development tooling — none of it ships
to the customer.** Not a law, just current state: none of the products have a USB port
or other customer-accessible serial, so there's no reason to ship it. If a customer-facing
use ever justified it, it could ship. Retail firmware builds exclude shell and JUDI
(`USB_ENABLED` gating; JUDI + debug UART costs ~48% of a Q41's RAM). Every unit
DeviceManager talks to today is running a dev/instrumented build.

## PIC Family Facts (from operator)

- **K42 and Q41 are different PIC18 families used by different products** (one current
  product runs Q41). Code is not compatible across families.
- **Within a family, packages vary** in pin count, RAM, ROM, and peripheral counts,
  but peripheral types and interfaces are identical — code is compatible across
  packages of one family (e.g., 46K42 ↔ 57K42). This is what makes the bench
  interposer possible (see [test-rig.md](test-rig.md)).

## See Also

- [codex-engine.md](codex-engine.md) — the PC side of the same protocol
- [../plugins/devices.md](../plugins/devices.md) — device profiles that talk to this firmware
- [../plugins/calibration.md](../plugins/calibration.md) — already points at the firmware repos' calibration dirs
