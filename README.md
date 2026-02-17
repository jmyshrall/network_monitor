# Network Monitor

A real-time network device monitoring application built with Python and Flask. It pings configured devices on a regular interval, logs status history to a SQLite database, and exposes a REST API alongside a web dashboard for visualization.

## Features

- Concurrent device polling via threads
- Persistent status and event history in SQLite
- REST API for devices, history, statistics, and events
- Web dashboard with live status cards, uptime stats, and event feed
- Add and remove devices at runtime through the API or dashboard
- Configurable scan interval and ping timeout

## Project Structure

```
├── main.py                        # Application entry point
├── requirements.txt
├── config/
│   └── devices.json               # Initial device configuration
└── src/
    ├── monitor/
    │   ├── device.py              # Device dataclass and status model
    │   ├── pinger.py              # Subprocess-based ping with response time parsing
    │   ├── scanner.py             # Threaded multi-device scan loop
    │   └── logger.py              # SQLite logging (status, events, uptime stats)
    └── api/
        ├── server.py              # Flask app setup, device loading, callbacks
        ├── routes.py              # REST API route definitions
        ├── database.py            # API-facing database wrapper
        └── dashboard/
            ├── index.html
            ├── script.js
            └── styles.css
```

## Requirements

- Python 3.8+
- `ping` available on the system PATH (standard on Linux, macOS, and Windows)

```bash
pip install -r requirements.txt
```

Dependencies: `flask`, `flask-cors`

## Configuration

Edit `config/devices.json` to define the initial set of devices to monitor:

```json
{
  "devices": [
    {
      "ip_address": "192.168.1.1",
      "name": "Default Gateway",
      "device_type": "router"
    }
  ]
}
```

Supported `device_type` values: `router`, `server`, `computer`, `printer`, `iot`, `unknown`.

If the config file is missing, a default one is created automatically with Google DNS, Cloudflare DNS, and a local gateway entry.

## Running

```bash
python main.py
```

The server starts on `http://0.0.0.0:5000` by default.

- Dashboard: `http://localhost:5000`
- API root: `http://localhost:5000/api`

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/devices` | List all devices with current status |
| GET | `/api/devices/<ip>` | Get a specific device |
| POST | `/api/devices` | Add a new device |
| DELETE | `/api/devices/<ip>` | Remove a device |
| GET | `/api/devices/<ip>/history` | Status history (`?hours=24`) |
| GET | `/api/devices/<ip>/stats` | Uptime statistics (`?hours=24`) |
| GET | `/api/statistics` | Aggregate stats across all devices |
| GET | `/api/events` | Recent status change events (`?limit=50`) |
| POST | `/api/scan` | Trigger an immediate scan |

**Add device request body:**
```json
{
  "ip_address": "10.0.0.1",
  "name": "Office Switch",
  "device_type": "router"
}
```

## Implementation Notes

**Scanning:** `Scanner` spawns one thread per device per scan cycle and uses a lock to safely update shared device state. Scans run on a background daemon thread at the configured interval (default: 30 seconds).

**Ping:** `Pinger` invokes the system `ping` command via `subprocess` and parses response time from stdout using regex. The command arguments differ between Windows and Unix platforms and are selected automatically at runtime.

**Logging:** All status checks and state-change events are written to a SQLite database at `logs/network_monitor.db`. The schema includes a `devices` table, a `status_logs` table (one row per check), and an `events` table (one row per status transition).

**Callbacks:** `Scanner.register_callback` accepts a function `(device, status_changed)` that is called after each device check. The server uses this to write events and status logs to the database.

**Dashboard:** The frontend polls the API every 30 seconds and renders device cards, a summary stats bar, and a recent events list. Devices can be added or removed through modal forms without restarting the server.
