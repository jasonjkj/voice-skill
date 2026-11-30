"""通用 HTTP TTS：按配置 POST/请求，把音频字节写入 out。

配置片段（挂在 providers / providers_extra 条目上）::

    type: http
    env_key: VOLC_TTS_TOKEN          # 可选；缺 key 时直接失败
    http:
      url: https://example.com/tts
      method: POST                   # 缺省 POST
      timeout: 60
      headers:
        Authorization: "Bearer ${VOLC_TTS_TOKEN}"
        Content-Type: application/json
      body:                          # JSON；字符串值支持 {text}/{voice}/{speed}
        text: "{text}"
        voice: "{voice}"
      response: binary               # binary | base64
      response_json_path: data.audio # response=base64 时从 JSON 取字段
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)")


def _expand_env(value: str) -> str:
    def repl(m: re.Match[str]) -> str:
        key = m.group(1) or m.group(2)
        return os.environ.get(key, "")

    return _ENV_PATTERN.sub(repl, value)


def _expand_obj(obj: Any, mapping: dict[str, str]) -> Any:
    if isinstance(obj, str):
        out = _expand_env(obj)
        for k, v in mapping.items():
            out = out.replace("{" + k + "}", v)
        return out
    if isinstance(obj, list):
        return [_expand_obj(x, mapping) for x in obj]
    if isinstance(obj, dict):
        return {k: _expand_obj(v, mapping) for k, v in obj.items()}
    return obj


def _dig(data: Any, path: str) -> Any:
    cur = data
    for part in (path or "").split("."):
        if not part:
            continue
        if isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
    return cur


def synthesize(
    text: str,
    out: Path,
    *,
    spec: dict,
    role_entry: dict | None = None,
    **_: Any,
) -> bool:
    """按 spec['http'] 调通用 HTTP TTS，成功写入 out 返回 True。"""
    http = spec.get("http") or {}
    url = (http.get("url") or "").strip()
    if not url:
        print("http TTS: 缺 http.url", file=sys.stderr)
        return False

    env_key = spec.get("env_key")
    if env_key and not os.environ.get(env_key):
        # 未设或显式置空 → 跳过（与 MIMO 缺 key 口径一致）
        print(f"http TTS: 缺少 {env_key} 环境变量", file=sys.stderr)
        return False

    role_entry = role_entry or {}
    mapping = {
        "text": text,
        "voice": str(role_entry.get("voice") or http.get("voice") or ""),
        "speed": str(role_entry.get("speed") or http.get("speed") or "1.0"),
    }

    method = (http.get("method") or "POST").upper()
    timeout = float(http.get("timeout") or 60)
    headers = _expand_obj(http.get("headers") or {}, mapping)
    if not isinstance(headers, dict):
        headers = {}
    headers = {str(k): str(v) for k, v in headers.items()}

    body_obj = _expand_obj(http.get("body") if "body" in http else {"text": "{text}"}, mapping)
    data: bytes | None = None
    if method in ("POST", "PUT", "PATCH"):
        data = json.dumps(body_obj, ensure_ascii=False).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            content_type = (resp.headers.get("Content-Type") or "").lower()
    except urllib.error.HTTPError as e:
        detail = e.read()[:300] if hasattr(e, "read") else b""
        print(f"http TTS ❌ HTTP {e.code}: {detail!r}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"http TTS ❌: {e}", file=sys.stderr)
        return False

    mode = (http.get("response") or "binary").lower()
    try:
        if mode == "base64":
            path = http.get("response_json_path") or ""
            payload = json.loads(raw.decode("utf-8"))
            node = _dig(payload, path) if path else payload
            if not isinstance(node, str) or not node:
                print("http TTS: base64 字段为空", file=sys.stderr)
                return False
            audio = base64.b64decode(node)
        elif mode == "binary" or "audio" in content_type or "octet-stream" in content_type:
            audio = raw
        else:
            # JSON 却声明 binary：尝试当 raw 音频；失败则报错
            audio = raw
        if not audio:
            print("http TTS: 空音频", file=sys.stderr)
            return False
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(audio)
    except Exception as e:
        print(f"http TTS 写盘失败: {e}", file=sys.stderr)
        return False

    print(f"http TTS ✅: {out}", file=sys.stderr)
    return True
