"""
WebSocket utility functions for safe message sending.
Handles connection errors gracefully.
"""

from fastapi import WebSocket
from websockets.exceptions import ConnectionClosedOK, ConnectionClosedError


async def safe_send_text(ws: WebSocket, message: str) -> bool:
    """
    Safely send a text message to a WebSocket.
    
    Handles the error "Cannot call 'send' once a close message has been sent"
    and other connection-related errors gracefully.
    
    Returns:
        True if message was sent successfully, False otherwise
    """
    try:
        # Check if WebSocket is still connected (FastAPI WebSocket state)
        if hasattr(ws, 'client_state'):
            state_name = getattr(ws.client_state, 'name', None)
            if state_name == 'DISCONNECTED':
                return False
        
        await ws.send_text(message)
        return True
    except (ConnectionClosedOK, ConnectionClosedError):
        # Connection was closed normally or with error
        return False
    except RuntimeError as e:
        # Handle "Cannot call 'send' once a close message has been sent" and similar errors
        error_msg = str(e).lower()
        if 'close' in error_msg or 'send' in error_msg or 'cannot call' in error_msg:
            return False
        # Re-raise other RuntimeErrors
        raise
    except Exception:
        # Any other exception means the connection is broken
        return False

