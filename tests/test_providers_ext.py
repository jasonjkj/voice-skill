#!/usr/bin/env python3
"""通用 provider：fallback 列表、providers_extra、http / module 调度（离线）。"""
from __future__ import annotations

import io
import json
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import voice_skill.providers as prov
import voice_skill.providers.http_generic as http_generic
import voice_skill.voice as voice_mod


class TestEffectiveProviders(unittest.TestCase):
    def test_extra_appends_and_merges_by_name(self):
        cfg = {
            "providers": [
                {"name": "mimo-clone", "priority": 0, "desc": "克隆"},
            ],
            "providers_extra": [
                {"name": "volc", "type": "http", "desc": "火山", "priority": 9},
                {"name": "mimo-clone", "desc": "克隆·覆盖"},
            ],
        }
        got = prov.effective_providers(cfg)
        self.assertEqual([p["name"] for p in got], ["mimo-clone", "volc"])
        self.assertEqual(got[0]["desc"], "克隆·覆盖")
        self.assertEqual(got[0]["priority"], 0)
        self.assertEqual(got[1]["type"], "http")


class TestProviderOrderFallback(unittest.TestCase):
    def test_fallback_list_used_instead_of_secondary(self):
        cfg = {
            "active": {
                "mode": "auto",
                "primary": "mimo-clone",
                "secondary": "mimo",
                "fallback": ["volc", "edge"],
            }
        }
        self.assertEqual(
            voice_mod._provider_order(cfg, None),
            ["mimo-clone", "volc", "edge", None],
        )

    def test_fallback_dedupes_primary(self):
        cfg = {"active": {"mode": "auto", "primary": "a", "fallback": ["a", "b"]}}
        self.assertEqual(voice_mod._provider_order(cfg, None), ["a", "b", None])


class TestHttpGeneric(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.out = Path(self._td.name) / "o.mp3"

    def tearDown(self):
        self._td.cleanup()

    def test_missing_env_key_fails(self):
        spec = {"env_key": "NO_SUCH_TTS_KEY_XYZ", "http": {"url": "https://example.com/t"}}
        with mock.patch.dict("os.environ", {}, clear=False):
            # 确保不存在
            import os

            os.environ.pop("NO_SUCH_TTS_KEY_XYZ", None)
            self.assertFalse(http_generic.synthesize("hi", self.out, spec=spec))

    def test_binary_response_writes_file(self):
        spec = {
            "http": {
                "url": "https://example.com/tts",
                "headers": {"Authorization": "Bearer ${FAKE_TTS_TOKEN}"},
                "body": {"text": "{text}", "voice": "{voice}"},
                "response": "binary",
            }
        }
        captured = {}

        class _Resp:
            headers = {"Content-Type": "audio/mpeg"}

            def read(self):
                return b"ID3FAKE"

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_urlopen(req, timeout=60):
            captured["url"] = req.full_url
            captured["body"] = req.data
            captured["auth"] = req.headers.get("Authorization")
            return _Resp()

        with mock.patch.dict("os.environ", {"FAKE_TTS_TOKEN": "tok-1"}), \
                mock.patch.object(http_generic.urllib.request, "urlopen", fake_urlopen):
            ok = http_generic.synthesize(
                "你好", self.out, spec=spec, role_entry={"voice": "v1"}
            )
        self.assertTrue(ok)
        self.assertEqual(self.out.read_bytes(), b"ID3FAKE")
        self.assertEqual(captured["auth"], "Bearer tok-1")
        body = json.loads(captured["body"].decode("utf-8"))
        self.assertEqual(body, {"text": "你好", "voice": "v1"})

    def test_base64_json_path(self):
        import base64

        audio = b"MP3DATA"
        payload = json.dumps({"data": {"audio": base64.b64encode(audio).decode()}}).encode()

        class _Resp:
            headers = {"Content-Type": "application/json"}

            def read(self):
                return payload

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        spec = {
            "http": {
                "url": "https://example.com/tts",
                "response": "base64",
                "response_json_path": "data.audio",
            }
        }
        with mock.patch.object(http_generic.urllib.request, "urlopen", lambda *a, **k: _Resp()):
            ok = http_generic.synthesize("x", self.out, spec=spec)
        self.assertTrue(ok)
        self.assertEqual(self.out.read_bytes(), audio)


class TestCustomDispatch(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self.out = self.tmp / "out.mp3"

    def tearDown(self):
        self._td.cleanup()

    def test_module_provider_via_speak(self):
        calls = []

        def synthesize(text, out, **kwargs):
            calls.append((text, str(out), kwargs.get("spec", {}).get("name")))
            Path(out).write_bytes(b"OK")
            return True

        fake = types.ModuleType("voice_skill._test_fake_tts")
        fake.synthesize = synthesize

        cfg = {
            "active": {"mode": "primary", "primary": "fake-tts"},
            "providers": [],
            "providers_extra": [
                {
                    "name": "fake-tts",
                    "type": "module",
                    "module": "voice_skill._test_fake_tts",
                    "entry": "synthesize",
                    "desc": "单测假引擎",
                    "priority": 99,
                }
            ],
            "roles": {"default": {}},
            "moods": {"default": {"rate": "+0%", "pitch": "+0Hz"}},
            "voice_modes": {},
        }
        with mock.patch.dict("sys.modules", {"voice_skill._test_fake_tts": fake}), \
                mock.patch.object(voice_mod, "load_config", return_value=cfg):
            path = voice_mod.speak("测", provider="fake-tts", out=self.out)
        self.assertEqual(path, str(self.out))
        self.assertEqual(calls[0][0], "测")
        self.assertEqual(calls[0][2], "fake-tts")
        self.assertEqual(self.out.read_bytes(), b"OK")

    def test_list_providers_includes_extra(self):
        cfg = {
            "active": {"mode": "auto", "primary": "mimo-clone", "fallback": ["volc"]},
            "providers": [
                {"name": "mimo-clone", "priority": 0, "desc": "克隆"},
            ],
            "providers_extra": [
                {"name": "volc", "priority": 5, "desc": "火山", "type": "http"},
            ],
            "roles": {"default": {"voice_primary": {}, "voice_secondary": {}}},
        }
        buf = io.StringIO()
        import contextlib

        with contextlib.redirect_stdout(buf):
            voice_mod.list_providers(cfg)
        out = buf.getvalue()
        self.assertIn("volc", out)
        self.assertIn("✅", next(ln for ln in out.splitlines() if "mimo-clone" in ln))
        self.assertIn("⚠", next(ln for ln in out.splitlines() if "] volc " in ln))


if __name__ == "__main__":
    unittest.main()
