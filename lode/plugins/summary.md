# Plugins Summary

## Plugin Ecosystem

```mermaid
graph LR
    subgraph Device Plugins
        AT600[AT-600ProII]
        Z100[Z-100Plus]
        A45[Alpha4510A]
        RI[RadioInterface]
        DTS4[DTS-4]
        DTS6[DTS-6]
        RF[RF Sensor]
        SW100[SW-100]
        SW4U[SW-4U]
        MC[MC-200]
        PT[Phase Tuner]
        VDL[Variable Dummy Load]
        VC[Variable Capacitor]
        VI[Variable Inductor]
        KP[JUDI Pedals]
        Y891[Yaesu FT-891]
        Y991[Yaesu FT-991]
        KK[Korad KA3005P]
        CT[Calibration Target]
        PB[Protoboard]
        nRF[JUDI nRF Bridge]
        KT480[Kenwood TS-480]
    end

    subgraph App Plugins
        SERV[Servitor]
        TMON[TunerMon]
        DIAG[Diagnostics]
        MT[Manual Tuner]
        AS[Antenna Switches]
        CAL[Calibration]
        REL[Relay Test]
        MET[Meter Test]
    end

    subgraph Widget Plugins
        RPB[Radio Power Buttons]
        RBB[Radio Band Buttons]
        RMC[Radio Mode Combo]
        RKB[Radio Key Button]
        RIL[Radio Interface Link]
        RTB[Timeout Bar]
        DL[Dummy Load Controls]
        SC[Variable Cap/Ind Controls]
    end
```

## Key Relationships
- **ServitorApp** is the primary UI, combining radio controls, tuning buttons, and DTS-6 controls
- **TunerMonApp** subscribes to tuning events and plots caps-vs-inds with pyqtgraph
- Device plugins define `profile_name` and `Signals` + `message_tree` for JUDI protocol
- Widget plugins provide reusable control components consumed by app plugins

## See Also
- [devices.md](devices.md) — Device protocol details
- [apps.md](apps.md) — App tab details
- [../architecture/plugin-system.md](../architecture/plugin-system.md)