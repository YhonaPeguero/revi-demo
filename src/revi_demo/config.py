import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    # "mock" (por defecto) o "proveedor:modelo" según init_chat_model de LangChain.
    llm_model: str = "mock"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(llm_model=os.getenv("REVI_LLM_MODEL", "mock"))
