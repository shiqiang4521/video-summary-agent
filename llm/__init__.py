import os
from .base import BaseLLM
from .openai_compat import OpenAICompatibleLLM


def get_llm() -> BaseLLM:
    provider = os.getenv("LLM_PROVIDER", "deepseek")
    if provider in ("deepseek", "openai"):
        return OpenAICompatibleLLM(
            api_key=os.getenv(f"{provider.upper()}_API_KEY"),
            base_url=os.getenv(f"{provider.upper()}_BASE_URL"),
            model=os.getenv(f"{provider.upper()}_MODEL", "deepseek-v4-flash"),
        )
    raise ValueError(f"Unknown LLM provider: {provider}")
