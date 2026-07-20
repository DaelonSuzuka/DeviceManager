# Confirmed Bugs

Runtime bugs discovered during code review. Ordered by impact.

## Critical (Crashes / Data Corruption)

### BUG-1: m_freq/m_temp data field swap (3 locations) — COSMETIC — ✅ FIXED
**Files:** `src/plugins/apps/relay_test/worker.py`, `meter_test/worker.py`, `calibration/worker.py`

Frequency data was written to the temperature field and vice versa:
```python
# Before:
self.data['m_freq'].append(float(rf_data.get('temperature', 0.0)))  # m_freq got temp
self.data['m_temp'].append(int(rf_data.get('frequency', 0)))       # m_temp got freq
# After:
self.data['m_freq'].append(int(rf_data.get('frequency', 0)))
self.data['m_temp'].append(float(rf_data.get('temperature', 0.0)))
```
**Impact was low** — these fields were recorded in result JSONs but never consumed downstream. Calibration results use the radio VFO setting for frequency, not the meter reading.

### BUG-2: `cloae_tab` typo in diagnostics — ✅ FIXED
**File:** `src/plugins/apps/diagnostics.py`
```python
self.tabWidget.tabCloseRequested.connect(self.cloae_tab)  # typo
```
**Fix:** Rename to `close_tab`.

### BUG-3: `disconected` typo in radio_mode_combobox — ✅ FIXED
**File:** `src/plugins/widgets/radio_mode_combobox.py`
```python
def disconected(self):  # missing 'n'
```
The `@DeviceManager.subscribe_to` decorator looks for `disconnected` by name — this callback never fires.
**Fix:** Rename to `disconnected`.

### BUG-4: `device_removed` references undefined `device` variable — FALSE ALARM
**File:** `src/plugins/apps/calibration/run_tab.py`
```python
def device_removed(self, guid):
    self.target.clear()
    self.target.addItems(device.title for _, device in self.devices.items())
```
The `device` in `device.title` is the comprehension loop variable from `for _, device in self.devices.items()`, not an undefined reference. Confusing naming (shadows the unused `device` parameter in `device_added`) but works correctly.

### BUG-5: `disconnected` iterates dict keys instead of values — ✅ FIXED
**File:** `src/plugins/widgets/phase_tuner_info.py`
```python
def disconnected(self, guid):
    for field in self.fields:       # iterates keys (strings)
        field.setText('?')          # AttributeError: 'str' has no 'setText'
```
**Fix:** `for field in self.fields.values()`

### BUG-6: SW100 rx/tx antenna swap — ✅ FIXED (removed)
**File:** `src/plugins/widgets/sw100_controls.py` (deleted)
The SW100 is a dead project. Removed device profile (`sw100.py`), widget (`sw100_controls.py`), and the dead `manual_tuner.py` that referenced it.

### BUG-7: Bogus type annotations — attributes never initialized — ✅ FIXED
**Files:** `meter_test/worker.py`, `calibration/worker.py`
```python
self.switch: DTS6     # This is an EXPRESSION, not an assignment
self.meter: Alpha4510A  # self.switch is never set to any value
```
Before `device_added` fires, accessing `self.switch` raises `AttributeError`.
**Fix:** `self.switch: DTS6 | None = None` (and same for all others).

### BUG-8: `RelayWorker` name collision between meter_test and relay_test — ✅ FIXED
**Files:** `src/plugins/apps/meter_test/worker.py`, `relay_test/worker.py`

Both define `class RelayWorker`. Dynamic import in `apps/__init__.py` hoists both into the `plugins.apps` namespace — the second silently overwrites the first. However, both apps use relative imports (`from .worker import RelayWorker`) to get their own version, so there's no runtime failure. Just a confusing name — meter_test's worker should be `MeterWorker`.
**Fix:** Rename meter_test's worker to `MeterWorker`.

### BUG-9: Mutable default argument in DataQueue (3 copies) — ✅ FIXED
**Files:** All three `worker.py` files
```python
def get_data(self, stabilize={}):  # shared across ALL calls using default
```
**Fix:** `def get_data(self, stabilize: dict | None = None):` then `if stabilize is None: stabilize = {}`.

