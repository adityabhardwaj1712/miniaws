# 🚀 Mini Cloud Monitoring & Automation Platform

A production-ready cloud monitoring platform combining **AWS CloudWatch + Datadog + Ansible** functionality into a single self-hosted solution.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791?logo=postgresql)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **Multi-Server Management** | Add unlimited servers via SSH or agent-based connection |
| **Real-Time Monitoring** | CPU, RAM, Disk, uptime with time-series charts |
| **Alert System** | Threshold-based alerts with email & webhook notifications |
| **Script Execution** | Run Bash/Python scripts remotely via SSH |
| **API Key Auth** | HMAC-SHA256 hashed keys + JWT tokens |
| **Auto-Scaling Logic** | Evaluate CPU thresholds, simulate scale up/down |
| **Modern Dashboard** | Dark-themed React UI with Recharts graphs |

---

## 🏗️ Architecture

```
┌─────────────┐    ┌──────────────┐    ┌───────────┐
│   React UI  │◄──►│  FastAPI API  │◄──►│ PostgreSQL│
│  (Vite+TW)  │    │   (Async)    │    └───────────┘
└─────────────┘    │              │    ┌───────────┐
                   │              │◄──►│   Redis   │
┌─────────────┐    │              │    └───────────┘
│   Agent     │───►│  /metrics    │    ┌───────────┐
│  (psutil)   │    │  /ingest     │◄──►│  Celery   │
└─────────────┘    └──────────────┘    └───────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### 1. Clone & Configure

```bash
git clone <repo-url> mini-cloud-platform
cd mini-cloud-platform
cp .env.example .env
```

Edit `.env` and set your secrets:
```bash
# Generate secure keys:
python -c "import secrets; print(secrets.token_hex(32))"
# Generate Fernet key:
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 2. Start Services

```bash
docker compose up -d
```

This starts: PostgreSQL, Redis, Backend API, Celery Worker, Celery Beat, Frontend.

### 3. Run Database Migrations

```bash
docker compose exec backend alembic upgrade head
```

### 4. Access the Platform

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| API Docs | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |

### 5. Register & Login

1. Open http://localhost:5173
2. Click "Register" → create an account
3. Login with your credentials
4. Start adding servers!

---

## 🔧 Local Development (Without Docker)

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt

# Start PostgreSQL & Redis locally first, then:
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Agent

```bash
cd agent
pip install -r requirements.txt
python agent.py --server-id 1 --api-key mcp_xxx --endpoint http://localhost:8000 --interval 30
```

---

## 📡 API Endpoints

### Auth
```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@test.com","password":"Admin123!","role":"admin"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@test.com","password":"Admin123!"}'

# Get profile
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

### API Keys
```bash
# Generate key
curl -X POST http://localhost:8000/api/v1/apikeys \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name":"my-agent-key"}'

# List keys
curl http://localhost:8000/api/v1/apikeys \
  -H "Authorization: Bearer <token>"
```

### Servers
```bash
# Add server
curl -X POST http://localhost:8000/api/v1/servers \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name":"web-01","ip":"192.168.1.100","port":22,"connection_type":"agent"}'

# List servers
curl http://localhost:8000/api/v1/servers \
  -H "Authorization: Bearer <token>"

# Ping server
curl -X POST http://localhost:8000/api/v1/servers/1/ping \
  -H "Authorization: Bearer <token>"
```

### Metrics
```bash
# Ingest (used by agent)
curl -X POST http://localhost:8000/api/v1/metrics/ingest \
  -H "X-API-Key: mcp_xxx" \
  -H "Content-Type: application/json" \
  -d '{"server_id":1,"cpu_pct":45.2,"ram_pct":62.1,"disk_pct":30.0,"load_avg":1.5,"uptime_sec":86400}'

# Query metrics
curl "http://localhost:8000/api/v1/metrics/1?from=2024-01-01T00:00:00Z" \
  -H "Authorization: Bearer <token>"
```

### Alerts
```bash
# Create alert rule
curl -X POST http://localhost:8000/api/v1/alerts/rules \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"server_id":1,"metric":"cpu","operator":"gt","threshold":80,"severity":"critical"}'

# List alerts
curl http://localhost:8000/api/v1/alerts \
  -H "Authorization: Bearer <token>"

# Resolve alert
curl -X POST http://localhost:8000/api/v1/alerts/1/resolve \
  -H "Authorization: Bearer <token>"
```

### Scripts
```bash
# Create script
curl -X POST http://localhost:8000/api/v1/scripts \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name":"check-disk","content":"df -h","language":"bash"}'

# Execute script on server
curl -X POST http://localhost:8000/api/v1/scripts/1/execute \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"server_id":1}'
```

### Scaling
```bash
# Evaluate auto-scaling
curl -X POST http://localhost:8000/api/v1/scaling/evaluate \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"cpu_threshold_high":80,"cpu_threshold_low":20,"lookback_minutes":10}'

# List scaling events
curl http://localhost:8000/api/v1/scaling/events \
  -H "Authorization: Bearer <token>"
```

### Dashboard
```bash
# Get dashboard summary
curl http://localhost:8000/api/v1/dashboard/summary \
  -H "Authorization: Bearer <token>"
```

---

## 🔐 Security

| Feature | Implementation |
|---------|---------------|
| Passwords | bcrypt hashed |
| API Keys | HMAC-SHA256 hash (never stored in plaintext) |
| SSH Keys | Fernet encrypted at rest |
| JWT | HS256 with configurable expiry |
| Rate Limiting | slowapi + Redis (100/min API, 10/min auth) |
| CORS | Whitelisted frontend origin only |
| SQL Injection | SQLAlchemy ORM (parameterized queries) |

---

## 📁 Project Structure

```
mini-cloud-platform/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/     # All API routes
│   │   ├── core/                 # Config, security, dependencies
│   │   ├── models/               # SQLAlchemy ORM models
│   │   ├── schemas/              # Pydantic v2 schemas
│   │   ├── services/             # SSH, email, webhook, alert
│   │   ├── tasks/                # Celery async tasks
│   │   └── main.py               # FastAPI app
│   ├── alembic/                  # DB migrations
│   ├── tests/                    # pytest suite
│   └── Dockerfile
├── agent/                        # Standalone monitoring agent
├── frontend/                     # React + Vite + TailwindCSS
├── docker-compose.yml            # Dev environment
├── docker-compose.prod.yml       # Production environment
├── .github/workflows/ci.yml      # CI/CD pipeline
└── .env.example
```

---

## 🧪 Running Tests

```bash
cd backend
pip install pytest pytest-asyncio httpx anyio
python -m pytest tests/ -v
```

---

## 📦 Production Deployment

```bash
# Use production compose
docker compose -f docker-compose.prod.yml up -d

# Run migrations
docker compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

---

## 📄 License

MIT License — feel free to use and modify.
