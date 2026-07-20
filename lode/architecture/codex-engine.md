# Codex Engine (codex-engine-pyqt)

The reactive device framework that powers DeviceManager. A workspace member at `P:\_qt\codex-engine-pyqt\`.

**Mission statement (operator's words):** codex is a "universal message flow lifecycle
translator." Its job is not to translate between message formats — it translates between
message formats and *application events*. Shared with Stagehand, and its origin point is
ambiguous — but its current role definitely evolved *here*, because DeviceManager is where
the menagerie of serial devices lived that forced it to become a real device framework.

## Core Architecture

```mermaid
graph TD
    DM[DeviceManager] -->|1ms timer| U[update loop]
    DM -->|250ms timer| S[scan loop]
    S -->|new port| UD[UnknownDevice]
    UD -->|autodetect| SD[SerialDevice subclass]
    DM -->|emit| SIGS[device_added / device_removed]
    SIGS -->|subscribe| APPS[App/Widget subscribers]
    SD -->|JSON| MT[MessageTree]
    MT -->|route| DEV[Signals QObject]
    DEV -->|Qt Signal| UI[UI Widget]
    UI -->|send| SD
```

## Device Lifecycle

1. **Port scan** (250ms): `DeviceManager.scan()` compares `comports()` to known ports
2. **New port**: Creates `UnknownDevice(port=port)`, adds to `new_devices` list
3. **Autodetection**: `UnknownDevice.communicate()` iterates baud rates, sends JUDI handshakes, checks responses against registered `checker` functions from all `SerialDevice` subclasses
4. **Match found**: `UnknownDevice` is closed, replaced with the proper `SerialDevice` subclass (preserving port, guid, baud)
5. **Device added signal**: `device_added` emitted → subscribers notified
6. **Port removed**: `device_removed` emitted, device `close()`d, popped from dict

## SerialDeviceBase (transport layer)

`codex.devices.serial_device_base.SerialDeviceBase` — owns the serial port I/O:

- `open()` / `close()`: Opens local serial, `DummyPort`, or `RemoteSerial` (WebSocket)
- `send(string)`: Queue outbound message with rate limiting (`transmit_rate_limit`)
- `communicate()`: Call often from event loop — drains TX queue, reads RX bytes
- `check_incoming_data()`: Read `ser.in_waiting` bytes, feed through filter one char at a time
- Filter system: `JudiFilter` / `NullFilter` / `DelimiterFilter` — chars are accepted or rejected, complete messages trigger `receive()`
- `connect_stream(monitor, type)`: Connect a serial monitor widget
- `connect_socket(socket)`: Connect a WebSocket for network forwarding

## SerialDevice (application layer)

`codex.devices.serial_device.SerialDevice(SerialDeviceBase)` — adds JUDI message routing:

- `profile_name`: unique string identifier (set by each device plugin)
- `autodetect`: dict with `bauds`, `checker`, `handshake` (registered into `UnknownDevice`)
- `message_tree`: nested dict mapping JSON keys → callables (typically `Signal.emit`)
- `route_message(msg)`: override for custom routing
- `send(dict)`: auto-serializes dicts to JSON, adds `message_id` for callbacks
- `receive(string)`: parses JSON, walks `message_tree`, fires callbacks, checks `message_id` callbacks

## Subscription System

`codex.subscriptions.SubscriptionManager` — reactive device-to-UI binding:

### `@DeviceManager.subscribe` — all devices
- Injects: `self.devices = {}`, `self.signals = SigBundle`, `self.slots = SlotBundle`
- `on_device_added`: adds to `self.devices`, calls `self.device_added(device)` if defined
- `on_device_removed`: calls `self.device_removed(guid)` if defined, pops from `self.devices`
- Connected automatically via slots to DeviceManager's `device_added`/`device_removed` signals

### `@DeviceManager.subscribe_to('ProfileName')` — single device type
- Injects: `self.device = None`, disables widget, `self.slots = SlotBundle`
- `on_device_added`: if profile matches, sets `self.device`, enables widget, calls `self.connected(device)`
- `on_device_removed`: if guid matches, clears `self.device`, disables widget, calls `self.disconnected(guid)`
- Guards against duplicate devices (skips if `self.device` already set)

### Late subscriber replay
When a subscriber connects after devices already exist, `connect_subscriber()` replays `device_added` for all existing devices.

## SigBundle / SlotBundle

`codex.bundles` — auto-wiring signal/slot connections by name:

- **SigBundle**: Creates Qt Signals from a dict spec. `link_to(obj)` connects all signals to matching slots on `obj`.
- **SlotBundle**: Creates Qt Slots from a dict spec. Each slot emits an `on_{name}` signal when called. `link_to(obj)` connects to matching methods on `obj`.
- **Name-matching convention**: A slot named `device_added` auto-connects to a signal named `device_added`. Slots also get `on_device_added` signals that fire when called.

## JudiStandardMixin

`codex.judi.judi_mixin.JudiStandardMixin` — standard JUDI device behaviors:

- `common_message_tree`: handles `update.device_info` (handshake response) and `response.ok`/`response.error`
- `handshake()`: sends `{"request": "device_info"}`
- `handshake_received(response)`: extracts `product_name`, `serial_number`, `firmware_version`, `protocol_version`
- `ping()`: sends `{"request": "ping"}`
- `locate()`: sends `{"command": "locate"}`

## Device Controls UI

`codex.device_controls` — debug/admin widgets:

- `DeviceTree`: tree widget showing local/remote devices, right-click context menu (open monitor, locate, remove)
- `NewDeviceWidget`: manually add a device by profile + port + baud
- `DeviceManagerSettings`: configure ignored ports and starting devices
- `DeviceControlsDockWidget`: dockable panel combining the above

## Reliability History

Serial port open/close reliability used to be the biggest recurring pain: on startup,
the port scan would sometimes fail to detect one or more devices, forcing the operator
to cycle the app repeatedly until everything appeared. Much improved over the past year
(2025–2026); a little residual flakiness remains. If devices are missing at startup,
suspect this before suspecting device firmware.

## Known Issues in Codex

- `UnknownDevice` uses `except:` bare catch during port setup (line 113-116 of device_manager.py)
- `DeviceManager.scan()` bare `except:` when creating UnknownDevice
- No JSON schema validation — malformed JUDI messages cause `KeyError` in `process_message`
- Global `fake_guid` counter in serial_device.py — not thread-safe

## See Also
- [../plugins/devices.md](../plugins/devices.md) — Device plugins and JUDI protocol
- [../architecture/plugin-system.md](../architecture/plugin-system.md) — Plugin loading
- [../networking/summary.md](../networking/summary.md) — RemoteSerial/networking