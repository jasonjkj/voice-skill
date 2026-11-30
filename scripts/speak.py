#!/usr/bin/env python3
"""Skill 入口：克隆本仓后可直接跑，无需先 pip install（仍需依赖 openai/edge-tts）。

用法:
  python3 scripts/speak.py --text "睡吧，我在" --voice-mode 温柔 --out /tmp/out.mp3
  python3 scripts/speak.py --list-voice-modes
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def main() -> int:
    from voice_skill.speak import main as speak_main
    return speak_main()


if __name__ == "__main__":
    sys.exit(main())
