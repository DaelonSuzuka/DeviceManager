# App Plugins

## Active vs. Historical

Only two apps are actually in use: **Servitor** (the real-time control panel) and
**Calibration** (the calibration runner). The rest are historical one-shot tools that
either accomplished their goal or dead-ended; they aren't hurting anything and are
deliberately kept around. Don't invest in them, but don't feel obligated to remove them.

## Tab Architecture

MainWindow creates a `PersistentTabWidget` populated with all discovered `*App` classes. ServitorApp is always first.

```mermaid
graph TD
    MW[MainWindow] --> PTW[PersistentTabWidget]
    PTW --> SA[ServitorApp]
    PTW --> TM[TunerMonApp]
    PTW --> DA[DiagnosticsApp]
    PTW --> AA[AntennaSwitchesApp]
    PTW --> CA[CalibrationApp]
    PTW --> RA[RelayTestApp]
    PTW --> MA[MeterTestApp]
    PTW --> LM[LogMonitorDockWidget]
```

## ServitorApp (`src/plugins/apps/servitor.py`)

The primary control interface. Contains:
- **RadioControls**: Power buttons, band buttons, mode selector, key button, timeout bar, tuning buttons (bypass/memory/full), stomp5 status
- **RadioInfo**: Display widget for current radio state
- **MeterInfo**: RF power meter display
- **CalibrationTargetInfo**: Calibration target display
- **DTS6Controls**: Antenna switching controls

### RadioControls Button Interlocking
`BypassButton`, `MemoryTuneButton`, and `FullTuneButton` are mutually exclusive — each registers the others so activating one deactivates the rest.

## TunerMonApp (`src/plugins/apps/tunermon/tunermon.py`)

Plots tuning relay data in real-time:
- Subscribes to device events (especially `Z-100Plus`)
- On `tune_start` event, clears plot
- Each `match_tested` event adds a point: x = caps (negated if z=1), y = inds
- Uses `pyqtgraph.GraphicsLayoutWidget`
- Device selection via ComboBox + Connect button

## Other Apps

| App | Description |
|-----|-------------|
| Diagnostics | Device diagnostics |
| Antenna Switches | Multi-antenna switching UI |
| Calibration | Calibration workflows (has subdirectory `calibration/`) |
| Relay Test | Relay testing tools (has subdirectory `relay_test/`) |
| Meter Test | Meter testing tools (has subdirectory `meter_test/`) |

## See Also
- [summary.md](summary.md)
- [devices.md](devices.md)
- [../architecture/plugin-system.md](../architecture/plugin-system.md)