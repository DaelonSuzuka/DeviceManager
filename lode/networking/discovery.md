# Discovery & Device Sharing

## UDP Discovery Service

Port 7755, broadcast every 5000ms, host timeout 30s.

### Beacon Message Format
```json
{"hostname": "HOSTNAME", "judi_remote_port": "43000"}
```

### Host Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Active: beacon received
    Active --> Active: subsequent beacon
    Active --> TimedOut: 30s no beacon
    TimedOut --> Active: beacon received
    TimedOut --> [*]: removed
```

- `host_found` signal emitted on first detection or re-activation after timeout
- `host_lost` signal emitted when timeout expires
- Local beacons are filtered (rejected when sender == local IP)

## WebSocket Device Server (port 43000)

### Paths

| Path | Purpose |
|------|---------|
| `/control` | Client connection; receives device inventory, can send create/remove commands |
| `/link?<port>` | Device data relay; connects directly to a device's serial port |

### Control Messages (Client → Server)
```json
{"create_device": {"profile": "AT-600ProII", "port": "COM3"}}
{"remove_device": {"guid": "..."}}
```

### Control Messages (Server → Client)
```json
{"device_added": {"guid": "...", "profile_name": "...", "port": "..."}}
{"device_removed": {"guid": "...", "profile_name": "...", "port": "..."}}
```

## WebSocket Device Client

- Connects to `ws://<address>:43000/control`
- On receiving `device_added`, creates a local proxy device with port `RemoteSerial:<address>:43000/link?<device_port>`
- The proxy device's `SerialDevice` base opens a second WebSocket to `/link` for bidirectional serial data relay
- On disconnect, all proxy devices are removed via `unlink_all_devices()`
- Supports `connect_on_startup` QSettings flag
- Remembers previous connection addresses

## See Also
- [summary.md](summary.md)