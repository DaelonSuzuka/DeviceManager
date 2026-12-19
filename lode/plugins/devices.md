# Device Plugins

## KC901C+ Ethernet VNA

`src/plugins/devices/kc901c.py` is a Qt TCP instrument, not a serial profile. The VNA tab (`src/plugins/apps/vna.py`) and `bench_daemon.py` both use it directly. The daemon registers it with `EngineServer.add`, not the serial scan. See [daemon setup](../plans/serial-gateway-daemon.md). The tab remembers the last acquired endpoint locally; use only one controller at a time.

`acquire()` takes remote control. Wait for `acquired(serial)` before `sweep(start_hz, stop_hz, points=101)`. Wait for `sweep_received(dict)` before the next sweep. The payload contains `serial`, `calibration='caloff'` and `s11` rows `[Hz, real, imaginary]`. This is raw reflection data, **not** calibrated impedance. The bench C+ counts intervals (11 readings require 10 on the wire), unlike newer manuals. The plugin requests 3–501 points, rejects wrong grids and partial packets, and never requests continuous output. `test_kc901c.py` exercises desktop and protocol against loopback TCP.

Subscribe to `failed(str)` and `released()` too. Call `release()` in a finally block after taking control. There is one session per instrument, not per daemon client. Release also runs after 60 s idle or a sweep timeout. STOP and LOCAL have no acknowledgement; `released` means the connection closed, not proof the physical keypad responded. Check the panel after a link failure.

## JUDI Protocol

All LDG tuners communicate over serial using JSON messages following the JUDI standard
(JSON Universal Device Interface — spec: https://github.com/Codex-Engine/JUDI).

The Codex-Engine GitHub org also hosts **ArduinoJUDI** (https://github.com/Codex-Engine/ArduinoJUDI),
a single-header C++ firmware-side implementation (`judi.hpp`, built on ArduinoJson) for
Arduino-class devices — possibly used by the operator's homemade JUDI hardware (unconfirmed).

**LDG production firmware does NOT use ArduinoJUDI.** All LDG products run on PIC18
microcontrollers, programmed in C (C++ won't compile there) — a whole ecosystem of shared
firmware libraries; see [../architecture/pic18-ecosystem.md](../architecture/pic18-ecosystem.md).
Their C JUDI implementation lives in the K42-System-Libraries submodule.

**JUDI is currently dev tooling only** — retail products have no USB/serial port for
customers, so it doesn't ship today (it could, if that ever became useful). Every device
these profiles talk to is running a development/instrumented firmware build.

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

## JUDI vs. Third-Party Protocol Adapters

Codex is not JUDI-only — the filter system lets profiles speak any serial protocol.
Non-JUDI adapters in the fleet (everything else is `JudiStandardMixin`):

| Profile | Protocol |
|---|---|
| Alpha4510A | Native `$APW...*FF` CSV stream @38400, read-only (`DelimiterFilter`) |
| TS-480 | Kenwood CAT (`;`-delimited 2-letter commands) |
| Yaesu FT-891 / FT-991 | Yaesu CAT (written but never used) |
| Korad KA3005P | Korad PSU protocol (`NullFilter`) |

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
| SW-4U | `sw4u.py` | Antenna switch |
| MC-200 | `mc200.py` | Match controller |
| Calibration Target | `calibration_target.py` | The DUT during calibration. Autodetects at **1 Mbaud** by product name — accepts AT-200ProII / AT-600ProII / AT-1000ProII handshakes |
| Variable Dummy Load | `variable_dummy_load.py` | Adjustable load |
| Variable Capacitor/Inductor | `variablecapacitor.py` / `variableinductor.py` | Manual C/L controls |
| Phase Tuner | `phase_tuner.py` | Phase-matching tuner |
| Yaesu FT-891 / FT-991 | `yaesuFT891.py` / `yaesuFT991.py` | Radio transceivers |
| Korad KA3005P | `korad_KA3005P.py` | DC power supply |
| JUDI Pedals | `judi_pedals.py` | Foot pedal controls |
| JUDI nRF Bridge | `JUDI_nRF_bridge.py` | **Dead experiment** — attempted wireless (nRF) serial bridge; never worked. Kept per junk-drawer policy. (Class is named `DTS6` — copy-paste fossil) |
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