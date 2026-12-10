"""模型调用：五个角色配置 + OpenAI 兼容客户端 + embedding + JSON 解析。

环境变量（见 .env）
--------------------
LLM_BASE_URL / LLM_API_KEY        推理主力
EMBED_BASE_URL / EMBED_API_KEY    向量嵌入
FAST_BASE_URL / FAST_API_KEY      快速档
MODEL_REASON / MODEL_EXTRACT / MODEL_VISION / MODEL_FAST / EMBED_MODEL / EMBED_DIM
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any

import httpx

TIMEOUT = httpx.Timeout(60.0, connect=10.0)


@dataclass(frozen=True)
class ModelConfig:
    base_url: str
    api_key: str
    model: str


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def roles() -> dict[str, ModelConfig]:
    """把环境变量映射成五个角色。缺 Key 时抛 RuntimeError，便于启动自检。"""
    llm = ModelConfig(_env("LLM_BASE_URL"), _env("LLM_API_KEY"), _env("MODEL_REASON"))
    fast = ModelConfig(_env("FAST_BASE_URL"), _env("FAST_API_KEY"), _env("MODEL_FAST"))
    embed = ModelConfig(_env("EMBED_BASE_URL"), _env("EMBED_API_KEY"), _env("EMBED_MODEL"))
    for name, cfg in {"llm": llm, "fast": fast, "embed": embed}.items():
        if not cfg.base_url or not cfg.api_key:
            raise RuntimeError(f"缺少 {name} 的 BASE_URL / API_KEY，请检查 .env")
    return {
        "reason": llm,
        "extract": ModelConfig(llm.base_url, llm.api_key, _env("MODEL_EXTRACT") or llm.model),
        "vision": ModelConfig(llm.base_url, llm.api_key, _env("MODEL_VISION") or llm.model),
        "fast": fast,
        "embed": embed,
    }


def chat(messages: list[dict[str, Any]], *, role: str = "reason",
         temperature: float = 0.3, max_tokens: int = 2048) -> str:
    cfg = roles()[role]
    resp = httpx.post(
        f"{cfg.base_url.rstrip('/')}/chat/completions",
        headers={"Authorization": f"Bearer {cfg.api_key}"},
        json={"model": cfg.model, "messages": messages, "temperature": temperature,
              "max_tokens": max_tokens},
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def embed(texts: list[str]) -> list[list[float]]:
    cfg = roles()["embed"]
    resp = httpx.post(
        f"{cfg.base_url.rstrip('/')}/embeddings",
        headers={"Authorization": f"Bearer {cfg.api_key}"},
        json={"model": cfg.model, "input": texts},
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    return [item["embedding"] for item in resp.json()["data"]]


def parse_json(text: str) -> Any:
    """模型偶尔会包 ```json 围栏，这里做一次宽容解析。"""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def check() -> dict[str, str]:
    """启动自检：返回每个角色的连通性状态。"""
    out: dict[str, str] = {}
    for name, cfg in roles().items():
        try:
            if name == "embed":
                embed(["ping"])
            else:
                chat([{"role": "user", "content": "ping"}], role=name)
            out[name] = "ok"
        except Exception as exc:  # noqa: BLE001 - 自检需要拿到所有失败原因
            out[name] = f"error: {exc}"
    return out