### BUG-10: `setWidget()` called on QWidget — ✅ FIXED
**Files:** `src/plugins/widgets/sw4u_controls.py`, `judipedal_controls.py`
```python
self.setWidget(QWidget(layout=grid))  # QWidget has no setWidget method
```
`setWidget` is a QScrollArea/QDockWidget method. QWidget does not have it.
**Fix:** Replace with `self.setLayout(grid)` or change the base class.

## Moderate (Logic/Wrong Behavior)

### BUG-11: ManualTuner class not discoverable — ✅ FIXED (removed)
**File:** `src/plugins/apps/manual_tuner.py` (deleted)
Dead app. Class was named `ManualTuner` not `ManualTunerApp`, so invisible to plugin discovery. Removed entirely.

### BUG-12: `device_removed` never disconnects stale signal references
**Files:** `servitor.py` (ResultsInfo), `tunermon.py`, `diagnostics.py`

Only affects classes using `@DeviceManager.subscribe` (the all-devices variant). The `@DeviceManager.subscribe_to` decorator properly handles cleanup — it sets `self.device = None` and disables the widget. But `subscribe` classes that make manual signal connections beyond the decorator need to disconnect them in `device_removed`:

- **Servitor ResultsInfo:** `self.meter.swr.connect(...)` is never disconnected, `self.meter` reference is never cleared
- **TunerMon:** `device.signals.event.connect(self.event_received)` is never disconnected
- **Diagnostics:** `device.connect_monitor(monitor)` creates orphaned tabs on device removal

The decorator *does* pop the device from `self.devices` dict, so the device object may get garbage collected eventually — but explicit references like `self.meter` prevent that.

### BUG-13: `Plugins.__getattr__` raises KeyError
**File:** `src/plugin_loader.py`
```python
def __getattr__(self, name):
    return self._plugins['plugins.' + name]  # KeyError, not AttributeError
```
This breaks `hasattr(plugins, 'foo')` and `getattr(plugins, 'foo', default)`.

### BUG-14: Networking `send_later` captures client by reference
**File:** `src/networking/device_server.py`
```python
def send_later(self, message):
    QTimer.singleShot(10, lambda: self.client.sendTextMessage(message))
```
If `self.client` changes (new client connects) before the timer fires, the message goes to the wrong client or raises AttributeError.

### BUG-15: DeviceServer silently replaces old client socket
**File:** `src/networking/device_server.py`
When a new client connects, `self.client` is overwritten. The old socket is never closed or deleted — resource leak.

### BUG-16: `previous_connections` never persisted to QSettings
**File:** `src/networking/device_client.py`
The list grows in memory but is never written back to QSettings after the initial read.

### BUG-17: `self.foud` typo in judipedal_controls — ✅ FIXED
**File:** `src/plugins/widgets/judipedal_controls.py`
Typo for `self.four` or `self.fourth`.

### BUG-19: `AT600ProII.set_relays` builds malformed JSON for multi-field calls
**File:** `src/plugins/devices/at600proII.py`
```python
def set_relays(self, caps=None, inds=None, z=None):
    cmd = '{"command":{"set_relays":{'
    if caps:
        cmd += '"caps":%s' % (caps)
    if inds:
        cmd += '"inds":%s' % (inds)   # no comma separator!
```
Two defects: (1) no commas between fields — `set_relays(caps=5, inds=3)` produces
`{"caps":5"inds":3}`, invalid JSON; (2) falsy-zero — `set_relays(caps=0)` omits the
field entirely, so relays can't be explicitly zeroed. Works today only because callers
pass a single nonzero field at a time (e.g. `set_relays(z=1)`).
**Fix:** build a dict and `json.dumps` it, or use `is not None` checks + `','.join`.

### BUG-18: TOCTOU race in UDP datagram read
**File:** `src/networking/discovery.py`
```python
if self.watcher.pendingDatagramSize() != -1:
    dg = self.watcher.receiveDatagram(...)
```
Between check and read, datagram could vanish. Should use `while self.watcher.hasPendingDatagrams():`