# Device Plugins

## JUDI Protocol

All LDG tuners communicate over serial using JSON messages following the JUDI standard.

### Message Flow

```mermaid
sequenceDiagram
    participant Device as SerialDevice
    participant Parser as MessageTree
    participant Signals as Signals(QObject)
    participant UI as UI Widget

    Device->>Parser: JSON received on serial
    Parser->>Parser: Traverse message_tree keys
    Parser->>Signals: Emit matching Signal
    Signals->>UI: Qt Signal/Slot connection
    UI->>Device: send('{"command":{...}}')
```

### Device Implementation Pattern

```python
from codex import SerialDevice, JudiStandardMixin

class Signals(QObject):
    some_value = Signal(float)

    @property
    def message_tree(self):
        return {
            "update": {
                "some_key": self.some_value.emit,
            }
        }

class MyDevice(JudiStandardMixin, SerialDevice):
    profile_name = "MyDevice"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.signals = Signals()
        self.message_tree.merge(self.signals.message_tree)
        self.message_tree.merge(self.common_message_tree)

    def some_command(self):
        self.send('{"command":{"action":"value"}}')
```

## Registered Device Profiles

| Profile Name | File | Description |
|---|---|---|
| AT-600ProII | `at600proII.py` | 600W auto tuner, relay control, tuning commands |
| AT-1000ProII | *(same as 600)* | 1000W variant (same profile) |
| Z-100Plus | `z100plus.py` | Compact tuner |
| Alpha4510A | `alpha4510A.py` | Power meter / sensor |
| RadioInterface | `radio_interface.py` | PTT/keying interface for radios |
| DTS-4 / DTS-6 | `dts4.py` / `dts6.py` | Antenna switch units |
| RF Sensor | `rf_sensor.py` | RF forward/reverse power sensor |
| SW-100 / SW-4U | `sw100.py` / `sw4u.py` | Antenna switch |
| MC-200 | `mc200.py` | Match controller |
| Calibration Target | `calibration_target.py` | Calibration reference |
| Variable Dummy Load | `variable_dummy_load.py` | Adjustable load |
| Variable Capacitor/Inductor | `variablecapacitor.py` / `variableinductor.py` | Manual C/L controls |
| Phase Tuner | `phase_tuner.py` | Phase-matching tuner |
| Yaesu FT-891 / FT-991 | `yaesuFT891.py` / `yaesuFT991.py` | Radio transceivers |
| Korad KA3005P | `korad_KA3005P.py` | DC power supply |
| JUDI Pedals | `judi_pedals.py` | Foot pedal controls |
| JUDI nRF Bridge | `JUDI_nRF_bridge.py` | BLE-serial bridge |
| Protoboard | `protoboard.py` | Development board |
| Kenwood TS-480 | `kenwood_ts480/` | HF transceiver |

## AT-600ProII Commands (Representative)

| Command | JSON |
|---|---|
| Full tune | `{"command":{"tune":"full"}}` |
| Memory tune | `{"command":{"tune":"memory"}}` |
| Force tune | `{"command":{"tune":"force"}}` |
| Select antenna | `{"command":{"select_antenna":N}}` |
| Set relays | `{"command":{"set_relays":{"caps":N,"inds":N,"z":N}}}` |
| Set threshold | `{"command":{"set_threshold":"value"}}` |
| Set auto mode | `{"command":{"set_auto":"value"}}` |

## See Also
- [../plugins/summary.md](summary.md)
- [../architecture/plugin-system.md](../architecture/plugin-system.md)