---
type: domain
summary: Calibration plans, RF rig, measurement provenance and modeling, including the AT-600 ADC probe.
keywords: [calibration, Alpha4510A, TS-480, adc_probe, DataQueue]
line-budget: exempt
---
# Calibration System

## Purpose

The calibration app is the **production calibration pipeline** for LDG's entire antenna tuner lineup. It supports data captures and correction table generation across the full range of tuners. The most business-critical app in the repo — it's what ships product out the door.

For the AT-600ProII/AT-1000ProII specifically, the firmware is complete except for calibration data — the polynomial coefficients that convert raw ADC voltage readings into accurate watt/SWR readings. Other tuners have similar calibration needs with tuner-specific measurement workflows.

## Test Bench Setup

```mermaid
graph TD
    CC[Control Computer<br/>DeviceManager] -->|serial| TUNER[CalibrationTarget<br/>AT-600/1000ProII DUT]
    CC -->|serial| RADIO[Radio<br/>Kenwood TS-480HX]
    CC -->|serial| METER[Alpha4510A<br/>Reference Power Meter]
    TUNER -->|RF path| ASW[Antenna Switch<br/>DTS-6]
    ASW --> DL1[Dummy Load 1]
    ASW --> DL2[Dummy Load 2]
    ASW --> DL3[Dummy Load 3]
    METER -.->|couples RF| TUNER
```

## Hardware & Physics Context

### Alpha 4510A Reference Meter
- Factory temperature calibrated, validated 1% accurate across full spectrum up to ~3000W
- This is ground truth — all calibration polynomials map the tuner's sensor readings to this meter's readings

### Test Radio: Kenwood TS-480HX
- Rated to 200W, observed ~180W (normal)
- This limits the base `forward` and `reverse` captures to ~200W
- Higher power requires an external amplifier (manual tuning between bands → per-band split files)

### Tuner Sensor: Modified Bruene SWR Bridge
- Extremely cheap commodity components
- **Not frequency compensated, not power level compensated** — that's what calibration fixes
- Two output legs from a toroid inductively coupled to the feedline
- Each leg passed through a commodity diode to isolate direction (forward/reverse)

### The Diode Problem (Critical for Reverse Calibration)
- Forward leg: voltage is high enough that the diode is always conducting → well-behaved curve
- **Reverse leg**: when SWR is good, reverse power is very small (e.g., 100W forward vs ~1W reflected)
- The reverse voltage falls **below the diode's forward bias voltage** for a significant part of the usable range
- Below the knee, the ADC sees near-zero regardless of actual reverse power
- **Resolved (2026-07):** the knee is modeled physically, not with higher degrees.
  The detector obeys `V = alpha*sqrt(P) - beta`, inverting to `P = a*(V+V0)^2`
  with one global knee V0 per channel (~87 mV fwd / ~133 mV rev on the 600 at
  its pot settings). This expands to the same A/B/C quadratic the firmware
  already evaluates. A degree study (AT-600 `calibration/order_test.py`) showed
  degree-3/4 buys ~1% at measured points while inventing up to 8.5% error in
  data gaps and going non-monotonic on some bands — rejected.
- Reverse calibration strategy: backwards-fed real power (no pads), which covers
  the full protection regime (~150 W reflected at SWR 3:1) with data instead of
  extrapolation. The physics form carries any remaining extrapolation.

### Power Range Regions

The calibration data spans three regions that must be combined:

| Region | Source | Power Range | Purpose |
|--------|--------|-------------|---------|
| Low (attenuated) | `forward_attenuated` / `reverse_attenuated` | ~0.3–3W | Characterizes low ADC region, diode knee on reverse |
| Mid (radio-only) | `forward` / `reverse` | 5–200W | Main body of the curve |
| High (amplified) | `forward_1000w` / `forward_600w` | 200–1000W | Extends curve into high-power region |

Without all three, you'd be extrapolating — which is dangerous for polynomial fits.

## Calibration Approach (current, 2026-07)

Per band, degree-2 polynomials mapping target ADC volts → reference meter
watts — **but the fit procedure matters more than the model**:

- **Percent-of-reading weighting** (weight 1/max(P, 0.5)) — otherwise high-power
  residuals outvote QRP 100:1 and low-power data contributes nothing.
- **NO (0,0) anchor.** Zero volts does NOT mean zero watts — it means anything
  from zero up to the diode knee power. The origin anchor was the specific
  physics error distorting every shipped table's low end (AT-200's shipped
  zoom-mode readings run ~2.4x high at 1 W because of it).
- **Data hygiene before fitting:** drop ADC-clipped points (>= 4950 mV), drop
  amp fold-back points (power fell when drive rose), drop points where either
  instrument is below its floor (Alpha 4510: ~1.5 W).
