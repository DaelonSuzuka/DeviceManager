# Modernization Debt

Type annotation, style, and Python upgrade opportunities.

## Type Annotations

### Current State
- `beartype` runtime checking is enabled on the `src` package
- **Virtually no methods have type annotations** — beartype has almost nothing to check
- The few annotations that exist are either bogus (bare class references in `__init__`) or inconsistent (some `-> None` on `__init__`, most methods untyped)
- No `py.typed` marker file for PEP 561

### What Needs Annotation
1. **All `__init__` methods** — `parent: QWidget | None = None`
2. **All public methods** — return types, parameter types
3. **Device subscription callbacks** — `device_added(self, device: SerialDevice)`, `device_removed(self, guid: str)`
4. **Worker data pipelines** — `DataQueue.get_data()` return type, `Point` fields
5. **Networking protocol messages** — TypedDict for JSON message schemas
6. **Signal payload types** — `Signal(float)`, `Signal(str, dict)`

### Priority Order
1. Worker classes (they process data — most value from type checking)
2. Networking (protocol messages — most value from TypedDict)
3. Device plugins (consistent pattern — easy bulk update)
4. Core classes (application, main_window)
5. Widget/App UI classes (lowest value from typing)

## Import Modernization

### Wildcard → Explicit
`from qtstrap import *` in 77+ files needs to become:
```python
from qtstrap import BaseApplication, BaseMainWindow, OPTIONS
from qtstrap.layout import CHBoxLayout, CVBoxLayout
# etc.
```

This requires auditing `qtstrap.__init__.py` exports first.

### Missing Relative Imports
`src/main.py` uses bare imports (`from application import Application`) instead of relative (`from .application import Application`).

### Dead Imports to Remove
| File | Unused Import |
|------|--------------|
| `plugin_loader.py` | `json`, `zipimport`, `codex` |
| `application.py` | `logging` (only used in commented-out code) |
| `manual_tuner.py` | `from ctypes import alignment` |

## Python 3.12+ Features to Adopt

### `removesuffix` / `removeprefix`
```python
# Current:
plugin_name = plugin_name[:-len('.zip')]
# Modern:
plugin_name = plugin_name.removesuffix('.zip')
```

### Type alias syntax
```python
# Current:
ProfileMap = dict[str, type[SerialDevice]]
# Can use (3.12+):
type ProfileMap = dict[str, type[SerialDevice]]
```

### Exception groups / `except*` (if needed for networking)

## Style Cleanups

### Dead / Commented-Out Code
| File | Lines | Content |
|------|-------|---------|
| `application.py` | 24 | `AA_EnableHighDpiScaling` (deprecated in Qt6) |
| `application.py` | 49-57 | `notify` performance timer (6 lines) |
| `main_window.py` | 47 | `# self.init_toolbar()` |
| `main_window.py` | 52-61 | `init_toolbar` method (10 lines) |
| `antenna_switches.py` | 7-65 | Entire file commented out |
| `tunermon/tunermon.py` | 50-58 | SQL database code |
| `meter_test/meter_test.py` | 73-80 | `product()` plan generation |

**Recommendation:** Delete all. `git blame` preserves history.

### PEP 8 Violations
- `colors` / `qcolors` class names should be `Colors` / `QColors` (CapWords)
- `class Plugins():` — remove empty parentheses
- `accent= QColor(...)` — missing space around `=`
- `IP` as local variable name (should be `ip`)
- Debug `print()` statements in production code

### String Formatting
Mixed use of `%` formatting and f-strings. Standardize on f-strings.
Manual JSON string construction (`'{"hostname":"%s",...}' % (...)`) should use `json.dumps()`.

### Deprecated Qt API
- `menu.exec_()` → `menu.exec()`
- `event.globalPos()` → `event.globalPosition().toPoint()`

## Code Organization

### Test Data in Source Tree
`calibration/test_data.py` (9,662 lines) and `test_data2.py` (25,762 lines) are hardcoded calibration datasets imported at module load time. They should be:
- Moved to `data/` or `tests/data/`
- Stored as `.json` or `.jsonl`, not `.py`
- Loaded lazily on demand, not at import time

### Test Infrastructure
`pytest` is a dev dependency but **zero test files exist**. Priority areas for tests:
1. Worker data pipelines (m_freq/m_temp bug would have been caught)
2. JSON message parsing in networking
3. Plugin discovery
4. DataQueue stabilization logic

### Shared Constants
Port `43000` is hardcoded in server and client. Should be a shared constant in `networking/utils.py` or a config module.

### QSettings Usage
`QSettings()` is called as a function (creating a new instance each time) rather than storing a reference. Should create one instance and reuse it.