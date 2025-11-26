from abc import ABC, abstractmethod
import logging
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)

class BaseGuard(ABC):
    name: str = "base"
    
    @abstractmethod
    async def check_prompt(self, prompt: str) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def is_flagged(self, result: Dict[str, Any]) -> bool:
        pass
    
    def get_block_reason(self, result: Dict[str, Any]) -> str:
        return f"**Request blocked by {self.name}**"
    
    @property
    def is_configured(self) -> bool:
        return True
