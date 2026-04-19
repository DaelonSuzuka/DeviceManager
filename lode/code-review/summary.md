# Code Review Summary

Comprehensive review conducted April 2026 across all major systems.

## Overall Assessment

The architecture is sound — plugin system, JUDI message routing, device subscription, and network sharing are well-conceived designs. The primary issues are implementation quality: real bugs from typos and copy-paste errors, pervasive lack of type annotations, massive code duplication across apps/workers, and several dangerous patterns (bare `except: pass`, mutable defaults, wildcard imports).

## Area Grades

| Area | Grade | Key Issues |
|------|-------|-----------|
| Core (main, application, main_window, plugin_loader, style) | C | Dead code, bare excepts, wildcards, no types |
| Networking | C+ | Good design; send_later race, client replacement leak, no validation |
| Device plugins | B- | Consistent pattern, mostly clean |
| Widget plugins | B- | subscribe_to pattern good; typo bugs, duplication in tune buttons/C-L widgets |
| App: Servitor | B | Cleanest flat app; missing device-removal cleanup |
| App: Calibration | B- | Best structure (tabs, worker, constants); bugs + 35K-line test data import |
| App: Relay Test | C+ | Reasonable; DataQueue bug, m_freq swap, duplication with meter_test |
| App: Meter Test | D+ | Bad relay_test copy; name collision, wrong type annotations |
| App: Diagnostics | C | Minimal; typo bug, no cleanup |
| App: Manual Tuner | F | Not discoverable, unused imports, no device integration |
| App: Antenna Switches | F | Entire file commented out |

## Recommended Attack Order

1. Fix real bugs → [bugs.md](bugs.md)
2. Replace bare `except: pass` with specific exceptions + logging
3. Extract shared code (DataQueue, Point, PlanSettings, tune buttons, C-L widgets)
4. Fix `Plugins.__getattr__` + add `sys.path` duplicate guards
5. Add type annotations to public interfaces
6. Replace wildcard imports with explicit imports (incrementally)
7. Clean up dead code and test data
8. Address architecture issues → [architecture-issues.md](architecture-issues.md)
9. Address modernization debt → [modernization.md](modernization.md)

## See Also
- [bugs.md](bugs.md) — Confirmed runtime bugs
- [architecture-issues.md](architecture-issues.md) — Design and structural problems
- [modernization.md](modernization.md) — Type annotations, style, Python upgrades