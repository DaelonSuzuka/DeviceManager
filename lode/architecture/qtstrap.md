# qtstrap (Workspace Member)

Qt utility framework at `P:\_qt\qtstrap`. Provides the foundational Qt abstractions used throughout DeviceManager.

## Architecture

```mermaid
graph TD
    APP[BaseApplication] --> WIN[BaseMainWindow]
    APP --> OPT[OPTIONS]
    APP --> THEME[Theme System]
    WIN --> DOCK[BaseDockWidget]
    WIN --> BAR[BaseToolbar]
    
    SUBG[DeviceManager subscribe decorators] --> BUNDLES[SigBundle / SlotBundle]
    BUNDLES --> SIGNALS[Qt Signals/Slots]
    
    ADAPTER[Adapter] --> SIGNALS
    
    LAYOUTS[ContextLayouts] --> WIDGETS[Persistent Widgets]
    LAYOUTS --> SETTINGS[QSettings]
    WIDGETS --> SETTINGS
    SMODEL[SettingsModel] --> SETTINGS
```

## Core Components

### `qt.py` — Qt Binding Shim
Imports from `qtpy` (supports PySide6/PyQt6). Adds a signal connection shorthand: `object.signal(handler)` works as `object.signal.connect(handler)`. This avoids verbose `.connect()` chains.

### `OPTIONS` — Global Config Singleton
Central `OPTIONS` object holds runtime state: application paths, theme, portable mode flag, app info. Set by `BaseApplication.__init__` before anything else runs. `OPTIONS.APPLICATION_PATH` and `OPTIONS.BASE_PATH` are used by the plugin loader.

### `BaseApplication` — App Bootstrap
Sets up QApplication with org name, app name, version, icon. Handles theme selection (light/dark), portable mode (checks for `.portable` flag file), and config directory. Emits `theme_changed` signal on theme switch.

### `BaseMainWindow` — Persistent Window
Auto-saves/restores window geometry and state via QSettings. Provides `create_sidebar()` and `create_statusbar()` helpers.

## Layout System — ContextLayouts

The `CHBoxLayout`, `CVBoxLayout`, `CGridLayout`, `CFormLayout` classes are the backbone of DeviceManager's UI. They extend Qt layouts with:

- **Context manager syntax**: `with CHBoxLayout(self) as layout:` creates nested layouts without manual parent tracking
- **`.vbox()`, `.hbox()`, `.grid()`, `.form()`**: push/pop sub-layouts via a stack (`_stack`), so `with layout.vbox():` creates a child layout and auto-nests
- **`.add(widget, stretch)`**: universal add that works with widgets, layouts, or sequences
- **Margins shorthand**: `margins=(10, 5, 10, 5)` or `margins=0`
- **Alignment shorthand**: `align='center'` or `align='c'`
- **`+=` and `+=` operators**: `layout += widget` adds and returns widget

### Persistent Variants
`PersistentCSplitter` and `PersistentCScrollArea` auto-save their state to QSettings.

## Persistent Widgets

All widgets in `persistent_widgets.py` auto-save their state to QSettings and restore on creation:

| Widget | Persists |
|--------|----------|
| `PersistentCheckBox` | check state |
| `PersistentLineEdit` | text |
| `PersistentTextEdit` | text |
| `PersistentPlainTextEdit` | text |
| `PersistentListWidget` | selected items |
| `PersistentTreeWidget` | selected items |
| `PersistentComboBox` | current index |
| `PersistentCheckableAction` | checked state |

All take a `name` parameter as QSettings key and a `changed` callback.

## SettingsModel

`qtstrap.extras.settings_model.SettingsModel` — Pydantic `BaseModel` subclass that auto-persists to QSettings. Fields are validated and saved on assignment. Uses `model_config = ConfigDict(validate_assignment=True)` and a `prefix` Config attribute for QSettings keys.

```python
class PlanSettings(SettingsModel):
    model_config = ConfigDict(prefix='relay_test')
    cap_min: int = 0
    cap_max: int = 255
```

Used by relay_test and meter_test for plan configuration.

## Adapter — Disposable Signal Connections

`qtstrap.utils.adapter.Adapter` solves the Qt `disconnect()` unreliability problem. Define a `Signals(QObject)` subclass with `Signal` attributes, then create adapters from it:

```python
class MeterSignals(Adapter):
    forward = Signal(float)
    swr = Signal(float)

meter = device.signals.adapter()  # creates a linked copy
meter.swr.connect(lambda x: ...)  # UI connects to adapter
meter.kill()  # nuclear disconnect: kills all connections at once
```

Calling `device.signals.adapter()` creates a new Adapter that auto-links all same-named signals from the original. When you `kill()` the adapter, all connections are severed. This is what `alpha451A.signals.adapter()` does in the servitor.

## Utility Modules

| Module | Purpose |
|--------|---------|
| `singleton` | `@singleton` decorator — ensures only one instance of a class |
| `timestamp` | `TimeStamp` class and `time_since()` — elapsed time tracking |
| `signals` | `SignalBlocker` — context manager that blocks/unblocks widget signals |
| `defer` | `Defer(thing, *args)` — context manager that calls `thing()` on `__exit__` |
| `call_later` | Schedule a callable on the Qt event loop |
| `classprop` | `@classproperty` — class-level property descriptor |
| `get_ip` | Get local IP address |

## Known Issues

- `qt.py` monkey-patches `pyqtBoundSignal.__call__` / `SignalInstance.__call__` — fragile, depends on binding internals
- `utils.py` `set_font_options` has mutable default `options={}` (same bug pattern as DataQueue)
- `persistent_widgets.py` uses `items=[]` as default parameter (mutable default, though rarely modified)
- `Adapter.kill()` uses `self.disconnect(self._other, SIGNAL(name), ...)` — the `SIGNAL()` macro is Qt5 API, may break on Qt6

## See Also
- [../architecture/codex-engine.md](codex-engine.md) — Codex uses `Adapter`, `TimeStamp`, `singleton`
- [../code-review/architecture-issues.md](../code-review/architecture-issues.md) — Wildcard imports come from here