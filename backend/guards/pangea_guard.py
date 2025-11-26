"""
Pangea Guard implementation for prompt security checking.
"""
import ssl
import aiohttp
import asyncio
from fastapi import HTTPException
import logging
from typing import Dict, Any, Optional

from config.settings import GuardConfig
from guards.base_guard import BaseGuard

logger = logging.getLogger(__name__)

class PangeaGuard(BaseGuard):
    """Implementation of the Pangea security guard."""
    name = "Pangea"
    _session: Optional[aiohttp.ClientSession] = None
    
    def __init__(self):
        self.api_key = GuardConfig.PANGEA_API_KEY
        self.api_url = GuardConfig.PANGEA_API_URL
        self.max_retries = GuardConfig.PANGEA_MAX_RETRIES
        self.backoff = GuardConfig.PANGEA_BACKOFF
        self.timeout = GuardConfig.PANGEA_TIMEOUT
        self.required = GuardConfig.PANGEA_REQUIRED
        self.relax_ssl = GuardConfig.PANGEA_RELAX_SSL
    
    @property
    def is_configured(self) -> bool:
        """Check if Pangea guard is properly configured."""
        return bool(self.api_key)
    
    async def get_session(self) -> aiohttp.ClientSession:
        """Get or create an HTTP session for API calls."""
        if PangeaGuard._session is None or PangeaGuard._session.closed:
            ssl_context = ssl.create_default_context()
            if self.relax_ssl:
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
                
            PangeaGuard._session = aiohttp.ClientSession(
                connector=aiohttp.TCPConnector(ssl=ssl_context, force_close=True),
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
            )
        return PangeaGuard._session
    
    async def check_prompt(self, prompt: str) -> Dict[str, Any]:
        """Check a prompt using Pangea API with retries."""
        if not self.is_configured:
            raise HTTPException(status_code=500, detail="Pangea-Konfiguration fehlt")
        
        payload = {"messages": [{"role": "user", "content": prompt}]}
        session = await self.get_session()
        attempt = 1
        
        while attempt <= self.max_retries:
            try:
                async with session.post(
                    self.api_url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.timeout),
                ) as response:
                    response.raise_for_status()
                    return await response.json()
            except aiohttp.ClientResponseError as e:
                if attempt == self.max_retries and self.required:
                    raise HTTPException(status_code=502, detail=f"Pangea API Fehler: {e.status}")
            except aiohttp.ClientSSLError as e:
                if attempt == self.max_retries and self.required:
                    raise HTTPException(status_code=502, detail=f"Pangea SSL Fehler: {e}")
            except aiohttp.ClientConnectionError as e:
                if attempt == self.max_retries and self.required:
                    raise HTTPException(status_code=502, detail=f"Pangea Verbindungsfehler: {e}")
            except Exception as e:
                if attempt == self.max_retries and self.required:
                    raise HTTPException(status_code=502, detail=f"Pangea Verbindungsfehler: {e}")
                    
            if attempt == self.max_retries and not self.required:
                return {"result": {"detected": False}}
                
            attempt += 1
            await asyncio.sleep(self.backoff * (2 ** (attempt - 1)))
            
        if self.required:
            raise HTTPException(status_code=502, detail="Pangea API nach maximalen Versuchen fehlgeschlagen")
            
        return {"result": {"detected": False}}
    
    def is_flagged(self, result: Dict[str, Any]) -> bool:
        """Determine if Pangea flagged the content."""
        return result.get("result", {}).get("detected", False)
    
    def get_block_reason(self, result: Dict[str, Any]) -> str:
        """Get the block reason from Pangea results."""
        classifications = result.get("result", {}).get("classifications", [])
        reason = (
            classifications[0].get("description", "malicious prompt")
            if classifications else
            f"malicious prompt (confidence: {result.get('result', {}).get('confidence', 0)})"
        )
        return f"**Request blocked by Pangea: {reason}**"
    
    @classmethod
    async def close_session(cls):
        """Close the shared session when app shuts down."""
        if cls._session and not cls._session.closed:
            await cls._session.close()
