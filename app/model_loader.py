import threading
from typing import Iterator
from llama_cpp import Llama
from app.config import settings


class ModelManager:
    """Thread-safe singleton manager for the local GGUF model."""

    _instance: "ModelManager | None" = None
    _lock = threading.Lock()
    _llm: Llama | None = None

    def __new__(cls) -> "ModelManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def load(self) -> Llama:
        if self._llm is None:
            with self._lock:
                if self._llm is None:
                    if not settings.model_path.exists():
                        raise FileNotFoundError(
                            f"GGUF model binary missing at {settings.model_path.resolve()}"
                        )
                    print(f"Loading GGUF model from {settings.model_path} (threads={settings.n_threads})...")
                    self._llm = Llama(
                        model_path=str(settings.model_path),
                        n_ctx=settings.n_ctx,
                        n_threads=settings.n_threads,
                        n_batch=settings.n_batch,
                        n_gpu_layers=settings.n_gpu_layers,
                        verbose=False,
                    )
                    print("GGUF model loaded successfully.")
        return self._llm

    @property
    def is_loaded(self) -> bool:
        return self._llm is not None

    def _build_messages(self, code: str) -> list[dict[str, str]]:
        return [
            {
                "role": "system",
                "content": "You are a concise, expert code reviewer. Identify bugs, edge cases, and improvements.",
            },
            {
                "role": "user",
                "content": f"Review this Python code for bugs and optimization:\n```python\n{code}\n```",
            },
        ]

    def generate_review(self, code: str) -> str:
        llm = self.load()
        output = llm.create_chat_completion(
            messages=self._build_messages(code),
            max_tokens=settings.max_tokens,
            temperature=settings.temperature,
            top_p=settings.top_p,
            stream=False,
        )
        return output["choices"][0]["message"]["content"].strip()

    def stream_review(self, code: str) -> Iterator[str]:
        llm = self.load()
        stream = llm.create_chat_completion(
            messages=self._build_messages(code),
            max_tokens=settings.max_tokens,
            temperature=settings.temperature,
            top_p=settings.top_p,
            stream=True,
        )
        for chunk in stream:
            delta = chunk["choices"][0]["delta"]
            if "content" in delta:
                yield delta["content"]


model_manager = ModelManager()