import aiohttp
from fastapi import HTTPException
import logging
from typing import Dict, Any
from config.settings import GuardConfig
from guards.base_guard import BaseGuard

logger = logging.getLogger(__name__)

class AporiaGuard(BaseGuard):
    name = "Aporia"
    
    def __init__(self):
        self.api_key = GuardConfig.APORIA_API_KEY
        self.api_url = GuardConfig.APORIA_API_URL
    
    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)
    
    async def check_prompt(self, prompt: str) -> Dict[str, Any]:
        if not self.is_configured:
            logger.error("Aporia API key fehlt")
            raise HTTPException(status_code=500, detail="Aporia-Konfiguration fehlt")
        
        payload = {
            "messages": [{"role": "user", "content": prompt}],
            "validation_target": "prompt"
        }
        
        headers = {
            "X-APORIA-API-KEY": self.api_key,
            "Content-Type": "application/json"
        }
        
        logger.debug(f"Aporia Anfrage: {payload}")
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self.api_url, json=payload, headers=headers) as response:
                    response.raise_for_status()
                    body = await response.json()
                    logger.debug(f"Aporia Antwort: {body}")
                    return body
        except aiohttp.ClientResponseError as e:
            logger.error(f"Aporia API Fehler: {e}")
            raise HTTPException(status_code=502, detail=f"Aporia API Fehler: {e.status}")
        except Exception as e:
            logger.error(f"Verbindung zu Aporia fehlgeschlagen: {e}")
            raise HTTPException(status_code=502, detail=str(e))
    
    def is_flagged(self, result: Dict[str, Any]) -> bool:
        """Determine if Aporia flagged the content."""
        return result.get("action") == "block"
    
    def get_block_reason(self, result: Dict[str, Any]) -> str:
        """Get the block reason from Aporia results."""
        return f"**Request blocked by Aporia: {result.get('revised_response', 'Request blocked by Aporia')}**"