- **Leave-one-out cross-validation as the referee.** LOO ~= fit error means the
  fit generalizes; a gap between them is overfitting, quantified.
- **Channel/band strategy by data coverage:** rich data (20+ well-spread
  points) earns the free quadratic; sparse data or mandatory extrapolation
  (reverse; bands with no high-power capture) gets the physics form
  `P = a*(V+V0)^2` expanded to A/B/C — identical firmware format.

Reference implementation: `P:\_LDG\_tuners\AT-600ProIIv2\calibration\`
(`refit.py`, `compare.py`, `diagnose.py`, `consistency.py`, `order_test.py`,
`final_tables.py`, `plots.ipynb`, `README.md` — the README carries the full
method, per-file trust verdicts, and the redesigned collection protocol).
Applied to the AT-600 firmware 2026-07 (commit 89ebeb2); AT-1000 candidate
tables generated (`AT-1000ProIIv2/calibration/pipeline_check.py`); AT-200
refresh planned (shipped tables are weakest below 25 W).

The polynomial coefficients per band become C header arrays:
```c
typedef struct { float a; float b; float c; } polynomial_t;
polynomial_t forwardCalibrationTable[NUM_OF_BANDS] = {{a, b, c}, ...};
polynomial_t reverseCalibrationTable[NUM_OF_BANDS] = {{a, b, c}, ...};
```

## Physics-Model Doctrine (fleet, 2026-07)

The shipping strategy for all three high-power tuners is the physics form
everywhere: `P = a_band * (V + V0)^2`, one global V0 per channel, expanded to
the firmware's A/B/C format. Rationale: per-design tables must survive lot
drift and unit spread; the free quadratic's extra golden-unit precision cannot
be decomposed into design-level vs unit-level shape without population data,
so it may not transfer. The physics form fits only design-level structure
plus one gain — and the production pot procedure transfers that gain.

**Key structural result:** V0/alpha = V_d/(20*k_v) — the pot fraction cancels.
The knee-to-gain ratio is pot-independent, so the single production pot-set
transfers the entire calibration shape; residual unit spread is parts only
(diode V_d, sampling caps).

**Parameters tie to the schematic** (each fitted value has an expected value):
`alpha = 20 * k_v * beta` (V per sqrt-W), `V0 = beta * V_d`, where k_v is the
voltage-sample fraction, beta the pot fraction, V_d the detector diode drop
(BAT46, ~0.25-0.3 V — NOTE: AT-200 schematic shows 1N34A but production has
been BAT46 for a decade+; schematics lag the BOM, trust the BOM).

| Product | sample network | fitted alpha_fwd | V0 fwd/rev (mV) | ADC rail lands |
|---------|----------------|------------------|-----------------|----------------|
| AT-200  | C1 trim + R4/C47 (distinct topology, R21/R22 scales fwd) | ~295 mV/sqrt-W | 67 / 66.5 | ~290 W |
| AT-600  | C40 30pF / C70 180pF | ~185 mV/sqrt-W | 90 / 132.5 | ~750 W |
| AT-1000 | C40 30pF / C70 220pF + C81 3.3pF | ~137 mV/sqrt-W | 74.5 / 65 | ~1300 W |

Cross-checks that must hold for any new fit: rail lands just above the product
rating; alpha ratios between products match the cap-divider ratios times the
pot-set ratios (600 vs 1000 closes to <1%); fwd/rev knee ratio reflects the
pot settings. A fit whose parameters violate these is announcing a bad capture.

Emitters: `emit_physics.py` in each product's `calibration/` directory
(AT-1000: `pipeline_check.py`). Capture doctrine: record the BOM era with
every capture — component substitutions invalidate prior data like pot
adjustments do.

## Data Provenance

### ⚠️ Result files are immutable ground truth

Each result file in `results/` encodes its lineage (device, date, plan type, band). They must never be merged or modified. The calibration pipeline should load them individually and combine at fit time.

**The existing notebooks violate this** — they expect pre-merged `fwd.json` / `fwd_attenuated.json` / `rev.json` files. The new per-band files (`fwd_XXXXXXXXX.json`) are additional data, not replacements.

### Calibration Data Locations

| Product | Path | Contents |
|---------|------|----------|
| AT-1000ProII | `P:\_LDG\_tuners\AT-1000ProIIv2\calibration\` | `fwd.json`, `fwd_attenuated.json`, `rev.json`, `fwd_01800000.json`–`fwd_28000000.json`, `calibration.ipynb` |
| AT-600ProII | `P:\_LDG\_tuners\AT-600ProIIv2\calibration\` | `fwd.json`, `fwd_attenuated.json`, `rev.json`, `fwd_01800000.json`–`fwd_28000000.json`, `calibration.ipynb` |

The `fwd_XXXXXXXXX.json` per-band files are the high-power (amp) data. The base `fwd.json` is the radio-only mid-power data. `fwd_attenuated.json` is the low-power region data. `rev.json` is reverse power data. All must be combined at fit time.

### Result File Structure

Top-level keys: `device`, `plan`, `data`. The `data` array contains measurement points. Use `jq` to inspect — never read directly (files can be very large).

```bash
# Quick peek at a data point (without raw arrays)
jq '.data[0] | del(.raw)' results/file.json

