"""
Deriv API Client
----------------
Real WebSocket-based Deriv trading client for demo trading.

Implements:
- Secure authorization via app_id + token
- Proposal request (contract pricing)
- Buy contract execution (demo mode)
- Monitor contract until expiry
- Auto reconnect and error handling

Docs:
- https://developers.deriv.com/docs/
- https://developers.deriv.com/docs/risefall/
"""

import asyncio
import json
import os
import time
import traceback
import websockets
from loguru import logger
from typing import Any, Dict, Optional

from app.core.config import settings


class DerivClient:
    """
    Lightweight WebSocket client for Deriv demo/live trading.
    """

    def __init__(self, api_token: Optional[str] = None, app_id: Optional[str] = None):
        self.api_token = api_token or settings.DERIV_API_TOKEN
        self.app_id = app_id or settings.DERIV_APP_ID or "1089"
        self.endpoint = f"wss://ws.derivws.com/websockets/v3?app_id={self.app_id}"
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.authorized = False

    # ------------------------------
    # Internal helpers
    # ------------------------------
    async def connect(self):
        if self.ws and self.ws.open:
            return

        self.ws = await websockets.connect(self.endpoint, ping_interval=20, ping_timeout=20)

        # Authorize session
        if self.api_token:
            await self.ws.send(json.dumps({"authorize": self.api_token}))
            try:
                resp = json.loads(await asyncio.wait_for(self.ws.recv(), timeout=10.0))
            except asyncio.TimeoutError:
                raise RuntimeError("Deriv authorization timeout")
            if "error" in resp:
                raise RuntimeError(f"Authorization failed: {resp['error']}")
            self.authorized = True
        else:
            raise RuntimeError("❌ DERIV_API_TOKEN missing — cannot trade.")

    async def _send(self, payload: Dict[str, Any], timeout: float = 10.0) -> Dict[str, Any]:
        """Send request and wait for single response with timeout."""
        if not self.ws or not self.ws.open:
            await self.connect()

        await self.ws.send(json.dumps(payload))
        try:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout=timeout))
        except asyncio.TimeoutError:
            logger.error(f"🚨 Deriv API timeout after {timeout}s for payload: {payload}")
            raise RuntimeError(f"Deriv API request timed out after {timeout}s")
        if "error" in msg:
            logger.error(f"🚨 Deriv API Error: {msg['error']}")
        return msg

    async def close(self):
        if self.ws and self.ws.open:
            await self.ws.close()

    # ------------------------------
    # Core trading flow
    # ------------------------------
    async def get_proposal(
        self,
        symbol: str,
        amount: float = 10.0,
        contract_type: str = "CALL",
        duration: int = 60,
        currency: str = "USD",
    ) -> Dict[str, Any]:
        """
        Request a trading proposal (price quote).
        Returns a contract proposal_id.
        """
        await self.connect()
        payload = {
            "proposal": 1,
            "amount": amount,
            "basis": "payout",
            "contract_type": contract_type,
            "currency": currency,
            "duration": duration,
            "duration_unit": "s",
            "symbol": symbol,
        }
        resp = await self._send(payload)
        return resp

    async def buy_contract(self, proposal_id: str, price: float = 10.0) -> Dict[str, Any]:
        """Execute a buy using a proposal_id."""
        payload = {"buy": proposal_id, "price": price}
        resp = await self._send(payload)
        return resp

    async def get_open_contract(self, contract_id: str) -> Dict[str, Any]:
        """Fetch live contract status."""
        payload = {"proposal_open_contract": 1, "contract_id": contract_id}
        resp = await self._send(payload)
        return resp

    async def place_demo_trade(self, symbol: str, contract_type: str = "CALL") -> Optional[Dict[str, Any]]:
        """
        Complete one demo trade cycle:
        proposal → buy → monitor until expiry.
        
        Args:
            symbol: Trading symbol (e.g., "R_50")
            contract_type: "CALL" for BUY signals (price goes up), "PUT" for SELL signals (price goes down)
        """
        try:
            await self.connect()

            # 1️⃣ Request proposal
            prop = await self.get_proposal(symbol, contract_type=contract_type)
            proposal = prop.get("proposal")
            if not proposal:
                logger.warning(f"❌ Proposal failed: {prop}")
                return None

            proposal_id = proposal["id"]

            # 2️⃣ Buy contract
            buy_resp = await self.buy_contract(proposal_id, price=10)
            buy = buy_resp.get("buy")
            if not buy:
                logger.warning(f"Buy failed: {buy_resp}")
                return None

            contract_id = buy["contract_id"]

            # 3️⃣ Monitor contract until sold/expired (with timeout)
            max_wait_time = 300  # 5 minutes max
            start_time = time.time()
            entry_spot = float(buy.get("entry_tick", 0.0))
            
            while True:
                elapsed = time.time() - start_time
                if elapsed > max_wait_time:
                    logger.warning(f"⏱️ Contract {contract_id} monitoring timeout after {max_wait_time}s")
                    # Get final contract state even on timeout
                    poc = await self.get_open_contract(contract_id)
                    contract = poc.get("proposal_open_contract", {})
                    if contract:
                        contract["entry_tick"] = entry_spot
                    return contract
                
                poc = await self.get_open_contract(contract_id)
                contract = poc.get("proposal_open_contract", {})
                if not contract:
                    break

                if contract.get("is_expired") or contract.get("is_sold"):
                    # Add entry_tick to final contract for trade recording
                    contract["entry_tick"] = entry_spot
                    break

                await asyncio.sleep(5)

            return contract

        except Exception as e:
            logger.error(f"Trade cycle failed: {e}")
            return None

        finally:
            await self.close()