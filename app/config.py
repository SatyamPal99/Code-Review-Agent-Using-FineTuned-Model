from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_path: Path = Path("./model_weights/qwen2.5-coder-7b-q4_k_m.gguf")
    n_ctx: int = 2048
    n_threads: int = 4
    n_batch: int = 512
    n_gpu_layers: int = 0
    max_tokens: int = 512
    temperature: float = 0.2
    top_p: float = 0.9

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()