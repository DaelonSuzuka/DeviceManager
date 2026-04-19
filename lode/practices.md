# Practices

## Plugin Architecture
- Device plugins live in `src/plugins/devices/`. Each is a Python file defining a class inheriting `SerialDevice` (+ optional `JudiStandardMixin`)
- App plugins live in `src/plugins/apps/`. Each is a Python file or subdirectory with a QWidget subclass ending in `App`
- Widget plugins live in `src/plugins/widgets/`. Shared UI controls used across apps
- All plugins require an empty `plugin.json` in their root directory for discovery
- Device and app `__init__.py` files use dynamic import glob to auto-discover all `.py` files in their directory

## Device Protocol
- Devices communicate via JSON-over-serial using the JUDI standard
- Each device defines a `Signals` QObject with Qt Signals and a `message_tree` dict
- The `message_tree` maps JSON keys to signal emitters, enabling reactive UI updates
- Device classes set `profile_name` as a unique string identifier
- Commands are sent as JSON strings via `self.send()`

## Device Subscription Pattern
- Classes decorated with `@DeviceManager.subscribe` receive `device_added`/`device_removed` callbacks
- Subscribed classes gain `self.devices` dict and `self.signals` for emit access
- Pattern: device factory detects serial port → creates profile instance → DeviceManager tracks it → subscribed UIs update

## UI Patterns
- Apps are QWidget subclasses with `tab_name` attribute, displayed in `PersistentTabWidget`
- Layout helpers from qtstrap: `CHBoxLayout`, `CVBoxLayout`, `.vbox()`, `.hbox()`
- Dark Fusion palette with custom colors defined in `src/style.py`
- Icons via `qtawesome` (mdi/fa prefixes)
- Settings persisted via `QSettings`

## Network Device Sharing
- WebSocket server (`DeviceServer`) on port 43000 with `/control` and `/link` paths
- `/control`: client connection for device inventory; `/link`: device data proxy
- UDP discovery on port 7755 broadcasts hostname + judi_remote_port
- Remote devices appear as `RemoteSerial:<address>:43000/link?<port>` proxy devices

## Known Issues (from code review)
- See [code-review/bugs.md](code-review/bugs.md) for confirmed bugs
- See [code-review/architecture-issues.md](code-review/architecture-issues.md) for design problems
- See [code-review/modernization.md](code-review/modernization.md) for modernization opportunities
- Bare `except: pass` in plugin_loader.py, device_server.py, device_client.py — must use specific exceptions
- Mutable default args (`stabilize={}`) in all three DataQueue copies
- m_freq/m_temp data swap bug in all three worker.py files (calibration, relay_test, meter_test)
- `from qtstrap import *` wildcard imports in 77+ files — no static analysis possible

## Build & Run
- Run: `make run` or `uv run src/main.py`
- Uses `uv` workspace with `qtstrap` and `codex-engine-pyqt` as local members
- PyInstaller bundling via `bundle.spec` + InnoSetup installer via `installer.iss`
- Python >=3.12, beartype runtime type checking on `src` package

## Measurement System
- `plan_generator.py` creates plan JSON files from freq/power/antenna combinations
- Results stored as `<timestamp>_<device>_<plan_type>.json` in `results/`
- Plans cover: forward, forward_attenuated, reverse, check, test sweeps