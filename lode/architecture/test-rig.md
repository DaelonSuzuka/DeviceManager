# The Physical Test Rig

The bench that DeviceManager exists to automate, as drawn by the operator (2026-07).

```mermaid
graph TD
    DESK[desktop] -->|SSH| CC[control computer]
    TS[touchscreen] --- CC
    DESK -->|USB programmer| TUNER

    CC <-->|serial| RADIO[radio]
    CC <-->|serial| METER[wattmeter]
    CC <-->|serial| ASW[antenna switch]
    CC <-->|"serial1 (shell)"| TUNER[tuner DUT]
    CC <-->|"serial2 (data)"| TUNER

    RADIO ==>|RF| METER
    METER ==>|RF| TUNER
    TUNER ==>|RF| ASW
    ASW ==> DL1[dummy load 1]
    ASW ==> DL2[dummy load 2]
    ASW ==> DL3[dummy load 3]
```

## The Interposer Board

Bench/development units do not run the product's regular processor. An **interposer
board plugs into the MCU socket on the unit's board** — production boards ship with
socketed MCUs, so any unit can be interposed. The interposer carries a different chip
model from the same PIC18 family with more pins — the extra pins provide the dedicated
extra serial ports. The USB programmer connection and both serial lines (shell + JUDI data)
land on the interposer. **None of these are product features; they exist only while a
unit is on the bench.**

The swap is always **within one PIC family** (e.g., a 57K42 interposed where a 46K42
lives in production). PIC package variants within a family differ in pins, RAM, ROM,
and peripheral *counts*, but always share the same peripheral *types and interfaces* —
so code is compatible across packages of a family. Code is NOT compatible across
families (K42 vs. Q41), and the interposer is never used to cross families.

## Topology Notes

- **RF path:** radio → wattmeter → tuner → antenna switch → one of three dummy loads.
  The wattmeter (Alpha4510A reference meter) sits *upstream* of the DUT, measuring what
  enters the tuner.
- **Two machines:** an industrial mini-PC on the bench runs DeviceManager; the
  operator works on it from the desktop via a VS Code remote workspace over SSH. The
  attached touchscreen is barely interacted with. The desktop also holds the USB
  programmer wired to the tuner, so firmware flashing happens from the desktop, not
  the control computer.
- **Dual serial to the DUT:** dev-build tuner firmware exposes the debug shell and the
  JUDI data stream on separate serial ports. This is the physical resolution of the
  abandoned shell/JUDI single-UART multiplexing experiment recorded in the firmware
  lode (`src/os/lode/judi.md`): dedicated ports made the mux unnecessary.

- **Shell is a manual side-channel:** DeviceManager doesn't usually open the DUT's
  shell port. Automated work goes over the JUDI data port.
- **Protocols per link:** each device speaks its own protocol — radio is Kenwood CAT,
  wattmeter is the Alpha4510A's native CSV stream, switch/tuner/DUT are JUDI. See the
  adapter table in [../plugins/devices.md](../plugins/devices.md).

- **Dummy loads are fixed cans:** 50 Ω (matched), plus 15 Ω and 300 Ω (operator ~90%
  sure of those two values). The mismatched loads give known-SWR test points
  (15 Ω → ~3.3:1, 300 Ω → 6:1) — what the reverse/check plans switch to.

## See Also

- [../plugins/calibration.md](../plugins/calibration.md) — what the rig is used for
- [pic18-ecosystem.md](pic18-ecosystem.md) — the DUT firmware side
- [../networking/summary.md](../networking/summary.md) — remote device sharing
