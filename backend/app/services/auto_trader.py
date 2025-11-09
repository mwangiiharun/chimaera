"""
Auto Trader
-----------
Continuously evaluates AI-generated trade signals and executes
simulated (demo) trades on Deriv via the real WebSocket API.

Each trade is stored in PostgreSQL with its confidence score,
PnL (if available), and timestamp metadata.

Docs:
- https://developers.deriv.com/docs/risefall/
"""

import asyncio
import traceback
from datetime import datetime
from loguru import logger

from app.integrations.deriv_api import DerivClient
from app.integrations.deriv_ws import stream_ticks
from app.services.learning_engine import recommend
from app.core.config import settings
from app.models.trade import Trade
from app.services.db import SessionLocal
from app.dependencies import redis_dep

# --- Global runtime state -----------------------------------------
_running: bool = False
symbol_task_map: dict[str, asyncio.Task] = {}


# --- Core trading loop --------------------------------------------
async def run(symbol: str):
    """
    Main trading loop — polls AI signal engine every few seconds,
    executes trades, logs them, and records results in the DB.
    
    Ensures learning engine has enough data before trading.
    """
    global _running
    if _running:
        return

    _running = True
    logger.info(f"Auto-Trader started for {symbol}")

    # Ensure tick stream is running for this symbol so learning engine gets data
    await stream_ticks([symbol])
    logger.info(f"Ensured tick stream is running for {symbol}")

    client = DerivClient(api_token=settings.DERIV_API_TOKEN)
    
    # Wait for learning engine to warm up (need at least 20 ticks)
    warmup_attempts = 0
    while warmup_attempts < 60:  # Wait up to 5 minutes for data
        signal = recommend(symbol)
        details = signal.get("details", {})
        ticks = details.get("ticks", 0)
        reason = details.get("reason", "")
        
        if ticks >= 20 and reason != "cold_start":
            logger.info(f"Learning engine ready: {ticks} ticks collected")
            break
        
        if warmup_attempts % 12 == 0:  # Log every minute
            logger.info(f"Waiting for learning engine data... ({ticks} ticks, reason: {reason})")
        
        await asyncio.sleep(5)
        warmup_attempts += 1
    
    if warmup_attempts >= 60:
        logger.warning("Learning engine did not collect enough data, trading may be limited")

    while _running:
        try:
            signal = recommend(symbol)
            action = signal.get("action")
            conf = signal.get("confidence", 0.0)
            details = signal.get("details", {})
            
            # Check if we have valid data
            if details.get("reason") == "cold_start" or details.get("reason") == "no_data":
                await asyncio.sleep(15)
                continue

            # Lower confidence threshold to allow more trading (0.4 = 40% confidence)
            # This ensures trades happen based on learning engine signals
            if action in ("BUY", "SELL") and conf >= 0.4:
                logger.info(f"Trading signal: {action} @ {conf*100:.1f}% confidence for {symbol}")
                
                # Map learning engine action to Deriv contract type
                # BUY signal → CALL contract (betting price goes up)
                # SELL signal → PUT contract (betting price goes down)
                contract_type = "CALL" if action == "BUY" else "PUT"
                
                result = await client.place_demo_trade(symbol, contract_type=contract_type)
                if result:
                    # Extract data from Deriv contract response
                    # Deriv API contract fields: buy_price, sell_price, profit, entry_tick, exit_tick, bid_price, ask_price, payout
                    buy_price = float(result.get("buy_price", result.get("purchase_price", 0.0)))
                    sell_price = float(result.get("sell_price", result.get("bid_price", 0.0)))
                    profit = float(result.get("profit", result.get("profit_loss", 0.0)))
                    entry_spot = float(result.get("entry_tick", result.get("entry_spot", 0.0)))
                    exit_spot = float(result.get("exit_tick", result.get("exit_spot", entry_spot)))
                    payout = float(result.get("payout", 0.0))
                    
                    # Use entry_spot/exit_spot as prices if available, otherwise use buy/sell prices
                    entry_price = entry_spot if entry_spot > 0 else buy_price
                    exit_price = exit_spot if exit_spot > 0 else sell_price
                    
                    # If we don't have entry_price, use current spot or bid/ask
                    if entry_price <= 0:
                        entry_price = float(result.get("current_spot", result.get("ask_price", 100.0)))
                    if exit_price <= 0:
                        exit_price = float(result.get("current_spot", result.get("bid_price", entry_price)))
                    
                    # Calculate profit percentage from profit and buy_price
                    if buy_price > 0:
                        profit_percent = (profit / buy_price) * 100
                    elif payout > 0 and buy_price > 0:
                        profit_percent = ((payout - buy_price) / buy_price) * 100
                    else:
                        # Fallback: calculate from price difference
                        if entry_price > 0 and exit_price > 0:
                            if action == "BUY":
                                profit_percent = ((exit_price - entry_price) / entry_price) * 100
                            else:  # SELL
                                profit_percent = ((entry_price - exit_price) / entry_price) * 100
                        else:
                            profit_percent = 0.0
                    
                    logger.info(f"Trade executed: {action} {symbol}, PnL: {profit:.2f}, Entry: {entry_price:.2f}, Exit: {exit_price:.2f}")

                    # Persist trade in DB (run in thread pool to avoid blocking event loop)
                    def _save_trade():
                        with SessionLocal() as db:
                            trade = Trade(
                                symbol=symbol,
                                side=action,
                                entry_price=entry_price,
                                exit_price=exit_price if exit_price > 0 else None,
                                profit_percent=profit_percent if profit_percent != 0.0 else None,
                                confidence=conf,
                                is_demo=True,
                                opened_at=datetime.utcnow(),
                            )
                            db.add(trade)
                            db.commit()
                            return trade.id
                    
                    try:
                        await asyncio.to_thread(_save_trade)
                        logger.info(f"Trade saved to database")
                    except Exception as db_err:
                        logger.error(f"Failed to save trade to DB: {db_err}")
                else:
                    logger.warning(f"Trade execution failed for {symbol}")

            await asyncio.sleep(15)

        except asyncio.CancelledError:
            break

        except Exception as e:
            logger.warning(f"Auto-Trader error: {e}")
            await asyncio.sleep(10)


# --- Stop control --------------------------------------------------
async def stop():
    """Stops all auto-trader instances cleanly."""
    global _running
    if not _running:
        return
    _running = False


# --- Redis state sync ----------------------------------------------
async def resume_if_enabled():
    """
    Checks Redis state; resumes Auto-Trader if enabled=true.
    """
    try:
        redis = await redis_dep()
        raw = await redis.get("chimaera:autotrader:state")
        if raw and '"enabled": true' in raw:
            asyncio.create_task(run(settings.DERIV_SYMBOL))
    except Exception as e:
        logger.warning(f"Could not restore auto-trader state: {e}")