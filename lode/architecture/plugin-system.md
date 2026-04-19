# Plugin System

## Discovery & Loading

The `Plugins` singleton (`src/plugin_loader.py`) discovers plugins at startup:

1. Walk `src/plugins/` for directories containing `plugin.json`
2. For each directory, compute module name from relative path (e.g., `plugins.devices.at600proII`)
3. Add any `packages/` subdirectory to `sys.path` (for bundled deps)
4. Import the module via `importlib.import_module()`
5. Also scan for `.zip` files and load as zip imports

## Plugin Types

### Device Plugins (`src/plugins/devices/`)
- Each file defines one `SerialDevice` subclass with `JudiStandardMixin`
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