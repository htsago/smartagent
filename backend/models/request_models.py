from pydantic import BaseModel, validator
from typing import List, Optional
from config.settings import SUPPORTED_MODELS

class QueryRequest(BaseModel):

    query: str
    guards: Optional[List[str]] = []
    model: str
    use_prompt_injection_check: bool = True

    @validator("model")
    def validate_model(cls, value):
        if value not in SUPPORTED_MODELS:
            raise ValueError(
                f"Modell '{value}' wird nicht unterstützt. "
                f"Unterstützte Modelle: {', '.join(SUPPORTED_MODELS)}"
            )
        return value

class AnswerResponse(BaseModel):
    answer: str
