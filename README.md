# NetPulse – Network Observability and Fault Management Platform

NetPulse is a network monitoring and fault management platform that collects performance metrics from simulated network devices using **SNMP**, detects faults through threshold-based monitoring, and visualizes network health using **Prometheus and Grafana**.

The platform provides automated device polling, historical metric storage, device availability monitoring, and alert management through REST APIs.

## Features

- **SNMP-Based Monitoring:** Collects CPU usage, memory usage, inbound traffic, and outbound traffic from simulated network devices.
- **Automated Metric Collection:** Uses asynchronous background polling to collect metrics every 10 seconds.
- **Device Health Monitoring:** Tracks device availability, last-seen timestamps, and connection errors.
- **Fault Detection:** Detects CPU usage above 80% and memory usage above 80%, generating severity-based alerts.
- **Device Failure Detection:** Automatically detects unreachable devices and generates critical alerts.
- **Alert Management:** Supports viewing, acknowledging, and automatically resolving alerts when devices or metrics recover.
- **Historical Metrics:** Stores collected metrics in SQLite for historical analysis.
- **Real-Time Visualization:** Exposes metrics to Prometheus and visualizes performance, device status, and active alerts through Grafana dashboards.

## Architecture

```text
        Simulated Network Devices
       Router | Switch | Server
                  |
                  | SNMP GET
                  v
          FastAPI Backend
                  |
          PySNMP Monitoring
                  |
          Background Polling
             (10 seconds)
                  |
          +-------+--------+
          |                |
          v                v
      SQLite DB       Fault Detection
          |                |
          |                v
          |           Alert Management
          |                |
          +-------+--------+
                  |
                  v
          Prometheus Metrics
                  |
                  v
              Prometheus
                  |
                  v
               Grafana
          Monitoring Dashboard
```

## Technology Stack

| Category                | Technologies           |
| ----------------------- | ---------------------- |
| Backend                 | Python, FastAPI        |
| Network Monitoring      | SNMP, PySNMP           |
| Database                | SQLite, SQLAlchemy     |
| Metrics Collection      | Prometheus             |
| Visualization           | Grafana                |
| Asynchronous Processing | Python asyncio         |
| Containerization        | Docker, Docker Compose |
| API                     | REST APIs              |

## Project Structure

```text
Net Pulse/
│
├── backend/
│   └── app/
│       ├── models/
│       ├── routes/
│       ├── services/
│       ├── monitoring/
│       ├── database.py
│       └── main.py
│
├── simulator/
│   └── device_agent.py
│
├── prometheus/
│   └── prometheus.yml
│
├── grafana/
│   └── dashboards/
│       └── netpulse-dashboard.json
│
├── tests/
│
├── docker-compose.yml
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10 or later
- Docker Desktop
- Git

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd "Net Pulse"
```

### 2. Set up the Python environment

From the project root:

**Windows PowerShell:**

```powershell
python -m venv backend/venv
.\backend\venv\Scripts\Activate.ps1
```

Install the backend dependencies:

```powershell
pip install -r backend/requirements.txt
```

### 3. Start the simulated network devices

Open three separate terminals from the project root, activate the virtual environment, and run:

**Terminal 1 – Router**

```powershell
python simulator/device_agent.py --name Router-01 --port 1161
```

**Terminal 2 – Switch**

```powershell
python simulator/device_agent.py --name Switch-01 --port 1162
```

**Terminal 3 – Server**

```powershell
python simulator/device_agent.py --name Server-01 --port 1163
```

These agents simulate network devices and expose performance metrics through SNMP.

### 4. Start the FastAPI backend

Open another terminal:

```powershell
cd backend
uvicorn app.main:app --reload
```

The backend will be available at:

