# Chimaera AI Trader v6.2.0

<div align="center">

**An intelligent automated trading platform powered by machine learning and real-time market analysis**

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.112-green.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-15.4-black.svg)](https://nextjs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Project Structure](#project-structure)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

---

## 🎯 Overview

Chimaera is an advanced AI-powered trading platform that combines real-time market data analysis with machine learning to generate trading signals and execute automated trades. The system uses Recursive Least Squares (RLS) adaptive learning algorithms to continuously improve its predictions based on live market data.

### Key Capabilities

- **Real-time Market Analysis**: Live tick streaming from Deriv API
- **AI-Powered Signal Generation**: RLS-based adaptive learning engine
- **Automated Trading**: Execute trades based on AI recommendations
- **Risk Management**: Built-in risk controls and position sizing
- **Backtesting**: Historical strategy performance analysis
- **Live Monitoring**: Real-time dashboard with WebSocket updates
- **Market Sentiment**: Global AI sentiment tracking across symbols

---

## ✨ Features

### 🤖 AI Trading Engine
- **Adaptive RLS Learning**: Online learning algorithm that adapts to market conditions
- **Multi-symbol Support**: Track and trade multiple symbols simultaneously
- **Confidence-based Execution**: Only trades when AI confidence exceeds threshold
- **Real-time Signal Generation**: BUY/SELL/HOLD recommendations updated on every tick

### 📊 Trading Features
- **Automated Trade Execution**: Demo trading via Deriv API
- **Trade History**: Complete audit trail of all trades
- **Performance Tracking**: PnL, win rate, and confidence metrics
- **Risk Controls**: Max drawdown, daily loss limits, position sizing

### 📈 Market Data
- **Live Tick Streaming**: Real-time price updates via WebSocket
- **Market Sentiment**: Global AI sentiment aggregation
- **Historical Data**: Backtest and analyze historical performance
- **Multi-symbol Monitoring**: Track multiple trading pairs

### 🎨 Dashboard
- **Real-time Monitoring**: Live strategy performance and system health
- **Interactive Charts**: Performance history and market data visualization
- **Trade Assistant**: Manual trade execution interface
- **System Metrics**: CPU, memory, disk, and network monitoring

---

## 🏗️ Architecture

Chimaera follows a microservices architecture with clear separation of concerns:

```
┌─────────────────┐
│   Frontend      │  Next.js/React Dashboard (Port 9040)
│   (Web UI)      │
└────────┬────────┘
         │ HTTP/WebSocket
         │
┌────────▼────────┐
│   Backend API   │  FastAPI Server (Port 9021)
│   (Python)      │
└────────┬────────┘
         │
    ┌────┴────┬──────────┬──────────┐
    │         │          │          │
┌───▼───┐ ┌──▼───┐ ┌────▼────┐ ┌───▼────┐
│Postgres│ │Redis │ │Deriv API│ │Learning │
│   DB   │ │Cache │ │  WS     │ │ Engine  │
└────────┘ └──────┘ └─────────┘ └─────────┘
```

### Component Overview

1. **Frontend (Next.js)**: React-based dashboard with real-time WebSocket connections
2. **Backend API (FastAPI)**: RESTful API and WebSocket endpoints
3. **PostgreSQL**: Persistent storage for strategies, trades, backtests, and runs
4. **Redis**: Caching, pub/sub for real-time signal broadcasting, and state management
5. **Deriv Integration**: WebSocket connection for live market data and trade execution
6. **Learning Engine**: RLS-based adaptive model for signal generation

---

## 🛠️ Technology Stack

### Backend
- **Framework**: FastAPI 0.112.2
- **Language**: Python 3.11+
- **Database**: PostgreSQL 16 (SQLAlchemy 2.0)
- **Cache**: Redis 7
- **WebSockets**: websockets 12.0
- **ML/AI**: NumPy, Pandas (RLS algorithm)
- **Migrations**: Alembic

### Frontend
- **Framework**: Next.js 15.4
- **Language**: TypeScript 5.6
- **UI Library**: React 18.3
- **Styling**: Tailwind CSS 3.4
- **Charts**: Recharts 2.13, Chart.js
- **Animations**: Framer Motion 11.3

### Infrastructure
- **Containerization**: Docker & Docker Compose
- **Database**: PostgreSQL 16 Alpine
- **Cache**: Redis 7 Alpine

---

## 📦 Prerequisites

- **Docker** 20.10+ and **Docker Compose** 2.0+
- **Git** for cloning the repository
- **Deriv Account** (for API access - demo mode available)

---

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone git@github.com:mwangiiharun/chimaera.git
cd chimaera
```

### 2. Configure Environment Variables

Create `backend/.env` file:

```env
# Database
POSTGRES_USER=chimaera
POSTGRES_PASSWORD=chimaera_pw
POSTGRES_DB=chimaera
POSTGRES_HOST=db
POSTGRES_PORT=5432

# Redis
REDIS_HOST=cache
REDIS_PORT=6379
REDIS_DB=0

# Deriv API (Get from https://deriv.com)
DERIV_APP_ID=your_app_id
DERIV_API_TOKEN=your_api_token
DERIV_SYMBOL=R_50
DERIV_USE_DEMO=true

# Application
API_PORT=9021
FRONTEND_PORT=9040
LOG_LEVEL=info
AUTO_TRADER_ENABLED=true
```

### 3. Start Services

```bash
docker-compose up -d
```

This will start:
- PostgreSQL database (port 5432)
- Redis cache (port 9063)
- Backend API (port 9021)
- Frontend web app (port 9040)

### 4. Verify Installation

- **Frontend**: http://localhost:9040
- **API Health**: http://localhost:9021/health
- **API Docs**: http://localhost:9021/docs

---

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `POSTGRES_USER` | Database username | `chimaera` |
| `POSTGRES_PASSWORD` | Database password | `chimaera_pw` |
| `POSTGRES_DB` | Database name | `chimaera` |
| `REDIS_HOST` | Redis hostname | `cache` |
| `DERIV_APP_ID` | Deriv application ID | Required |
| `DERIV_API_TOKEN` | Deriv API token | Required |
| `DERIV_SYMBOL` | Default trading symbol | `R_50` |
| `AUTO_TRADER_ENABLED` | Enable auto-trading | `true` |
| `API_PORT` | Backend API port | `9021` |
| `FRONTEND_PORT` | Frontend web port | `9040` |

### Learning Engine Configuration

The learning engine uses adaptive RLS (Recursive Least Squares) with the following parameters:

- **Window Size**: 256 ticks (rolling price window)
- **Feature Vector**: 7 features (momentum, volatility, trend, time-of-day)
- **Buy Threshold**: 0.02% predicted return
- **Sell Threshold**: -0.02% predicted return
- **Confidence Scale**: 1000.0

These can be adjusted in `backend/app/services/learning_engine.py`.

---

## 📖 Usage

### Starting the Platform

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down
```

### Accessing the Dashboard

1. Open http://localhost:9040 in your browser
2. The dashboard shows:
   - Market sentiment summary
   - Live strategy monitoring
   - System health metrics
   - Trade history
   - Performance charts

### Enabling Auto-Trading

1. Navigate to the dashboard
2. Toggle the "Auto-Trader" switch
3. The system will:
   - Wait for learning engine to collect data (20+ ticks)
   - Start executing trades based on AI signals
   - Log all trades to the database

### Manual Trading

Use the Trade Assistant component in the dashboard to execute manual trades based on AI recommendations.

---

## 📡 API Documentation

### REST Endpoints

#### Health & System
- `GET /health` - API health check
- `GET /system/status` - System health and metrics
- `GET /system/metrics/history` - Historical system metrics
- `WebSocket /system/ws/status` - Real-time system status stream

#### Trading
- `GET /trades` - List all trades
- `GET /trades/{id}` - Get trade details
- `POST /trades/new/{run_id}` - Create demo trade

#### Strategies
- `GET /strategies` - List all strategies
- `GET /strategies/{id}` - Get strategy details
- `POST /strategies` - Create new strategy
- `PUT /strategies/{id}` - Update strategy
- `DELETE /strategies/{id}` - Delete strategy

#### Backtests
- `GET /backtests` - List all backtests
- `GET /backtests/{id}` - Get backtest details
- `POST /backtests/new/{strategy_id}` - Create backtest

#### Runs
- `GET /runs` - List all runs
- `GET /runs/{id}` - Get run details
- `POST /runs/start/{strategy_id}` - Start new run
- `POST /runs/complete/{run_id}` - Complete run

#### Auto-Trader
- `GET /autotrader/status` - Get auto-trader state
- `POST /autotrader/toggle` - Enable/disable auto-trader
- `WebSocket /autotrader/ws/status` - Real-time auto-trader status

#### Market Data
- `WebSocket /market/ws/ticks?symbol=R_50` - Live tick stream with AI overlay
- `WebSocket /market/ws/sentiment` - Global AI sentiment stream
- `WebSocket /market/ws/signals` - AI signal stream
- `GET /market/subscribe?symbol=R_50` - SSE tick stream

#### Risk Management
- `GET /risk` - List risk policies
- `GET /risk/{id}` - Get risk policy
- `POST /risk` - Create risk policy
- `PUT /risk/{id}` - Update risk policy
- `DELETE /risk/{id}` - Delete risk policy

### WebSocket Endpoints

All WebSocket endpoints use JSON message format:

```json
{
  "type": "message_type",
  "data": { ... }
}
```

**Connection Example:**
```javascript
const ws = new WebSocket('ws://localhost:9021/market/ws/sentiment');
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log(message);
};
```

---

## 📁 Project Structure

```
chimaera-v6.0/
├── backend/
│   ├── app/
│   │   ├── api/              # API route handlers
│   │   │   ├── routes_*.py   # Individual route modules
│   │   ├── core/             # Core configuration
│   │   ├── integrations/     # External API integrations
│   │   │   ├── deriv_api.py  # Deriv trading API
│   │   │   └── deriv_ws.py   # Deriv WebSocket client
│   │   ├── models/           # SQLAlchemy models
│   │   ├── services/         # Business logic
│   │   │   ├── auto_trader.py      # Auto-trading engine
│   │   │   ├── learning_engine.py  # RLS AI engine
│   │   │   ├── risk_engine.py      # Risk management
│   │   │   └── sentiment_hub.py    # Signal broadcasting
│   │   ├── utils/            # Utility functions
│   │   └── main.py           # FastAPI application
│   ├── migrations/           # Alembic database migrations
│   ├── requirements.txt      # Python dependencies
│   └── Dockerfile            # Backend container
│
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── pages/           # Next.js pages
│   │   ├── lib/             # API clients and utilities
│   │   └── styles/          # Global styles
│   ├── package.json         # Node dependencies
│   └── Dockerfile           # Frontend container
│
├── scripts/                  # Utility scripts
├── docker-compose.yml        # Docker orchestration
└── README.md                # This file
```

---

## 🔧 Development

### Backend Development

```bash
# Install dependencies
cd backend
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --port 9021
```

### Frontend Development

```bash
# Install dependencies
cd frontend
npm install

# Start development server
npm run dev
```

### Running Tests

```bash
# Backend tests (when available)
cd backend
pytest

# Frontend tests (when available)
cd frontend
npm test
```

### Database Migrations

```bash
# Create new migration
cd backend
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

---

## 🧠 How the AI Learning Engine Works

The learning engine uses **Recursive Least Squares (RLS)** adaptive filtering:

1. **Feature Extraction**: For each price tick, extracts 7 features:
   - Short-term momentum (3-tick average return)
   - Volatility (5-tick standard deviation)
   - Last return
   - 10-tick average return
   - 20-tick average return
   - Trend strength (difference between 10 and 20-tick averages)
   - Time-of-day features (sine/cosine encoding)

2. **Online Learning**: Updates model weights using RLS algorithm on each new tick

3. **Prediction**: Predicts next price return using current feature vector

4. **Decision Making**:
   - If predicted return > 0.02% → **BUY** signal
   - If predicted return < -0.02% → **SELL** signal
   - Otherwise → **HOLD**

5. **Confidence Calculation**: Confidence = min(abs(predicted_return) × 1000, 1.0)

The model adapts continuously to changing market conditions without requiring retraining.

---

## 🔐 Security Considerations

- **API Tokens**: Store `DERIV_API_TOKEN` securely in `.env` (not committed)
- **Database**: Use strong passwords for production
- **CORS**: Configure `CORS_ALLOW_ORIGINS` for production
- **Demo Mode**: System uses demo trading by default (no real money)

---

## 🐛 Troubleshooting

### Common Issues

**Database connection errors:**
- Ensure PostgreSQL container is running: `docker-compose ps`
- Check database credentials in `backend/.env`

**Redis connection errors:**
- Verify Redis container is healthy: `docker-compose logs cache`
- Check Redis host/port configuration

**WebSocket connection failures:**
- Check firewall settings for ports 9021 and 9040
- Verify CORS configuration in `backend/app/core/config.py`

**Auto-trader not executing trades:**
- Ensure learning engine has collected 20+ ticks (check logs)
- Verify `DERIV_API_TOKEN` is valid
- Check confidence threshold (default: 0.4)

---

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📧 Contact

- **Repository**: [github.com/mwangiiharun/chimaera](https://github.com/mwangiiharun/chimaera)
- **Issues**: [GitHub Issues](https://github.com/mwangiiharun/chimaera/issues)

---

## 🙏 Acknowledgments

- [Deriv](https://deriv.com) for providing the trading API
- [FastAPI](https://fastapi.tiangolo.com) for the excellent web framework
- [Next.js](https://nextjs.org) for the React framework

---

<div align="center">

**Built with ❤️ for automated trading**

</div>
