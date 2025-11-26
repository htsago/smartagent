"""
Lakera Guard implementation for prompt security checking.
"""
import aiohttp
from fastapi import HTTPException
import logging
from typing import Dict, Any, Optional

from config.settings import GuardConfig
from guards.base_guard import BaseGuard

logger = logging.getLogger(__name__)

class LakeraGuard(BaseGuard):
    """Implementation of the Lakera security guard."""
    name = "Lakera"
    _session: Optional[aiohttp.ClientSession] = None
    
    def __init__(self):
        self.api_key = GuardConfig.LAKERA_API_KEY
        self.project_id = GuardConfig.LAKERA_PROJECT_ID
        self.api_url = GuardConfig.LAKERA_API_URL
    
    @property
    def is_configured(self) -> bool:
        """Check if Lakera guard is properly configured."""
        return bool(self.api_key and self.project_id)
    
    async def get_session(self) -> aiohttp.ClientSession:
        """Get or create an HTTP session for API calls."""
        if LakeraGuard._session is None or LakeraGuard._session.closed:
            LakeraGuard._session = aiohttp.ClientSession(
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                connector=aiohttp.TCPConnector(ssl=True, force_close=True),
            )
        return LakeraGuard._session
    
    async def check_prompt(self, prompt: str) -> Dict[str, Any]:
        """Check a prompt using Lakera Guard API."""
        if not self.is_configured:
            raise HTTPException(status_code=500, detail="Lakera-Konfiguration fehlt")
        
        payload = {
            "project_id": self.project_id,
            "messages": [{"role": "user", "content": prompt}]
        }
        
        session = await self.get_session()
        try:
            async with session.post(self.api_url, json=payload) as response:
                response.raise_for_status()
                return await response.json()
        except aiohttp.ClientResponseError as e:
            logger.error(f"Lakera API error: {e}")
            raise HTTPException(status_code=502, detail=f"Lakera API Fehler: {e.status}")
        except Exception as e:
            logger.error(f"Lakera error: {e}")
            raise HTTPException(status_code=502, detail=str(e))
    
    def is_flagged(self, result: Dict[str, Any]) -> bool:
        """Determine if Lakera flagged the content."""
        return result.get("flagged", False)
    
    @classmethod
    async def close_session(cls):
        """Close the shared session when app shuts down."""
        if cls._session and not cls._session.closed:
            await cls._session.close()