- API: [http://localhost:8000](http://localhost:8000)
- Interactive API documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
- Prometheus metrics endpoint: [http://localhost:8000/metrics](http://localhost:8000/metrics)

The background monitoring service automatically polls registered devices every 10 seconds.

### 5. Start Prometheus and Grafana

From the project root, run:

```powershell
docker compose up -d
```

Access the services:

| Service    | URL                                            |
| ---------- | ---------------------------------------------- |
| Prometheus | [http://localhost:9090](http://localhost:9090) |
| Grafana    | [http://localhost:3000](http://localhost:3000) |

Grafana's Prometheus data source should use:

```text
http://prometheus:9090
```

Import the dashboard configuration from:

```text
grafana/dashboards/netpulse-dashboard.json
```

## API Endpoints

| Method | Endpoint                         | Description                        |
| ------ | -------------------------------- | ---------------------------------- |
| POST   | `/devices/`                      | Register a device                  |
| GET    | `/devices/`                      | Retrieve all devices               |
| GET    | `/devices/{id}`                  | Retrieve a device by ID            |
| GET    | `/monitoring/history/{port}`     | Retrieve historical metrics        |
| GET    | `/monitoring/device-health`      | Retrieve device health information |
| GET    | `/alerts/`                       | Retrieve active alerts             |
| GET    | `/alerts/?status=all`            | Retrieve all alerts                |
| GET    | `/alerts/{alert_id}`             | Retrieve a specific alert          |
| POST   | `/alerts/{alert_id}/acknowledge` | Acknowledge an alert               |
| GET    | `/metrics`                       | Expose Prometheus metrics          |

## Fault Detection and Alert Management

NetPulse monitors device metrics and identifies abnormal conditions using predefined thresholds.

| Metric              |   Threshold | Severity |
| ------------------- | ----------: | -------- |
| CPU Usage           |   Above 80% | Critical |
| Memory Usage        |   Above 80% | Warning  |
| Device Availability | Unreachable | Critical |

When a device becomes unreachable, NetPulse updates its health status and generates a critical alert.

When the device recovers, its status is updated to online and the corresponding active device-down alert is automatically resolved.

Metric-based alerts are also resolved when the monitored metric returns to an acceptable range.

## Grafana Dashboard

The Grafana dashboard provides visibility into network performance and device health.

### Normal Operation

All three simulated devices are online, with zero active alerts.



### Fault Detection

Demonstrates device failure detection, offline status monitoring, and active alert generation.



### Dashboard Monitoring Panels

The dashboard includes:

- CPU usage across monitored devices.
- Memory utilization across monitored devices.
- Inbound and outbound network traffic.
- Device online/offline status.
- Active alerts and total active alert count.

## Future Improvements

- Add automated unit and integration tests using Pytest.
- Implement SNMP trap-based event handling.
- Add SNMPv3 authentication and encryption.
- Configure automatic Grafana dashboard provisioning.
- Extend monitoring to additional network devices.


## Running Tests

NetPulse uses **pytest** to test its REST API, SNMP service, fault detection logic, background monitoring, database operations, and Prometheus metrics.

### Install Dependencies

```bash
pip install -r backend/requirements.txt
pip install -r backend/requirements-dev.txt
```

### Run All Tests

```bash
pytest
```

### Run Tests with Coverage

```bash
pytest --cov=backend/app --cov-report=term-missing
```

### Test Results

- **49 automated tests passed**
- **100% statement coverage** across the application modules included in the coverage report.

The tests use an isolated in-memory SQLite database and mock external SNMP interactions where appropriate.


## Automated Testing

NetPulse includes an automated test suite built with **pytest** to validate API endpoints, SNMP communication, fault detection, background monitoring, database operations, and Prometheus metrics.

### Install Testing Dependencies

```bash
pip install -r backend/requirements-dev.txt
```

### Run All Tests

```bash
pytest
```

### Run Tests with Coverage

```bash
pytest --cov=backend/app --cov-report=term-missing
```

### Test Results

- **49 automated tests passed**
- **100% statement coverage**
- **331 statements covered**
- Tests use an isolated in-memory SQLite database.
- External SNMP interactions are mocked where appropriate to keep tests independent of running network devices.