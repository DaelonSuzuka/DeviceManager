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
- `pkgutil.walk_packages` imports modules for registration in `SerialDevice.__subclasses__()`. Import a profile from its own module, not the package.

### App Plugins (`src/plugins/apps/`)
- Define a `QWidget` subclass with a name ending in `App` and a `tab_name` label.
- `pkgutil.walk_packages` finds modules and nested packages. Only classes defined in the visited module qualify, not imported widgets or unrelated classes in the process.
- `MainWindow` imports the `apps` list. `ServitorApp` comes first, then standalone tabs before nested ones.

For either kind, add one file to the existing package. No registry edit or per-file marker. New subpackages need `__init__.py`. Check discovery offscreen with `uv run python test_discovery.py`.

### Widget Plugins (`src/plugins/widgets/`)
- Shared UI control widgets used across apps
- Unlike devices and apps, `widgets/__init__.py` still re-exports classes for consumers of `from plugins.widgets import *`.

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