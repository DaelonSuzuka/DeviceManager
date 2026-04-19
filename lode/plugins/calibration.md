# Calibration System

## Purpose

The calibration app is the **production calibration pipeline** for LDG's entire antenna tuner lineup. It supports data captures and correction table generation across the full range of tuners. The most business-critical app in the repo — it's what ships product out the door.

For the AT-600ProII/AT-1000ProII specifically, the firmware is complete except for calibration data — the polynomial coefficients that convert raw ADC voltage readings into accurate watt/SWR readings. Other tuners have similar calibration needs with tuner-specific measurement workflows.

## Test Bench Setup

```mermaid
graph TD
    CC[Control Computer<br/>DeviceManager] -->|serial| TUNER[CalibrationTarget<br/>AT-600/1000ProII DUT]
    CC -->|serial| RADIO[Radio<br/>Yaesu FT-891/FT-991]
    CC -->|serial| METER[Alpha4510A<br/>Reference Power Meter]
    TUNER -->|RF path| ASW[Antenna Switch<br/>DTS-6]
    ASW --> DL1[Dummy Load 1]
    ASW --> DL2[Dummy Load 2]
    ASW --> DL3[Dummy Load 3]
    METER -.->|couples RF| TUNER
```

## Calibration Approach

For each frequency band, fit a **degree-2 polynomial** mapping target ADC volts → reference meter watts. The specific fitting and table format varies by tuner model, but the general approach is:

- **Forward calibration**: `m_fwd = a*t_fwd_volts² + b*t_fwd_volts + c`
- **Reverse calibration**: `m_rev = a*t_rev_volts² + b*t_rev_volts + c`

The polynomial coefficients `{a, b, c}` per band become C header arrays (for AT-600/1000):
```c
forwardCalibrationTable[] = {{a, b, c}, ...};  // one entry per frequency band
reverseCalibrationTable[] = {{a, b, c}, ...};
```

## Data Collection Workflow

1. Select plan (forward, forward_attenuated, reverse, check)
2. CalibrationWorker iterates (freq, power) combinations
3. For each point: keys radio, waits for stabilization, collects 10 samples
4. Rejects unstable samples (m_fwd >10%, m_rev >5%, t_fwd >10% variation)
5. Stores mean + raw arrays per point in timestamped result JSON

## Plan Types

| Type | Purpose | Powers | Notes |
|------|---------|--------|-------|
| forward | Forward power path calibration | 4-5 levels | Split per-band for 1000W (amp needs retuning) |
| forward_attenuated | Low-power forward calibration with attenuator | 9 levels | Extends ADC accuracy to low-power region |
| reverse | Reverse/reflected power path calibration | 8 levels, up to 50W | Measures into mismatched load |
| check | Post-calibration verification sweep | 12 levels, up to 200W | Widest power range, validates polynomials |
| test | Development/quick test | 6 levels | Small frequency subset |

## Result Data Fields (per measurement point)

| Field | Description | Source |
|-------|-------------|--------|
| freq, power | Test parameters | Plan |
| m_fwd, m_rev, m_swr | Forward/Reverse watts, SWR | Alpha4510A meter |
| m_freq | ⚠️ Actually **temperature** (bug) | Alpha4510A meter |
| m_temp | ⚠️ Actually **frequency** (bug) | Alpha4510A meter |
| t_fwd_volts, t_rev_volts | Raw ADC voltages | CalibrationTarget DUT |
| t_mq | Match Quality | CalibrationTarget DUT |
| t_fwd_watts, t_rev_watts | Computed power | CalibrationTarget DUT |
| t_swr, t_freq | Computed SWR, measured freq | CalibrationTarget DUT |
| raw.* | 10 raw samples per field | Worker |

## Known Bug (Cosmetic) — ✅ FIXED

The meter's frequency and temperature fields were previously swapped in `worker.py`. `m_freq` was receiving temperature data and `m_temp` was receiving frequency data. Fixed to use the correct keys. Neither field was used downstream — frequency comes from the radio VFO setting, temperature is purely diagnostic.

## Key Files

| File | Role |
|------|------|
| `src/plugins/apps/calibration/worker.py` | Core engine: stabilization, sampling, result writing |
| `src/plugins/apps/calibration/results_tab.py` | Polynomial fitting + C header generation |
| `src/plugins/apps/calibration/graph_tab.py` | Visualization with fit overlays |
| `plans/` | Plan JSON definitions |
| `results/` | Timestamped measurement data |
| `plan_generator.py` | Plan creation utility |

## See Also
- [../plugins/apps.md](../plugins/apps.md)
- [../architecture/summary.md](../architecture/summary.md)