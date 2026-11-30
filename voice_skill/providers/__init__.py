"""TTS provider 注册与解析（预制内置 + 配置扩展）。"""
from __future__ import annotations

from .http_generic import synthesize as http_synthesize

BUILTIN_NAMES = frozenset({"mimo-clone", "mimo", "edge"})

__all__ = ["BUILTIN_NAMES", "http_synthesize", "effective_providers", "provider_spec"]


def effective_providers(cfg: dict) -> list[dict]:
    """合并 providers + providers_extra（同名深合并，extra 覆盖；新名追加）。"""
    merged: dict[str, dict] = {}
    order: list[str] = []
    for p in list(cfg.get("providers") or []) + list(cfg.get("providers_extra") or []):
        if not isinstance(p, dict):
            continue
        name = p.get("name")
        if not name:
            continue
        if name in merged:
            # 延迟 import 避免循环：深合并由调用方 voice._deep_merge 注入亦可；此处浅层覆盖够用
            base = dict(merged[name])
            for k, v in p.items():
                if k in base and isinstance(base[k], dict) and isinstance(v, dict):
                    nested = dict(base[k])
                    nested.update(v)
                    base[k] = nested
                else:
                    base[k] = v
            merged[name] = base
        else:
            merged[name] = dict(p)
            order.append(name)
    return [merged[n] for n in order]


def provider_spec(cfg: dict, name: str) -> dict | None:
    for p in effective_providers(cfg):
        if p.get("name") == name:
            return p
    return None
