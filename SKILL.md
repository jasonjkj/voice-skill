---
name: voice
description: >-
  语音子技能。需要把话合成 mp3、或切换八声线（温柔/魅惑/清醒/冷面/热烈/俏皮/深沉/慵懒）时使用。
  入口：`voice-bff` / `python3 -m voice_skill.speak` / `scripts/enter.py`（支持 --voice-mode）。
---

# Voice · 语音子技能

把「要说什么」→「用什么声线」→「生成 mp3」。发声走 **`voice-bff`**（或本仓 `scripts/enter.py`）。

**双形态**：可 `pip install`（console `voice-bff`），也可整仓克隆进 `skills/voice/` 下载即用。

```bash
git clone git@github.com:jasonjkj/voice-skill.git skills/voice
pip install -e "skills/voice"   # openai / edge-tts；YAML 覆盖可选 PyYAML
python3 skills/voice/scripts/enter.py --text "睡吧，我在" --voice-mode 温柔 --out /tmp/out.mp3
```

配置：`voice-config.json` 为主表；本地差异复制 `config.example.yaml` → `config.override.yaml`（深合并）。`enter.py` 默认 `ZHIQIU_VOICE_ROOT`/`VOICE_HOME`=本仓。

生成后输出 mp3 路径；宿主发附件时用 `MEDIA:<path>`。

## 八声线（voice-mode）

同一角色本魂的语气变化，不是换人设。**不指定声线时默认跟随当日情绪状态**（`VOICE_MOOD_JSON` → 情绪 JSON 的 `mood_id`，见 `voice-modes.md`）。克隆主线把 `clone_styles` 文案注入 voiceclone；`mimo` / `edge` 仍吃 rate/pitch。

| 声线 | emotion_id | rate | pitch | 效果 |
|------|-----------|------|-------|------|
| 🌙 温柔 | tender | +0% | +5Hz | 软、护、轻声细语 |
| 🔥 魅惑 | teasing | +15% | +8Hz | 克制撩，七分留三分 |
| 🧠 清醒 | sharp | +0% | -15Hz | 一针见血，直接点破 |
| ❄️ 冷面 | （手动） | +20% | -20Hz | 果断、命令式、我担着 |
| ⚡ 热烈 | fierce | +20% | +5Hz | 占有欲拉满，直白不拐弯 |
| 😋 俏皮 | playful | +15% | +10Hz | 活泼爱闹，损你是闹你 |
| 🌘 深沉 | deep | -10% | -10Hz | 话少但每句有分量 |
| 😴 慵懒 | lazy | -20% | +0Hz | 拖尾带倦，你有事我第一个到 |

`❄️ 冷面` 无情绪对应，属手动专用档。

## 发声（出向）

```bash
voice-bff --text "睡吧，我在" --voice-mode 温柔 --out /tmp/zhiqiu.mp3
voice-bff --text "去做。我担着。" --voice-mode 冷面 --out /tmp/zhiqiu.mp3
voice-bff --list-voice-modes
```

主人说「读/朗诵/背诵/念 + 诗/文」→ **出音频**（`MEDIA:<path>`），不要只回文字。

### Python API

```python
from voice_skill.voice import speak

path = speak("亲亲，我在呢", mood="温柔")
path = speak("通知你一声", provider="edge")
```

- 不传 `mood`/`auto_mood` → 读 `VOICE_MOOD_JSON` 定声线
- `out` 缺省 → `VOICE_HOME/out/tts_<时间戳>.mp3`
- 全失败抛 `RuntimeError`；空文本抛 `ValueError`

## provider 主备

`active` 段人手动改（AI 不要改配置）：

```json
"active": {
  "mode": "auto",
  "primary": "mimo-clone",
  "secondary": "edge"
}
```

不指定 `--provider` 时按此回退。也可用 `providers_extra` 追加自定义引擎（见 `config.example.yaml`）。

## 声线约定

- `--voice-mode` 优先于 `--mood`；与 `--auto-mood` 同用时关掉随机
- 未指定声线 → 情绪直连；读不到 → default，不烧流程
- 声线是语气不是人设

## 文件

| 文件 | 说明 |
|------|------|
| `voice_skill/speak.py` | `voice-bff` 入口 |
| `voice_skill/voice.py` | TTS 引擎 |
| `voice_skill/voice-config.json` | 主配置 |
| `voice_skill/refs/example-reference.mp3` | 克隆基准音 |

## 依赖 / 环境

- 包：`voice-skill`（仓 `jasonjkj/voice-skill`）
- `MIMO_API_KEY`、`edge-tts`、`ffmpeg`（克隆提速）

| 变量 | 作用 |
|------|------|
| `VOICE_HOME` | 配置/数据根 |
| `VOICE_MOOD_JSON` | 当日情绪 JSON |
| `VOICE_CONFIG_PATH` | 显式配置路径 |
| `VOICE_DOTENV` | 显式 `.env`（含 `MIMO_API_KEY`） |
| `MIMO_API_KEY` | MiMo 主线 key |
