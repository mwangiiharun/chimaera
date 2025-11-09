#!/bin/bash
cd "$(dirname "$0")"

echo "=== Adding all files ==="
/usr/bin/git add .

echo "=== Checking what will be committed ==="
/usr/bin/git status --short | head -20

echo ""
echo "=== Committing with detailed message ==="
/usr/bin/git commit -m "Initial commit: Chimaera AI Trader v6.2.0

- Complete AI-powered trading platform with RLS learning engine
- Real-time market data streaming via Deriv WebSocket API
- Automated trade execution based on ML predictions
- Full-stack application: FastAPI backend + Next.js frontend
- PostgreSQL database with Alembic migrations
- Redis for caching and real-time signal broadcasting
- Comprehensive risk management and position sizing
- Backtesting and strategy management
- Real-time dashboard with WebSocket updates
- System health monitoring and metrics collection
- Production-ready Docker setup
- Comprehensive .gitignore for clean code-only commits
- Full project documentation in README.md

Features:
- Adaptive RLS learning algorithm for signal generation
- Multi-symbol support with live tick streaming
- Confidence-based trade execution (40% threshold)
- Complete trade history and performance tracking
- WebSocket-based real-time updates
- Market sentiment aggregation
- Risk controls (drawdown limits, daily loss limits)
- Graceful error handling and connection management
- Optimized for performance with async/await throughout
- Fixed blocking operations and WebSocket timeouts
- Memory leak prevention with task tracking
- Safe WebSocket message sending utilities"

echo ""
echo "=== Pushing to remote ==="
/usr/bin/git branch -M main 2>/dev/null || true
/usr/bin/git push -u origin main 2>&1 || /usr/bin/git push -u origin master 2>&1

echo ""
echo "=== Done ==="

