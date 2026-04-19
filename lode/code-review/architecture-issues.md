# Architecture Issues

Design and structural problems discovered during code review.

## Wildcard Imports (Pervasive)

`from qtstrap import *` appears in 77+ files. `from plugins.apps import *` and `from plugins.widgets import *` appear in most app/widget files.

**Problems:**
- Impossible to know where any symbol originates without reading qtstrap source
- Makes IDE static analysis and type checking impossible
- Risk of name collisions as qtstrap evolves
- `plugins.apps import *` imports an unknown set of dynamically-hoisted symbols

**Recommendation:** Replace incrementally with explicit named imports. Start with core files, then propagate.

## Dynamic Import / Plugin Discovery Fragility

The `__init__.py` files in `devices/`, `apps/`, and `widgets/` walk their directory, import every `.py` file, and rely on `__subclasses__()` for discovery.

**Problems:**
- `QWidget.__subclasses__()` only returns *direct* subclasses — intermediate base classes are silently dropped
- Any class ending in `App` from any imported module gets swept up (not just plugin classes)
- The calibration `test_data.py` (9.6K lines) and `test_data2.py` (25.7K lines) are imported at module load time, adding startup latency
- No `__all__` defined anywhere — wildcard imports pull in everything
- The "gross blob of shit" comment in widgets/`__init__.py` acknowledges this

**Recommendation:** Replace with explicit `__all__` lists. Move test data files out of the import path.

## Code Duplication (~40-50% of app/widget code)

| Duplication | Copies | Lines Each |
|-------------|--------|-----------|
| `DataQueue` class | 3 (relay, meter, calibration workers) | ~60 |
| `Point` dataclass | 3 | 4 |
| `PlanSettings` | 2 (relay + meter) | 10 |
| `AutomationControls` | 2 (relay + meter) | ~80 |
| App shell (RelayTestApp/MeterTestApp) | 2 | ~50 |
| FullTune/MemoryTune/Bypass buttons | 3 | ~30 |
| VariableCapacitor/VariableInductor widgets | 2 | ~70 |
| Device info pattern (label-per-field) | 5+ widgets | ~40 |

### Meter Test — Sensor Validation Tool (Not Calibration)

Meter_test is a **validation tool** distinct from calibration: its purpose is confirming sensor accuracy on a particular meter project (connect a meter, collect readings, analyze accuracy). It does NOT generate calibration data or correction polynomials — it just collects and analyzes. The copy from relay_test was to reuse the data collection scaffolding (DataQueue, device subscription, timer loop, stabilization logic) while stripping out the plan/automation system (hence the commented-out `product()` and orphaned PlanSettings fields). Some improved data collection patterns from meter_test were backported into calibration's worker, which explains why calibration has a grafted-together feel. Meter_test itself is now abandoned — the project it validated is done — leaving it in a halfway state with relay_test leftovers (RelayWorker name collision, bogus type annotations, commented-out plan generation).

**Recommendation:** Extract DataQueue/Point/subscription scaffolding into a shared module that both meter_test and calibration can use. Decide whether meter_test should be maintained for future meter validation projects or archived.

## Bare `except: pass` (3 locations)

| File | Line | What it swallows |
|------|------|-----------------|
| `plugin_loader.py` | ~57 | All plugin load errors — silently fails, zero feedback |
| `device_server.py` | ~63 | JSON parse errors — catches `SystemExit`, `KeyboardInterrupt` |
| `device_client.py` | ~83 | JSON parse errors — same |

**Recommendation:** Use specific exceptions (`except ImportError`, `except json.JSONDecodeError`) and log the error.

## Networking Design Issues

### Single-client server
`DeviceServer` holds one `self.client`. If a second client connects, the first is orphaned (never closed, signals still connected). No warning logged.

### No JSON schema validation
Neither client nor server validates message structure. Malformed JSON crashes handlers with `KeyError` or `JSONDecodeError`. Beacon parsing has same issue.

### No protocol versioning
No version field in messages. Client and server can evolve independently and silently miscommunicate.

### No reconnection logic
If the WebSocket connection drops, the user must manually reconnect. No auto-retry.

### No `errorOccurred` signal handler
WebSocket errors are invisible to the user. No way to report connection failures.

### Hardcoded port 43000
Appears in both `device_server.py` and `device_client.py` with no shared constant.

## Loose Coupling Concerns

### `@DeviceManager.subscribe` magic
The decorator injects `self.devices`, `self.signals`, `device_added`, `device_removed` at runtime. These attributes are invisible in the class definition. Code is impossible to understand in isolation.

### `QApplication.instance().client` direct access
`NetworkStatusWidget` reaches through `QApplication.instance()` to grab `.client`, `.server`, `.discovery` by attribute name. Tight coupling to Application internals.

### `device.signals.adapter()` one-off
Only used in `alpha4510a_info.py` / `servitor.py` ResultsInfo. An indirection layer not documented elsewhere.

## Style Module: Module-Level Side Effects

`style.py` creates and mutates a `QPalette` at module level. Importing this module before `QApplication` is constructed would crash. This implicit ordering constraint is not documented.

`colors` and `qcolors` classes violate PEP 8 (should be `Colors`/`QColors`) and duplicate 18 entries — a DRY violation.

## `Plugins` Singleton Issues

- `__getattr__` raises `KeyError` (see BUG-13) — still unfixed
- `_plugins = {}` is class-level mutable — works due to `@singleton`, not testable
- `sys.path.append` without duplicate guards — non-issue since process restarts clear it
- Dead imports (`json`, `codex`, `zipimport`) — removed in recent cleanup
- `except: pass` — replaced with `except Exception as e:` + logging
- String manipulation for module names is fragile (doesn't use `Path.stem` or `removesuffix`)

**Roadmap:** Extract plugin loader into standalone package. Develop in Stagehand (which has real requirements for user plugins, zips, metadata), then port back here.