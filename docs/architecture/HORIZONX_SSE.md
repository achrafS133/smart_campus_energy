# HorizonX SSE — Real-Time Energy Streaming Layer

**Project:** PFE Achraf ER-RAHOUTI · UMI / UM6P · 2025–2026
**Component:** `apps/iot-edge/scripts/mqtt_live_dashboard.py` (port `8888`)
**Consumers:** OMEGA OS Command Center (`apps/command-center/`), HorizonX static dashboard (`infra/.mqtt-test/dashboard.html`)

---

## 1. Purpose

**HorizonX** is a lightweight Python bridge service that connects the campus IoT sensor
network to the web front-end and pushes live energy telemetry **in real time**. It is the
component that makes the *digital twin* feel alive: campus load (kW), active rooms, and
anomalies appear on screen the instant a sensor reports.

Its primary real-time transport is **SSE (Server-Sent Events)**, with an automatic
**polling fallback** for resilience.

---

## 2. What is SSE (and why not polling / WebSocket)?

**Server-Sent Events** is a web standard where the **server pushes data to the browser
over a single, long-lived HTTP connection** (`Content-Type: text/event-stream`). The
browser opens the connection once (via the native `EventSource` API) and simply receives
`data:` frames as they are produced.

| Transport | Direction | Fit for HorizonX | Notes |
|-----------|-----------|------------------|-------|
| **Polling** | client → server (repeated) | ❌ inefficient | Client asks "any updates?" every N seconds → wasted CPU/bandwidth, latency = poll interval. Kept only as a **fallback**. |
| **WebSocket** | client ↔ server (bidirectional) | ⚠️ overkill | Full duplex, extra handshake/protocol complexity. Not needed since data flows only one way. |
| **SSE** | server → client (one-way) | ✅ ideal | Native `EventSource`, auto-reconnect, plain HTTP, low overhead. Perfect for a live monitoring screen. |

Because telemetry only flows **one way** (sensors → screen), SSE is the simplest transport
that fully satisfies the requirement.

---

## 3. MQTT-to-SSE Bridge Architecture

HorizonX is a **fan-in / fan-out bridge**: it fans *in* many MQTT sensor topics into a
single in-memory state store, then fans *out* that state to every connected SSE client.

```mermaid
flowchart LR
    subgraph Edge["IoT Edge"]
        S1["Energy sensors<br/>power_kwh / building / room"]
        CV["CV Edge node<br/>YOLOv8 occupancy"]
    end

    subgraph Broker["MQTT Broker"]
        EMQX["EMQX :1883<br/>topic campus/#"]
    end

    subgraph HX["HorizonX :8888 (mqtt_live_dashboard.py)"]
        SUB["paho-mqtt client<br/>_on_message()"]
        STATE["DashboardState<br/>(in-memory, thread-safe)"]
        BCAST["_broadcast()<br/>fan-out to SSE clients"]
        EP_EVENTS["GET /events<br/>text/event-stream"]
        EP_STATE["GET /api/state<br/>JSON snapshot"]
        EP_HEALTH["GET /health"]
    end

    subgraph FE["Front-end"]
        PROXY["Vite proxy<br/>/api/horizonx/*"]
        HOOK["useHorizonxSSE.ts<br/>EventSource + fallback"]
        OMEGA["OMEGA Command Center<br/>graph · charts · KPIs"]
    end

    S1 -->|MQTT publish| EMQX
    CV -->|MQTT publish| EMQX
    EMQX -->|subscribe campus/#| SUB
    SUB --> STATE
    STATE --> BCAST
    BCAST --> EP_EVENTS
    STATE --> EP_STATE
    EP_EVENTS -->|SSE stream| PROXY
    EP_STATE -->|poll fallback| PROXY
    PROXY --> HOOK
    HOOK --> OMEGA
```

### 3.1 Server internals (`mqtt_live_dashboard.py`)

