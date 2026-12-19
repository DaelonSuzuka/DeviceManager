---
type: plan
status: active
summary: Codex Engine instrument daemon exists; persistent raw transport and GUI migration deferred.
keywords: [daemon, websocket, servitor, codex_client, serial]
---
# Codex Engine daemon

The first cut implements the smart daemon, not the separate transport owner. `src/bench_daemon.py` imports the existing profiles and exposes only named queries, not PTT or switching. It requires `codex-engine-pyqt` with `codex.daemon` (2eb05e9 or later). The normal GUI still owns serial ports directly: **stop one before starting the other**. Do not run calibration through this API. The original gateway proposal follows for design history.

On Servitor Prime, check `systemctl --user status codex-bench` and port ownership (`fuser -v /dev/ttyS[0-5] /dev/ttyUSB*`). Check `/dev/serial/by-id` before assuming the USB assignments. Start on demand from the DeviceManager checkout with its uv environment provisioned:

```sh
systemd-run --user --collect --unit=codex-bench --working-directory="$PWD" "$PWD/.venv/bin/python" -u src/bench_daemon.py /dev/ttyS[0-5] /dev/ttyUSB0 /dev/ttyUSB1 /dev/ttyUSB2
```

This is a transient unit. Use `journalctl --user -u codex-bench` and `systemctl --user stop codex-bench`. No login startup. Serial discovery is active (sends protocol probes); use only known rig ports. The daemon listens on IPv4 loopback without application auth. From the desktop use `ssh -4 -N -L 127.0.0.1:43001:127.0.0.1:43001 servitor-prime.local` and install just `codex-engine-pyqt/client` or put that directory on the Python path. No Qt required on the client.

```python
from codex_client import Engine
with Engine() as rig:
    print(rig.devices())  # wait for enumeration; check profile, port and identity
    print(rig['Alpha4510A'].forward.history(seconds=30))
```

Use the instance `id` if a profile is ambiguous. Subscribe with `rig['TS-480'].frequency.connect(callback)` before calling `get_vfoA_frequency()`. Calls enqueue queries, not confirmed hardware responses. Tuner `adc_probe()` needs the special bench image; observe `adc_received`. Reconnect with a fresh Engine, re-list and re-subscribe. The daemon retains up to 4096 events per signal while that device stays attached, not across daemon restarts. Events include `seq`, Unix `time` and `args`.

## Optional Ethernet instrument

The [KC901C+ plugin](../plugins/devices.md) is opt-in. Set `kc901c/host` and optionally `kc901c/port` (default 901) in `QSettings('DaelonCo', 'DeviceManager')` on the **daemon host**, then restart the bench daemon. Remove the host key to disable. A successful acquisition in the desktop VNA tab saves these keys on that computer. On a headless bench use the DeviceManager interpreter, e.g.:

```python
from qtpy.QtCore import QSettings
s = QSettings('DaelonCo', 'DeviceManager')
s.setValue('kc901c/host', '10.0.90.1')  # Servitor bench; verify on instrument IP SET
s.sync()
```

Listing `rig['KC901C+']` confirms configuration only. Verify by acquiring, checking the ID, sweeping and releasing. On Servitor use `~/.local/bin/uv run --no-project --with 'websockets>=15' python` with `~/projects/codex-engine-pyqt/client` on the Python path for the client, not the Qt venv. Reconnect by waiting for `released` and acquiring again; the instrument does not get polled on daemon startup.

## Original proposal: serial gateway daemon

## Problem

During development, DeviceManager is constantly restarted. Each restart opens and closes serial ports. Eventually the OS COM port handler blows up — ports go missing, require a reboot. This is the classic embedded dev pain point.

## Vision

A **serial gateway daemon** that lives between app launches. It holds serial port connections open persistently, runs the JUDI message router, and exposes device data over WebSocket. The app becomes a thin UI client that connects to the daemon (even on localhost) instead of directly to serial ports.

## Why This Already Works

The networking system already does this — for *remote* machines. The WebSocket server (`DeviceServer`) on port 43000 tunnels serial traffic through `/link`. The client gets a `RemoteSerial` proxy device that talks to the real device through the pipe. The serial gateway daemon is the same architecture, just pointed at localhost instead of a remote IP.

**Daemon** = stripped-down DeviceServer + device discovery + JUDI message routing
**App** = connects via DeviceClient to localhost:43000, gets RemoteSerial proxy devices

## Key Design Points

- Daemon owns the serial ports — app never touches them directly
- Daemon survives app crashes and restarts — ports stay open
- Multiple app instances can connect simultaneously (unlike current single-client server)
- Same WebSocket/JUDI protocol already works — reuse DeviceClient and RemoteSerial
- UDP discovery works for remote daemons; localhost connections Just Work
- Daemon could be a Windows service or a system tray process
- **Hot-reloadable device config** — push new baud rates, device profiles, or autodetection rules into the daemon without restarting it. Critical for production: adding a new device to the bench mid-run without losing existing port connections

## Responsibility Boundary (Open Design Question)

What the daemon owns vs. what the app owns is the critical design decision. Two models:

### Model A: Transport-Only Daemon
Daemon owns only the **transport layer** — open/close ports, raw byte I/O, port discovery, connection multiplexing. App owns everything else: `SerialDevice` classes, JUDI parsing, message routing, signal emission. The daemon hands you a raw byte stream over WebSocket.

**Pro:** App can iterate on device classes without restarting the daemon. Just restart the app — daemon keeps ports held open.
**Con:** App still needs to know baud rates, delimiters, etc. at connect time. No autodetection in the daemon.

### Model B: Smart Daemon
Daemon owns transport **and** `SerialDevice` instances. Runs JUDI message routing, emits structured data over WebSocket. App is a pure UI client.

**Pro:** Multiple apps get consistent parsed data. Daemon can autodetect devices. Simpler app.
**Con:** Can't iterate on device classes without restarting the daemon. Back to square one for development.

**The real need:** during development, you're constantly changing SerialDevice classes. The daemon has to stay out of the way of that loop.

## Autodetection Through a Proxy

Current autodetection: open port → try baud rates → send probe → check response against device signatures. This requires both transport AND device knowledge. With a transport-only daemon, the app needs to drive detection remotely.

**Approach: probing mode.** The app tells the daemon "try baud 38400 on COM5, send these bytes, give me back what comes." The app does the pattern matching. Once the app identifies the device, the connection settles into a steady byte pipe.

**Complication:** baud rate switching mid-stream. The daemon needs a control channel for the app to reconfigure port parameters (baud, parity, stop bits) without closing the connection. This maps to the existing `/control` WebSocket path in the current server design.

## Open Questions

- Does the daemon need its own UI (tray icon, port status) or is it headless?
- Should the daemon support multiple simultaneous clients (current server doesn't)?
- How does the daemon handle device hotplug (new serial port appears while running)?
- Should the app fall back to direct serial if the daemon isn't running?

## Relationship to Current Networking Code

The existing `DeviceServer`, `DeviceClient`, `RemoteSerial`, and UDP discovery are the foundation. BUG-14 (send_later race), BUG-15 (single-client replacement), and BUG-18 (TOCTOU in UDP) would need fixing when the daemon becomes real. For now, the networking code is unused and can stay as-is — it's the prototype for this pipe dream.

## See Also
- [../networking/summary.md](../networking/summary.md)
- [../networking/discovery.md](../networking/discovery.md)