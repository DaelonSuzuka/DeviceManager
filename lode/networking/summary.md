# Networking Summary

## Status: working experiment, not in real use

The whole networking layer was an experiment, enabled by an architectural observation:
all serial traffic already flowed through one **narrow waist**, so instead of delivering
byte sequences to the local app, they could be forwarded through a WebSocket. Two
DeviceManager instances (desktop + bench mini-PC) would discover each other, handshake,
and the bench's devices would appear on the desktop as if locally connected. **It worked,
but turned out not to be very useful** — the operator's real remote workflow is a
VS Code remote workspace on the mini-PC over SSH. Dormant, kept per junk-drawer policy.

## Overview

DeviceManager supports sharing devices across the network so a remote instance can use locally-connected hardware.

```mermaid
graph TD
    subgraph Host A
        DS_A[DiscoveryService<br/>UDP 7755]
        SRV_A[DeviceServer<br/>WS :43000]
        DM_A[DeviceManager]
        SER[Serial Devices]
    end

    subgraph Host B
        DS_B[DiscoveryService<br/>UDP 7755]
        CLI_B[DeviceClient<br/>WS Client]
        DM_B[DeviceManager]
        PROX[RemoteSerial Devices]
    end

    SER -->|JUDI JSON| DM_A
    DM_A --> SRV_A
    DS_A -->|UDP beacon| DS_B
    CLI_B -->|WS /control| SRV_A
    CLI_B -->|WS /link| SRV_A
    SRV_A -->|proxy serial data| CLI_B
    CLI_B -->|create proxy device| PROX
    PROX --> DM_B
```

## Key Components

| Component | File | Role |
|-----------|------|------|
| DiscoveryService | `src/networking/discovery.py` | UDP beacon (port 7755), host discovery, timeout tracking |
| DeviceServer | `src/networking/device_server.py` | WebSocket server (port 43000), shares local devices |
| DeviceClient | `src/networking/device_client.py` | WebSocket client, connects to remote server, creates proxy devices |
| NetworkStatusWidget | `src/networking/status_widget.py` | Status bar UI showing connection state, host list |
| get_ip() | `src/networking/utils.py` | Utility to get local IP address |

## Connection Flow

1. Each instance broadcasts UDP beacons every 5s with hostname + judi_port
2. Other instances detect beacons, create `Host` objects, track timeouts (30s)
3. User connects via NetworkStatusWidget → DeviceClient opens WebSocket to `/control`
4. Server sends `device_added` messages for each local device
5. Client creates proxy devices with `RemoteSerial:<address>:43000/link?<port>` as port
6. Proxy devices connect WebSocket to `/link` path for serial data relay

## See Also
- [discovery.md](discovery.md)