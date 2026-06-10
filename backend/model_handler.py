"""Model loading and generation for ArcChat using llama.cpp.

Runs a GGUF-quantized Phi-3 through llama-cpp-python. With a Vulkan-enabled
build of the library the model offloads to any GPU exposing Vulkan compute,
which means AMD Radeon, Intel Arc, and Nvidia cards all work from the same
codebase. Without a GPU build it falls back to CPU automatically.
"""

import logging
import os
import threading
import time
from typing import Any

logger = logging.getLogger("arcchat.model")

# Default: Microsoft's official Phi-3-mini GGUF, Q4 quant (~2.4 GB).
MODEL_REPO = os.getenv("MODEL_REPO", "microsoft/Phi-3-mini-4k-instruct-gguf")
MODEL_FILE = os.getenv("MODEL_FILE", "Phi-3-mini-4k-instruct-q4.gguf")
MODEL_PATH = os.getenv("MODEL_PATH", "").strip()  # If set, load this local file

# Display name shown in API responses
MODEL_ID = MODEL_PATH or f"{MODEL_REPO}/{MODEL_FILE}"

# auto | gpu | cpu  (gpu uses whatever GPU backend the wheel was built with)
INFERENCE_BACKEND = os.getenv("INFERENCE_BACKEND", "auto").lower()

N_CTX = int(os.getenv("N_CTX", "4096"))
N_GPU_LAYERS = int(os.getenv("N_GPU_LAYERS", "-1"))  # -1 = offload everything
N_THREADS = int(os.getenv("N_THREADS", "0")) or None  # 0 = library default
CHAT_FORMAT = os.getenv("CHAT_FORMAT", "").strip()
MAX_INPUT_TOKENS = int(os.getenv("MAX_INPUT_TOKENS", "3072"))

DEFAULT_SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "You are a helpful, concise assistant. Be direct and avoid filler.",
)


class ModelHandler:
    """Loads a GGUF model in the background and serializes generation calls."""

    def __init__(self) -> None:
        self.model: Any = None
        self.backend: str = ""
        self.device: str = ""
        self.ready: bool = False
        self.load_error: str | None = None
        self._lock = threading.Lock()

    def load(self) -> None:
        try:
            from llama_cpp import Llama, llama_supports_gpu_offload
        except ImportError as exc:
            self.load_error = (
                "llama-cpp-python is not installed. See README for install commands."
            )
            logger.error("%s (%s)", self.load_error, exc)
            return

        gpu_available = bool(llama_supports_gpu_offload())
        use_gpu = self._should_use_gpu(gpu_available)
        n_gpu_layers = N_GPU_LAYERS if use_gpu else 0

        common_kwargs: dict[str, Any] = {
            "n_ctx": N_CTX,
            "n_gpu_layers": n_gpu_layers,
            "verbose": False,
        }
        # Empty CHAT_FORMAT lets llama.cpp use the chat template embedded in
        # the GGUF metadata, which is correct for Phi-3 and most modern models.
        if CHAT_FORMAT:
            common_kwargs["chat_format"] = CHAT_FORMAT
        if N_THREADS is not None:
            common_kwargs["n_threads"] = N_THREADS

        try:
            if MODEL_PATH:
                logger.info("Loading local GGUF: %s", MODEL_PATH)
                self.model = Llama(model_path=MODEL_PATH, **common_kwargs)
            else:
                logger.info("Loading %s / %s from Hugging Face", MODEL_REPO, MODEL_FILE)
                self.model = Llama.from_pretrained(
                    repo_id=MODEL_REPO,
                    filename=MODEL_FILE,
                    **common_kwargs,
                )
        except Exception as exc:  # noqa: BLE001
            self.load_error = f"Model load failed: {exc}"
            logger.exception("Model load failed")
            return

        self.backend = "llama.cpp"
        if use_gpu and gpu_available:
            self.device = f"GPU ({n_gpu_layers if n_gpu_layers > 0 else 'all'} layers)"
        else:
            self.device = "CPU"
        self.ready = True
        logger.info("Model ready: backend=%s device=%s", self.backend, self.device)

    def _should_use_gpu(self, gpu_available: bool) -> bool:
        choice = INFERENCE_BACKEND
        if choice == "cpu":
            return False
        if choice in ("gpu", "vulkan", "cuda", "metal", "rocm", "hip"):
            if not gpu_available:
                logger.warning(
                    "GPU requested but llama-cpp-python was built without GPU "
                    "support. Falling back to CPU. See README for GPU install."
                )
                return False
            return True
        # auto
        return gpu_available

    def generate(
        self,
        messages: list[dict],
        max_new_tokens: int = 512,
        temperature: float = 0.7,
    ) -> dict:
        if not self.ready or self.model is None:
            raise RuntimeError("Model not ready")

        trimmed = self._trim_to_budget(messages)

        started = time.perf_counter()
        with self._lock:
            result = self.model.create_chat_completion(
                messages=trimmed,
                max_tokens=max_new_tokens,
                temperature=temperature,
            )

        text = result["choices"][0]["message"]["content"].strip()
        usage = result.get("usage", {}) or {}
        completion_tokens = int(usage.get("completion_tokens", 0))
        latency_ms = int((time.perf_counter() - started) * 1000)

        tok_per_sec = completion_tokens / max(latency_ms / 1000, 1e-6)
        logger.info(
            "Generated %d tokens in %dms (%.1f tok/s)",
            completion_tokens, latency_ms, tok_per_sec,
        )
        return {
            "text": text,
            "completion_tokens": completion_tokens,
            "latency_ms": latency_ms,
        }

    def _trim_to_budget(self, messages: list[dict]) -> list[dict]:
        """Drop the oldest turns when the prompt grows past the budget."""
        msgs = [dict(m) for m in messages]

        def approx_tokens() -> int:
            # Cheap heuristic: about 3 characters per token. Fine for trimming.
            return sum(len(m.get("content", "")) for m in msgs) // 3

        while len(msgs) > 2 and approx_tokens() > MAX_INPUT_TOKENS:
            drop_at = 1 if msgs[0].get("role") == "system" else 0
            del msgs[drop_at]

        if msgs and approx_tokens() > MAX_INPUT_TOKENS:
            msgs[-1]["content"] = msgs[-1]["content"][: MAX_INPUT_TOKENS * 3]

        return msgs
