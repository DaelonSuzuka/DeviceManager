# Plugin System

## Current State

The `Plugins` singleton (`src/plugin_loader.py`) was borrowed from Stagehand and simplified. It currently walks `src/plugins/` for directories containing `plugin.json`, imports them, and also scans for `.zip` files. Some Stagehand cargo remains (zip support, `plugin.json` markers, `packages/` sys.path).

The `plugin.json` files in this repo are mostly empty (presence markers only). The stomp4/stomp5 `plugin.json` files have metadata but it's never read.

## Known Issues

- `__getattr__` raises `KeyError` instead of `AttributeError` (breaks `hasattr()`)
- Dead imports removed in recent cleanup; `except: pass` replaced with logging
- `_plugins = {}` is class-level mutable (works due to `@singleton`, not testable)

## Roadmap

The plugin loader should be extracted into a standalone package. The proper place to develop it is **Stagehand**, which has the real requirements (user-provided plugins, zipped packages, metadata). Once tested and packaged there, port the clean version back here.

## Discovery & Loading

1. Walk `src/plugins/` for directories containing `plugin.json`
2. Add any `packages/` subdirectory to `sys.path` (for bundled deps)
3. Import the module via `importlib.import_module()`
4. Also scan for `.zip` files and load as zip imports

## Plugin Types

### Device Plugins (`src/plugins/devices/`)
- Serial profiles subclass `SerialDevice`; only JUDI profiles also use `JudiStandardMixin`. The [KC901C+](../plugins/devices.md) uses a `QTcpSocket` instead and is instantiated explicitly by the VNA tab and configured daemon.
- Must set `profile_name` class attribute (unique string)
- `__init__.py` auto-imports all `.py` files so `SerialDevice.__subclasses__()` works

### App Plugins (`src/plugins/apps/`)
- QWidget subclasses with names ending in `App`
- Must set `tab_name` attribute for tab label
- `__init__.py` collects `QWidget.__subclasses__()` where name ends with `App`
- `ServitorApp` is forced to first tab position

### Widget Plugins (`src/plugins/widgets/`)
- Shared UI control widgets used across apps
- Auto-imported by devices `__init__.py` pattern

### External Plugin Directories
- `src/plugins/kenwood_ts480/` — Kenwood TS-480 radio device
- `src/plugins/stomp4/` — Stomp 4 pedal profile
- `src/plugins/stomp5/` — Stomp 5 pedal profile + status widget

## Plugin Contract

```
Required:
  plugin.json          # Empty JSON file; presence triggers loading
  __init__.py          # Module init

Device plugins also need:
  class MyDevice(SerialDevice, JudiStandardMixin):
      profile_name = "MyDevice"  # unique identifier

App plugins also need:
  class MyAppApp(QWidget):
      tab_name = 'My Tab'        # tab label
```

## See Also
- [../architecture/summary.md](../architecture/summary.md)
- [../plugins/devices.md](../plugins/devices.md)
- [../plugins/apps.md](../plugins/apps.md)