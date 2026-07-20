# Serial Gateway Daemon (Pipe Dream)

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