- **`DashboardState`** — a thread-safe (`threading.Lock`) in-memory store. On each message
  it recomputes:
  - `campus_load_kw` — sum of all current room power readings,
  - `building_power` — aggregated per building,
  - `active_rooms` — count of reporting rooms,
  - `timeline` — rolling window of the last 60 points (`deque(maxlen=60)`),
  - `recent` — last 12 raw events (`deque(maxlen=12)`).
- **`_on_message()`** — MQTT callback: parses JSON payload → `STATE.ingest(topic, payload)`
  → `_broadcast(snapshot)`.
- **`_broadcast()`** — iterates the list of per-client queues (`_sse_clients`) and pushes the
  new snapshot; dead/full queues are pruned.
- **`_mqtt_loop()`** — runs the paho-mqtt client in a daemon thread with a **3-second
  reconnect loop** if the broker connection drops.

### 3.2 HTTP endpoints

| Endpoint | Content-Type | Role |
|----------|--------------|------|
| `GET /events` | `text/event-stream` | **Primary** SSE stream. Sends an initial full snapshot, then `data: {json}\n\n` frames, plus a `: keepalive` comment every 15 s. |
| `GET /api/state` | `application/json` | **Fallback** — full snapshot on demand (used by polling). Also carries `mqtt_ready`. |
| `GET /health` | `application/json` | Liveness: `mqtt_ready`, `total_messages`, `active_rooms`. |
| `GET /` → `/dashboard.html` | `text/html` | Static HorizonX dashboard (redirect). |

---

## 4. Data Flow — Mermaid Sequence Diagram

End-to-end sequence from a physical sensor reading to a rendered UI update, including the
SSE handshake, keep-alive, and the polling-fallback path.

```mermaid
sequenceDiagram
    autonumber
    participant SENS as Campus Sensor
    participant EMQX as EMQX Broker (:1883)
    participant HX as HorizonX (:8888)
    participant STATE as DashboardState
    participant BROWSER as Browser EventSource
    participant UI as OMEGA Command Center

    Note over HX: Startup — daemon thread
    HX->>EMQX: connect() + subscribe("campus/#", qos=1)
    EMQX-->>HX: CONNACK (mqtt_ready = true)

    Note over BROWSER,HX: SSE handshake (primary transport)
    BROWSER->>HX: GET /api/horizonx/events (Accept: text/event-stream)
    HX-->>BROWSER: 200 · text/event-stream · keep-alive
    HX-->>BROWSER: data: {type:"snapshot", data:{...}}  (initial state)
    BROWSER->>UI: render initial snapshot

    Note over SENS,UI: Live update on every reading
    SENS->>EMQX: PUBLISH campus/BLD-MAIN/R12 {power_kwh: 3.1}
    EMQX->>HX: on_message(topic, payload)
    HX->>STATE: ingest() → recompute load / building / timeline
    STATE-->>HX: fresh snapshot
    HX-->>BROWSER: data: {type:"update", data:{...}}  (push)
    BROWSER->>UI: update graph · charts · KPIs (real time)

    Note over HX,BROWSER: Idle keep-alive (every 15s)
    HX-->>BROWSER: : keepalive

    Note over BROWSER,HX: Failure path → automatic fallback
    HX--xBROWSER: connection lost (service/proxy down)
    BROWSER->>BROWSER: onerror → close() → startPolling()
    loop every 5s until SSE recovers
        BROWSER->>HX: GET /api/horizonx/state
        alt HorizonX reachable
            HX-->>BROWSER: 200 · JSON snapshot
            BROWSER->>UI: update (transport = "poll")
        else unreachable
            HX--xBROWSER: timeout / error
            BROWSER->>UI: mark transport = "offline" (keep last snapshot)
        end
    end
```

---

## 5. Snapshot Payload Schema

Every SSE frame and every `/api/state` response carries the full live campus state:

