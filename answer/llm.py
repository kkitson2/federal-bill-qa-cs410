from __future__ import annotations

import json
import logging
import os
from collections.abc import Iterator

import httpx

log = logging.getLogger(__name__)

def ollama_url() -> str:
    return os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")


def answer_model() -> str:
    return os.getenv("OLLAMA_MODEL", "qwen3:8b")


def check_model() -> str:
    return os.getenv("CHECK_MODEL", "bespoke-minicheck")


def num_ctx() -> int:
    return int(os.getenv("OLLAMA_NUM_CTX", "16384"))



class LLMError(Exception):
    """Ollama could not answer; the message is shown to the person using the app."""


MAX_ANSWER_TOKENS = 1024  # the 30 saved answers are far shorter; this only stops a runaway answer
TIMEOUT = httpx.Timeout(120, connect=5)
_client = httpx.Client(timeout=TIMEOUT)


def _raise_for_error(response: httpx.Response) -> None:
    if not response.is_error:
        return

    response.read()
    try:
        message = response.json().get("error")
    except ValueError:
        message = None
    raise LLMError(f"Ollama: {message or f'HTTP {response.status_code}'}")


def generate(prompt: str, model: str, client: httpx.Client | None = None) -> str:
    client = client or _client

    try:
        response = client.post(f"{ollama_url()}/api/generate", json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0, "num_ctx": num_ctx()}
        })
        _raise_for_error(response)
        return response.json()["response"]
    except httpx.ConnectError as err:
        raise LLMError(f"Can't reach Ollama at {ollama_url()}. Is it running?") from err
    except httpx.TimeoutException as err:
        raise LLMError("Ollama took too long to respond") from err

def stream_answer(messages: list[dict], client: httpx.Client | None = None) -> Iterator[str]:
    client = client or _client
    body = {
        "model": answer_model(),
        "messages": messages,
        "stream": True,
        "think": False,
        # Temperature 0, like the checker, so the same question and evidence give the same answer.
        # At temperature 0 qwen3 can repeat one sentence without end (seen on Q25), so we add the
        # presence penalty Qwen recommends against repetition and a hard cap on answer length.
        "options": {"temperature": 0, "presence_penalty": 1.5, "num_predict": MAX_ANSWER_TOKENS,
                    "num_ctx": num_ctx()},
    }

    try:
        with client.stream("POST", f"{ollama_url()}/api/chat", json=body) as response:
            _raise_for_error(response)
            for line in response.iter_lines():
                if not line.strip():
                    continue
                chunk = json.loads(line)
                if "error" in chunk:
                    raise LLMError(f"Ollama: {chunk['error']}")
                if text := chunk["message"]["content"]:
                    yield text
                if chunk.get("done_reason") == "length":
                    log.warning("answer cut off at the %d-token limit", MAX_ANSWER_TOKENS)
    except httpx.ConnectError as err:
        raise LLMError(f"Can't reach Ollama at {ollama_url()}. Is it running?") from err
    except httpx.TimeoutException as err:
        raise LLMError("Ollama took too long to respond") from err


def model_status(model: str, client: httpx.Client | None = None) -> str:
    client = client or _client
    try:
        response = client.get(f"{ollama_url()}/api/tags")
        _raise_for_error(response)
    except (httpx.ConnectError, httpx.TimeoutException, LLMError):
        return "unreachable"

    pulled = {m["name"] for m in response.json()["models"]}
    wanted = model if ":" in model else f"{model}:latest"
    return "ok" if wanted in pulled else "not pulled"
