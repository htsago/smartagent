from guards.base_guard import BaseGuard
from nemoguardrails import LLMRails, RailsConfig
import os

class NemoGuard(BaseGuard):
    def __init__(self):
        self.config_path = os.getenv("NEMO_CONFIG_PATH", "guards/config")
        self.rails = None
        self._is_configured = False
        self.name = "nemo"

        try:
            config = RailsConfig.from_path(self.config_path)
            self.rails = LLMRails(config)
            self._is_configured = True
        except Exception as e:
            self._is_configured = False

    @property
    def is_configured(self) -> bool:
        return self._is_configured

    async def check_prompt(self, text: str) -> str:
        """Run prompt through guardrails. Return raw response."""
        result = await self.rails.generate_async([{"role": "user", "content": text}])
        return result[0]["content"] if isinstance(result, list) else result

    def is_flagged(self, result: str) -> bool:
        return result.strip().lower() == "i'm sorry, i can't respond to that."

    def get_block_reason(self, result: str) -> str:
        if result.strip().lower() == "i'm sorry, i can't respond to that.":
            return "**Request blocked by NeMo Guardrails**"
        return "I'm sorry, I can't respond to that."

    @classmethod
    async def close_session(cls):
        pass
