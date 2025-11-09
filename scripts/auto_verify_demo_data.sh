#!/usr/bin/env bash
# =========================================================
# 🧠 CHIMAERA AUTO-VERIFY DEMO DATA
# Auto-detects running Postgres container (if Docker available),
# waits for readiness, verifies seeded data, and reports completeness.
# Works both inside and outside containers.
# =========================================================

set -e

# --- Expected dataset targets ---
EXPECTED_STRATEGIES=4
EXPECTED_BACKTESTS=4
EXPECTED_RUNS=4
EXPECTED_RISKS=3
MIN_TRADES=80

DB_USER="${POSTGRES_USER:-chimaera}"
DB_NAME="${POSTGRES_DB:-chimaera}"
DB_HOST="${POSTGRES_HOST:-db}"
DB_PORT="${POSTGRES_PORT:-5432}"
PGPASSWORD="${POSTGRES_PASSWORD:-chimaera_pw}"

# --- Colors ---
GREEN="\033[1;32m"
YELLOW="\033[1;33m"
RED="\033[1;31m"
RESET="\033[0m"

echo -e "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "🧩 ${GREEN}CHIMAERA AUTO DATABASE VERIFICATION${RESET}"
echo -e "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# --- Helper: verify data using psql directly ---
verify_via_psql() {
  echo -e "\n🔍 Checking demo dataset integrity via direct connection..."
  RESULTS=$(psql "host=$DB_HOST user=$DB_USER dbname=$DB_NAME port=$DB_PORT password=$PGPASSWORD" -t -A <<'SQL'
SELECT
  (SELECT COUNT(*) FROM strategies) AS strategies,
  (SELECT COUNT(*) FROM backtests) AS backtests,
  (SELECT COUNT(*) FROM trades) AS trades,
  (SELECT COUNT(*) FROM runs) AS runs,
  (SELECT COUNT(*) FROM risk_policies) AS risks;
SQL
  )

  IFS='|' read -r STRATS BTESTS TRADES RUNS RISKS <<<"$RESULTS"

  echo -e "\n📊 Current dataset:"
  printf "   • Strategies:      %s\n" "$STRATS"
  printf "   • Backtests:       %s\n" "$BTESTS"
  printf "   • Trades:          %s\n" "$TRADES"
  printf "   • Runs:            %s\n" "$RUNS"
  printf "   • Risk Policies:   %s\n" "$RISKS"

  check_results "$STRATS" "$BTESTS" "$TRADES" "$RUNS" "$RISKS"
}

# --- Helper: check results ---
check_results() {
  local STRATS=$1 BTESTS=$2 TRADES=$3 RUNS=$4 RISKS=$5
  local MISSING=false

  if (( STRATS < EXPECTED_STRATEGIES )); then echo -e "${YELLOW}⚠️  Missing strategies ($STRATS/$EXPECTED_STRATEGIES)${RESET}"; MISSING=true; fi
  if (( BTESTS < EXPECTED_BACKTESTS )); then echo -e "${YELLOW}⚠️  Missing backtests ($BTESTS/$EXPECTED_BACKTESTS)${RESET}"; MISSING=true; fi
  if (( TRADES < MIN_TRADES )); then echo -e "${YELLOW}⚠️  Few trades ($TRADES/${MIN_TRADES}+ expected)${RESET}"; MISSING=true; fi
  if (( RUNS < EXPECTED_RUNS )); then echo -e "${YELLOW}⚠️  Missing runs ($RUNS/$EXPECTED_RUNS)${RESET}"; MISSING=true; fi
  if (( RISKS < EXPECTED_RISKS )); then echo -e "${YELLOW}⚠️  Missing risk policies ($RISKS/$EXPECTED_RISKS)${RESET}"; MISSING=true; fi

  if [ "$MISSING" = true ]; then
    echo -e "\n${RED}❌ Incomplete demo dataset detected.${RESET}"
    echo -e "💡 To reseed, run:\n"
    echo -e "   ${YELLOW}docker compose exec api alembic upgrade head${RESET}"
    echo -e "\nThen rerun:\n"
    echo -e "   ${YELLOW}./scripts/auto_verify_demo_data.sh${RESET}\n"
  else
    echo -e "\n${GREEN}✅ All expected demo data is present!${RESET}"
    echo -e "🎉 Chimaera AI Trader demo environment is fully initialized.\n"
  fi
}

# --- If Docker CLI exists, use container inspection ---
if command -v docker &>/dev/null; then
  echo -e "\n🔎 Detecting Postgres container..."
  DB_SERVICE=$(docker compose ps --services 2>/dev/null | grep -E 'db|postgres' | head -n 1 || true)

  if [ -z "$DB_SERVICE" ]; then
    echo -e "${RED}❌ Could not detect Postgres service in docker-compose.yml${RESET}"
    echo -e "💡 Make sure your DB service name includes 'db' or 'postgres'."
    echo -e "🧩 Falling back to direct psql connection..."
    verify_via_psql
    exit 0
  fi

  echo -e "✅ Detected service: ${GREEN}${DB_SERVICE}${RESET}"

  # Wait until ready
  echo -e "\n⏳ Waiting for Postgres to accept connections..."
  until docker compose exec -T "$DB_SERVICE" pg_isready -U "$DB_USER" >/dev/null 2>&1; do
    printf '.'
    sleep 1
  done
  echo -e "\n✅ ${GREEN}Database is online!${RESET}"

  # Query data
  echo -e "\n🔍 Checking demo dataset integrity..."
  RESULTS=$(docker compose exec -T "$DB_SERVICE" psql -U "$DB_USER" -d "$DB_NAME" -t -A <<'SQL'
SELECT
  (SELECT COUNT(*) FROM strategies) AS strategies,
  (SELECT COUNT(*) FROM backtests) AS backtests,
  (SELECT COUNT(*) FROM trades) AS trades,
  (SELECT COUNT(*) FROM runs) AS runs,
  (SELECT COUNT(*) FROM risk_policies) AS risks;
SQL
  )

  IFS='|' read -r STRATS BTESTS TRADES RUNS RISKS <<<"$RESULTS"

  echo -e "\n📊 Current dataset:"
  printf "   • Strategies:      %s\n" "$STRATS"
  printf "   • Backtests:       %s\n" "$BTESTS"
  printf "   • Trades:          %s\n" "$TRADES"
  printf "   • Runs:            %s\n" "$RUNS"
  printf "   • Risk Policies:   %s\n" "$RISKS"

  check_results "$STRATS" "$BTESTS" "$TRADES" "$RUNS" "$RISKS"
else
  echo -e "${YELLOW}⚙️  Docker not found — connecting directly via env vars.${RESET}"
  verify_via_psql
fi