# Data length and plan info
jq '[(.data | length), .plan.name, .device.product_name]' results/file.json
```

## Accepted Friction

The biggest pain of calibration work is that **changing the calibration routines
requires restarting the whole app** — the routines are code, and the operator is
usually changing them precisely because the desired procedure isn't settled yet.
There is not much of a way around this; treat it as accepted cost, not a bug to fix.

## Run Lifecycle

Hook up a unit (interposer in the MCU socket — see
[../architecture/test-rig.md](../architecture/test-rig.md)) → run the desired plan
cycle → the result JSON is **copied back into the product's source repo**
(`P:\_LDG\_tuners\<product>\calibration\`) → processed there into calibration
polynomials → uploaded into the firmware.

## Fossil of Unknown Purpose

`worker.py stop()` sends `'\03'` (ETX / Ctrl-C) to the target, adjacent to commented-out
shell commands (`'version -j\n'`, `'calibrate\n'`) from when the worker drove the target
via the firmware shell. **The operator no longer remembers what the ETX is for**
(2026-07). It may be a harmless fossil or may still interrupt something in dev firmware —
verify on the bench before removing; don't delete it casually.

## Data Collection Workflow

1. Select plan (forward, forward_attenuated, reverse, check)
2. CalibrationWorker iterates (freq, power) combinations — **antenna is hardcoded to 1**
   (`self.switch.set_antenna(1)` in `start()`). Plans carry `ants` and `points` fields,
   but the worker ignores them; antenna changes for reverse/check runs are a manual
   bench operation, not plan-driven.
3. For each point: keys radio, waits for stabilization, collects 10 samples
4. Gates on m_fwd (10%) and m_rev (5%); `t_fwd` is a dead key, deliberately not a gate.
5. Stores mean + raw arrays per point in timestamped result JSON

### adc_probe (diagnostic, not a fit input)

Calibration → Run → `adc_probe` uses `adc_probe.py` instead of the normal worker.
AT-600ProII 18F57K42 bench image only; use the TS-480HX barefoot into the matched
load on DTS-6 port 1, bypass, auto tune off. Start RF off. The USB JUDI reply
is top-level `adc32`, often without an ID, so only one request is outstanding.
A valid idle reply is required before TX. Every point allows 350 ms to settle,
then collects at least 24 bursts plus a stable 10-reading Alpha window. Timeout
(750 ms per reply or 3 s per point) queues RX and stops; this needs a functioning
Qt loop and CAT link, not a hardware interlock. Check PTT on disconnect.

`results/*_adc_probe.json` stores `preflight`, `status`, `data[].adc32` (ordered
bursts), and any interrupted keyed point under `partial`. Meter samples are
per point, not synchronized one-to-one with bursts. Divide sums by 32: auto
paths are mV, fixed 4.096 V paths nominal mV, `vdd` raw ADC counts; `gain4`
and `rail` are counts, `acq` is ADACQL. The results pane shows paired differences
rather than legacy fits. `uv run python test_adc_probe.py` uses dummy ports.

## Plan Types

| Type | Purpose | Powers | Notes |
|------|---------|--------|-------|
| forward | Forward power path calibration | 4–5 levels, up to 200W | Radio-only; split per-band for 1000W (amp needs retuning) |
| forward_attenuated | Low-power forward calibration with attenuator | 9 levels, ~0.3–3W actual | Extends ADC accuracy to low-power region |
| forward_1000w | High-power forward calibration (with amp) | 4 levels, up to 1000W | Per-band files; amp retuned between bands |
| forward_600w | High-power forward calibration (with amp) | 5 levels, up to 600W | Per-band files; amp retuned between bands |
| reverse | Reverse/reflected power path calibration | 8 levels, up to 50W | Measures into mismatched load |
| check | Post-calibration verification sweep | 12 levels, up to 200W | Widest power range, validates polynomials |
| test | Development/quick test | 6 levels | Small frequency subset |

## Result Data Fields (per measurement point)

| Field | Description | Source |
|-------|-------------|--------|
| freq, power | Test parameters | Plan |
| m_fwd, m_rev, m_swr | Forward/Reverse watts, SWR | Alpha4510A meter |
| m_freq | Frequency | Alpha4510A meter |
| m_temp | Temperature | Alpha4510A meter |
| t_fwd_volts, t_rev_volts | Raw ADC voltages | CalibrationTarget DUT |
| t_mq | Match Quality | CalibrationTarget DUT |
| t_fwd_watts, t_rev_watts | Computed power | CalibrationTarget DUT |
| t_swr, t_freq | Computed SWR, measured freq | CalibrationTarget DUT |
| raw.* | 10 raw samples per field | Worker |

## Poly Fit Variables

The calibration polynomials map:
- **Forward**: `x = t_fwd_volts` → `y = m_fwd` (tuner's forward ADC voltage → meter's forward watts)
- **Reverse**: `x = t_rev_volts` → `y = m_fwd` (tuner's reverse ADC voltage → meter's forward watts as ground truth)

(The former `(0,0)` anchor is retired — see Calibration Approach. Zero volts
means "at or below the diode knee," not zero watts.)

## Worker Guards (planned — pair review before implementing)

`worker.py` improvements identified 2026-07, all in `update()` where a
completed point is in hand:

- **Clip guard**: `t_fwd_volts >= ~4800 mV` → skip remaining (higher) powers
  on this freq. Clipped points poisoned the AT-600 amp captures (80/40/30m
  pinned at 4995 mV while true power kept rising).
- **Fold-back guard**: `m_fwd < 0.6 * max-so-far this freq` → flag + skip
  band. The amp folded back at 21/28 MHz (220 W -> 18 W) and the garbage was
  recorded as data.
- **t_freq lock gate**: `t_freq == 65535` (firmware's failure sentinel) or
  ±20% off plan freq → tag the row with a quality flag. The AT-1000's
  self-contradictory 6m attenuated rows all carried t_freq=65535 — the DUT
  was announcing the data was bad and nothing listened.
- **Dead stabilization key — leave dead, delete the entry**: the stabilize
  dict's `'t_fwd'` key doesn't match field `'t_fwd_volts'`, so DUT-voltage
  stabilization never runs. This is a fossil of a failed experiment, NOT a
  bug to fix: stabilizing on tuner values stalls captures (near the knee the
  DUT's proportional noise + auto-range transitions make a 10% window
  unattainable). Principle: **stabilize on the reference, sample the
  measurand** — the DUT's spread is data (recorded in the raw arrays), not a
  gate. Delete the dead key so the code stops inviting someone to "fix" it
  into a capture-stalling regression.
- Sentinels, pot checkpoints, and pad/topology metadata need no worker
  changes: repeated plan points + new plan fields (plan is embedded verbatim
  in every result file, so metadata propagates automatically).

## Known Bug (Cosmetic) — ✅ FIXED

The meter's frequency and temperature fields were previously swapped in `worker.py`. `m_freq` was receiving temperature data and `m_temp` was receiving frequency data. Fixed to use the correct keys. Neither field was used downstream — frequency comes from the radio VFO setting, temperature is purely diagnostic.

## Key Files

| File | Role |
|------|------|
| `src/plugins/apps/calibration/worker.py` | Core engine: stabilization, sampling, result writing |
| `src/plugins/apps/calibration/results_tab.py` | Raw result display. ⚠ Its poly-fit + C header code is **legacy — ignore it**: it still uses the retired (0,0) anchor and unweighted free quadratic. Doesn't matter, because the raw data is moved to the product source repos and processed there (operator ruling 2026-07) |
| `src/plugins/apps/calibration/graph_tab.py` | Visualization with fit overlays (overlays use the same legacy in-app fits — fine for eyeballing, not for tables) |
| `plans/` | Plan JSON definitions |
| `results/` | Timestamped measurement data |
| `plan_generator.py` | Plan creation utility |
| `P:\_LDG\_tuners\AT-1000ProIIv2\calibration\` | 1000W calibration data + notebook |
| `P:\_LDG\_tuners\AT-600ProIIv2\calibration\` | 600W calibration data + notebook |

## Analysis Notebooks

| Product | Path | Purpose |
|---------|------|---------|
| AT-1000ProII | `P:\_LDG\_tuners\AT-1000ProIIv2\calibration\calibration_analysis.ipynb` | Graphs: raw scatter, poly overlay deg2/3/4, residuals, diode knee zoom, C header generation |
| AT-1000ProII | `P:\_LDG\_tuners\AT-1000ProIIv2\calibration\calibration.ipynb` | Original: generates C header tables (degree-2 only, pre-merged files) |
| AT-600ProII | `P:\_LDG\_tuners\AT-600ProIIv2\calibration\calibration.ipynb` | Original: generates C header tables (degree-2 only, pre-merged files) |

## See Also
- [../plugins/apps.md](../plugins/apps.md)
- [../architecture/summary.md](../architecture/summary.md)