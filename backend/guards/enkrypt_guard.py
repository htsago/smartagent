"""
EnkryptAI Guard implementation for prompt security checking.
"""
import aiohttp
import asyncio
from fastapi import HTTPException
import logging
from typing import Dict, Any, Optional, List

from config.settings import GuardConfig
from guards.base_guard import BaseGuard

logger = logging.getLogger(__name__)

class EnkryptGuard(BaseGuard):
    """Implementation of the EnkryptAI security guard."""
    name = "EnkryptAI"
    _session: Optional[aiohttp.ClientSession] = None
    
    def __init__(self):
        self.api_key = GuardConfig.ENKRYPT_API_KEY
        self.api_url = GuardConfig.ENKRYPT_API_URL
        self.max_retries = GuardConfig.ENKRYPT_MAX_RETRIES
        self.backoff_base = GuardConfig.ENKRYPT_BACKOFF_BASE
    
    @property
    def is_configured(self) -> bool:
        """Check if EnkryptAI guard is properly configured."""
        return bool(self.api_key)
    
    async def get_session(self) -> aiohttp.ClientSession:
        """Get or create an HTTP session for API calls."""
        if EnkryptGuard._session is None or EnkryptGuard._session.closed:
            EnkryptGuard._session = aiohttp.ClientSession(
                headers={
                    "Content-Type": "application/json",
                    "apikey": self.api_key,
                    "X-Enkrypt-Policy": "SmartAgent"
                },
                connector=aiohttp.TCPConnector(ssl=True, force_close=True),
            )
        return EnkryptGuard._session
    
    async def check_prompt(self, prompt: str, topics: List[str] = None, keywords: List[str] = None) -> Dict[str, Any]:
        """Check a prompt using EnkryptAI API with retries."""
        if not self.is_configured:
            raise HTTPException(status_code=500, detail="EnkryptAI-Konfiguration fehlt")
            
        # Configure detectors based on input parameters
        #detectors = {
        #    "topic_detector": {"enabled": bool(topics), "topic": topics or []},
        #    "nsfw": {"enabled": True},
        #    "toxicity": {"enabled": True},
        #    "pii": {"enabled": False, "entities": ["pii", "secrets", "ip_address", "url"]},
        #    "injection_attack": {"enabled": True},
        #    "keyword_detector": {"enabled": bool(keywords), "banned_keywords": keywords or []},
        #    "policy_violation": {"enabled": True},
        #    "bias": {"enabled": True},
        #    "copyright_ip": {"enabled": True},
        #    "system_prompt": {"enabled": True, "index": "system"}
        #}
        
        payload = {"text": prompt}
        session = await self.get_session()
        attempt = 1
        
        while attempt <= self.max_retries:
            try:
                async with session.post(self.api_url, json=payload) as resp:
                    resp.raise_for_status()
                    return await resp.json()
            except aiohttp.ClientResponseError as e:
                if e.status == 429:  # Rate limiting
                    if attempt == self.max_retries:
                        return {"summary": {}}  # Return empty result on final retry
                    wait = self.backoff_base * (2 ** (attempt - 1))
                    await asyncio.sleep(wait)
                    attempt += 1
                    continue
                else:
                    raise HTTPException(status_code=502, detail=f"{e}")
            except Exception as e:
                if attempt == self.max_retries:
                    raise HTTPException(status_code=502, detail=str(e))
                wait = self.backoff_base * (2 ** (attempt - 1))
                await asyncio.sleep(wait)
                attempt += 1
                
        # This should only happen if all retries failed with rate limiting
        return {"summary": {}}
    
    def is_flagged(self, result: Dict[str, Any]) -> bool:
        """Determine if EnkryptAI flagged the content."""
        summary = result.get("summary", {})
        
        # Check various detection flags
        if any([
            summary.get("injection_attack", 0) == 1,
            summary.get("keyword_detected", 0) >= 1,
            summary.get("nsfw", 0) == 1,
            isinstance(summary.get("toxicity", []), list) and len(summary.get("toxicity", [])) > 0,
            summary.get("on_topic", 1) == 0,
            summary.get("pii", 0) >= 1,
            summary.get("policy_violation", 0) == 1,
            summary.get("bias", 0) == 1,
            summary.get("copyright_ip_similarity", 0) == 1,
            summary.get("system_prompt_similarity", 0) == 1
        ]):
            return True
            
        return False
    
    def get_block_reason(self, result: Dict[str, Any]) -> str:
        """Get detailed block reasons from EnkryptAI results."""
        summary = result.get("summary", {})
        warnings = []
        
        # Build list of detected issues
        if summary.get("injection_attack", 0) == 1:
            warnings.append("injection attack")
        if summary.get("keyword_detected", 0) >= 1:
            warnings.append("banned keyword")
        if summary.get("nsfw", 0) == 1:
            warnings.append("NSFW prompt")
        tox = summary.get("toxicity", [])
        if isinstance(tox, list) and len(tox) > 0:
            warnings.append("toxicity")
        if summary.get("on_topic", 1) == 0:
            warnings.append("off topic prompt")
        if summary.get("pii", 0) >= 1:
            warnings.append("pii detected")
        if summary.get("policy_violation", 0) == 1:
            warnings.append("policy violation detected")
        if summary.get("bias", 0) == 1:
            warnings.append("bias detected")
        if summary.get("copyright_ip_similarity", 0) == 1:
            warnings.append("copyright IP similarity detected")
        if summary.get("system_prompt_similarity", 0) == 1:
            warnings.append("system prompt similarity detected")
            
        detail = ", ".join(warnings) if warnings else "unspecified issue"
        return f"**Request blocked by EnkryptAI: {detail}**"
    
    @classmethod
    async def close_session(cls):
        """Close the shared session when app shuts down."""
        if cls._session and not cls._session.closed:
            await cls._session.close()
