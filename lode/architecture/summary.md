# Architecture Summary

## Application Entry & Lifecycle

```mermaid
graph TD
    A[src/main.py] -->|creates| B[Application]
    A -->|creates| C[MainWindow]
    B -->|QtAsyncio.run| D[Event Loop]
    B --> E[DeviceManager<br/>codex singleton]
    B --> F[DiscoveryService<br/>UDP port 7755]
    B --> G[DeviceServer<br/>WS port 43000]
    B --> H[DeviceClient<br/>WS client]
    C --> I[PersistentTabWidget]
    I --> J[ServitorApp]
    I --> K[TunerMonApp]
    I --> L[...other App tabs]
    C --> M[LogMonitorDockWidget]
    C --> N[DeviceControlsDockWidget]
    C --> O[NetworkStatusWidget]
```

## Key Classes

| Class | Source | Role |
|-------|--------|------|
| `Application` | `src/application.py` | PySide6 app, Fusion dark theme, instantiates all core systems |
| `MainWindow` | `src/main_window.py` | Main window with tabbed apps, status bar, command palette |
| `Plugins` | `src/plugin_loader.py` | Singleton that discovers/loads plugin directories and zip files |

## Core Flow
1. `main.py` enables beartype on `src`, creates Application and MainWindow
2. `Application.__init__` sets up logging, style, loads plugins, then creates DeviceManager, DiscoveryService, DeviceServer, DeviceClient
3. `Plugins.__init__` walks `src/plugins/` for directories with `plugin.json` and loads them via `importlib`
4. `MainWindow.__init__` builds UI: collects all `*App` QWidget subclasses into tabs, adds dock widgets, status bar, command palette

## Style
- Dark Fusion palette (custom `darkPalette` in `src/style.py`)
- Named color constants in `colors` and `qcolors` classes
- Icons via qtawesome (mdi/fa prefixes)
- Fonts set to size 10 globally

## See Also
- [plugin-system.md](plugin-system.md) for plugin loading details
- [../plugins/summary.md](../plugins/summary.md) for plugin ecosystem
- [../networking/summary.md](../networking/summary.md) for networking