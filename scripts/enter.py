#!/usr/bin/env python3
"""Skill 统一入口 → speak（与 realphoto/roundtable 的 enter 命名对齐）。

用法:
  python3 scripts/enter.py --text "睡吧，我在" --voice-mode 温柔 --out /tmp/out.mp3
  python3 scripts/enter.py --list-voice-modes
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

os.environ.setdefault("VOICE_SKILL_ROOT", str(_ROOT))
os.environ.setdefault("VOICE_SKILL_ROOT", str(_ROOT))  # 旧名兼容
# 单独跑：数据默认落 Skill 根（仍可用 VOICE_HOME 挪开）
os.environ.setdefault("VOICE_HOME", str(_ROOT))


def main() -> int:
    from voice_skill.speak import main as speak_main
    return speak_main()


if __name__ == "__main__":
    sys.exit(main())
