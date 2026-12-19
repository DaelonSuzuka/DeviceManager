# Practices

## Design Philosophy — read this first

This codebase is built in a **terse, highly compressed style that is just for the
operator**. The concepts are compressed to give one person the minimum distance between
changes with the maximum expressivity. It is deliberately NOT designed as a robust
multi-contributor software engineering project — it is designed for rapid solo
iteration on new features.

Consequences for any collaborator (human or AI):
- Things that look like style violations are often deliberate compression. Do not
  "professionalize" them unprompted.
- Canonical example: codex's class decorator for subscribing to device events
  (`@DeviceManager.subscribe`) — the operator's own words: "you're gonna think it's
  disgusting." It is load-bearing and intentional.
- Judge changes by iteration speed for the operator, not by conventional engineering
  aesthetics. (This is the project-level expression of the global "minimize total
  cost" rule.)

## Plugin Architecture
- Device plugins live in `src/plugins/devices/`. Each is a Python file defining a class inheriting `SerialDevice` (+ optional `JudiStandardMixin`)
- App plugins live in `src/plugins/apps/`. Each is a Python file or subdirectory with a QWidget subclass ending in `App`
- Widget plugins live in `src/plugins/widgets/`. Shared UI controls used across apps
- `plugin.json` marks the outer plugin package. Adding a device or app to the existing package takes one Python file; `pkgutil.walk_packages` discovers it. See [plugin discovery](architecture/plugin-system.md).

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

## Result Files
- Result JSONs in `results/` can be very large (many data points × 10 raw samples each)
- **Never read result files directly** — always use `jq` to extract specific fields
- Example: `jq '.data[0] | del(.raw)' file.json` for a quick peek without the raw arrays
- Example: `jq '[.data[] | {t_fwd_volts, m_fwd, freq}]' file.json` for just the fit fields

## Build & Run
- Run: `make run` or `uv run src/main.py`
- Uses `uv` workspace with `qtstrap` and `codex-engine-pyqt` as local members
- PyInstaller bundling via `bundle.spec` + InnoSetup installer via `installer.iss`
- Python >=3.12, beartype runtime type checking on `src` package

## Measurement System
- `plan_generator.py` creates plan JSON files from freq/power/antenna combinations
- Results stored as `<timestamp>_<device>_<plan_type>.json` in `results/`
- Plans cover: forward, forward_attenuated, reverse, check, test sweeps