```json
{
  "campus": "UM6P Benguerir",
  "total_messages": 12480,
  "power_messages": 9310,
  "last_event_ts": "2024-05-15T14:30",
  "campus_load_kw": 233.4,
  "active_rooms": 42,
  "timeline": [{ "ts": "2024-05-15 14:29", "kw": 231.0 }],
  "buildings": [
    { "id": "BLD-MAIN", "name": "GU Central", "full_name": "Green Universe Central", "kw": 88.2 }
  ],
  "rooms": [{ "id": "BLD-SCI/R12", "building_id": "BLD-SCI", "building": "School of Science", "room": "R12", "kw": 3.1 }],
  "recent": [{ "time": "2024-05-15 14:30:02", "building": "GU Central", "room": "R12", "kw": 2.4 }]
}
```

The front-end types mirror this schema in `apps/command-center/src/types/horizonx.ts`
(`HorizonxSnapshot`, `HorizonxSseEvent`).

---

## 6. Resilience Mechanism

HorizonX is designed so the monitoring UI **never goes dead**, even during a live demo.

```mermaid
stateDiagram-v2
    [*] --> Connecting
    Connecting --> SSE_Live: EventSource open + first frame
    SSE_Live --> SSE_Live: data frame / keepalive
    SSE_Live --> Polling: onerror (close SSE)
    Polling --> Polling: /api/state OK every 5s
    Polling --> Offline: /api/state timeout/error
    Offline --> Polling: retry next tick (keeps last snapshot)
    Polling --> SSE_Live: browser auto-reconnect succeeds
    note right of Offline
        UI keeps the last known snapshot.
        transport flag = "offline"
        (never a blank/broken screen)
    end note
```

Layered resilience:

1. **Broker layer** — `_mqtt_loop()` auto-reconnects to EMQX every 3 s; `mqtt_ready`
   reflects subscription health.
2. **Transport layer** — the browser's native `EventSource` auto-reconnects SSE; the
   `: keepalive` comment every 15 s prevents idle proxies from dropping the connection.
3. **Application layer** — `useHorizonxSSE.ts` degrades to **polling `/api/horizonx/state`**
   every 5 s on SSE error, and exposes a `transport` flag (`"sse" | "poll" | "offline"`)
   the UI can display.
4. **UX layer** — on total loss, the last known snapshot is retained (no blank screen);
   status is surfaced instead of failing silently.

---

## 7. Why It Matters (project value)

| Benefit | Explanation |
|---------|-------------|
| **True real-time** | Load, occupancy and anomalies update the instant a sensor reports — not on a fixed refresh. |
| **Living Digital Twin** | The UI moves in sync with the physical campus — the core promise of the digital twin. |
| **Lightweight** | One persistent connection vs. thousands of repeated requests → far less CPU/network than polling. |
| **Event-driven** | The server pushes on new data, matching an IoT event-driven architecture. |
| **Resilient** | Automatic polling fallback + last-snapshot retention → no broken UI during a live demo. |
| **Simple** | One-way data flow → SSE is sufficient and avoids WebSocket complexity. |

---

## 8. Related Files

| Layer | File |
|-------|------|
| SSE server / MQTT bridge | `apps/iot-edge/scripts/mqtt_live_dashboard.py` |
| Static dashboard | `apps/iot-edge/infra/.mqtt-test/dashboard.html` |
| Front-end hook (SSE + fallback) | `apps/command-center/src/hooks/useHorizonxSSE.ts` |
| Front-end types | `apps/command-center/src/types/horizonx.ts` |
| Dev proxy config | `apps/command-center/vite.config.ts` (`/api/horizonx/*`) |
| UI consumers | `apps/command-center/src/pages/CommandCenterPage.tsx`, `components/omega/*` |

---

## 9. One-Line Summary

> HorizonX is an MQTT→SSE bridge: it consumes sensor messages from the EMQX broker,
> computes live campus energy state in memory, and pushes it in real time to the OMEGA
> Command Center via Server-Sent Events, with automatic polling fallback for resilience.
