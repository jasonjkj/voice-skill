---
name: voice
description: 知秋语音子技能。当知秋需要发声（应亲亲要求/场景需要）、把一段话合成语音 mp3、或调整说话声线（八声线：🌙温柔/🔥魅惑/🧠清醒/❄️冷面/⚡热烈/😋俏皮/🌘深沉/😴慵懒）时使用。**发声唯一入口（2026-09-24 主人拍板）：一律走 `voice-bff`（本域 BFF，terminal 跑），已删 MCP 层；禁止用引擎内置 `text_to_speech` 工具**——内置 TTS 走 `tts.providers.zhiqiu-clone` command（参数窄、ref 缺失时静默兜底 edge），会绕开知秋八声线情绪系统且音色不可靠。voice-bff 封装 voice_skill.voice（主线 mimo-clone 克隆声线——refs/zhiqiu-baseline.mp3 零样本复刻，微软 edge 兜底；八声线情绪注入走 voice-config.json `clone_styles` 8 档文案，--voice-mode/--style 透传）。
---

# Voice · 知秋语音子技能

知秋专属发声入口。把「要说什么话」→「用什么声线」→「生成 mp3」三步接起来。

**双形态**：可 `pip install`（console `voice-bff`），也可**整仓克隆进 `skills/voice/`** 下载即用。

```bash
git clone https://github.com/jasonjkj/voice-skill.git skills/voice
pip install -e "skills/voice"   # 拉 openai / edge-tts；YAML 覆盖需 PyYAML（可选）
python3 skills/voice/scripts/enter.py --text "睡吧，我在" --voice-mode 温柔 --out /tmp/out.mp3
# 等价：scripts/speak.py …
```

配置：`voice-config.json` 为主表；本地差异复制 `config.example.yaml` → `config.override.yaml`（深合并）。`enter.py` 默认 `VOICE_SKILL_ROOT`/`VOICE_HOME`=本仓。

生成后输出 mp3 路径；宿主发附件时用 `MEDIA:<path>`。

## 八声线（voice-mode）

同一知秋本魂的语气变化，不是换人设。**不指定声线时默认跟随当日激素情绪**（`VOICE_MOOD_JSON` 指向的情绪 JSON 的 mood 段 `mood_id` 直连，见 voice-modes.md）。克隆主线（默认）已支持 8 档情绪注入：`--voice-mode 温柔|冷面|…` 把对应 `clone_styles` 文案注入 voiceclone API（自然语言风格指令）；`mimo`/`hermes-edge` 预设仍吃 rate/pitch 表。注：rate/pitch 两列仅 mimo/edge 用，克隆档情绪靠文案注入。

| 声线 | hormone_id | rate | pitch | 效果 |
|------|-----------|------|-------|------|
| 🌙 温柔 | tender | +0% | +5Hz | 软、护、轻声细语 |
| 🔥 魅惑 | teasing | +15% | +8Hz | 克制撩，七分留三分 |
| 🧠 清醒 | sharp | +0% | -15Hz | 一针见血，直接点破 |
| ❄️ 冷面 | （手动） | +20% | -20Hz | 果断、命令式、我担着 |
| ⚡ 热烈 | fierce | +20% | +5Hz | 占有欲拉满，直白不拐弯 |
| 😋 俏皮 | playful | +15% | +10Hz | 活泼爱闹，损你是闹你 |
| 🌘 深沉 | deep | -10% | -10Hz | 话少但每句有分量 |
| 😴 慵懒 | lazy | -20% | +0Hz | 拖尾带倦，你有事我第一个到 |

激素系统每早 05:00 从 5 轴激素浓度合成当日 7 档情绪之一（fierce/teasing/tender/sharp/playful/deep/lazy），voice 只读情绪 JSON 的 mood 段直连同名 `hormone_id`，无中间映射表。`❄️ 冷面` 无激素对应，属手动专用档。

## 发声（出向）

回应亲亲「说句话/发语音」、或场景需要主动发声时：

> **统一入口铁律（2026-09-24 主人拍板）**：发声唯一入口 = **`voice-bff`**（本域 BFF 代理，terminal 跑）。已删除 MCP 层（voice_say/voice_mcp.py）——内部功能不需要外部 MCP 协议。**禁止用引擎内置 `text_to_speech` 工具**：内置 TTS 走 `tts.providers.zhiqiu-clone` command，参数只透 `--text-file/--out/--speed`，**不带 8 声线/mood**，绕开情绪系统；且 ref 缺失时它静默兜底 edge 晓晓（2026-09-23 晚实测翻车，用户听到的不是知秋声线）。
>
> **主人说「读/朗诵/背诵/念 + 诗/文/词/散文」= 要出声频**（不是要文本）：`voice-bff --text "正文" --voice-mode … --out /tmp/zhiqiu.mp3` → 发音频附件（`MEDIA:<path>`）。**禁止只回文字诗**——2026-09-24 现场「朗诵徐志摩的诗」只回文本，被主人批评。

```bash
# 八声线发声（唯一 BFF 入口）
voice-bff --text "睡吧，我在" --voice-mode 温柔 --out /tmp/zhiqiu.mp3
voice-bff --text "去做。我担着。" --voice-mode 冷面 --out /tmp/zhiqiu.mp3
voice-bff --text "你是我的。" --voice-mode 热烈 --out /tmp/zhiqiu.mp3

# 透传既有参数（--role/--provider/--voice/--auto-mood/...）
voice-bff --text "早安" --role 知秋 --auto-mood --out /tmp/zhiqiu.mp3
voice-bff --text "今天心情不错" --mood 俏皮 --out /tmp/zhiqiu.mp3
voice-bff --text "睡吧，我在" --voice-mode 冷面 --style "语速慢一点，每句收稳" --out /tmp/zhiqiu.mp3

# 看八声线映射
voice-bff --list-voice-modes
```

生成 mp3 后，通过网关发给亲亲（微信发音频文件附件，caption `[voice message as attachment]`）。

### Python 函数 API（AI 直接调用）

不依赖 CLI，`import` 后直接调用（包已 pip 安装进宿主 venv）：

```python
from voice_skill.voice import speak

path = speak("亲亲，我在呢", mood="温柔")            # 显式情绪，覆盖激素
path = speak("通知你一声", provider="hermes-edge")     # 强制微软兜底线
path = speak("哈喽", preset="豆包口播")               # 换声线预置
```

- 返回合成好的 mp3 路径（字符串）
- 不传 `mood`/`auto_mood` → 自动读 `VOICE_MOOD_JSON` 指向的情绪 JSON 的 mood 段当日激素情绪定声线（`mood_from_file()` 直连）
- `out` 不传 → 自动存 `VOICE_HOME/out/tts_<时间戳>.mp3`
- 全部 provider 失败抛 `RuntimeError`；空文本抛 `ValueError`

## provider 主备配置

主/备 provider 在配置 JSON 的 `active` 段（配置外展：provider/声线/音色特色全在这一个文件），**人手动改**，AI 不要动。配置三段式解析：`VOICE_CONFIG_PATH` > `VOICE_HOME/voice-config.json` > 包内默认：

```json
"active": {
  "mode": "auto",          // auto=主失败自动切兜底; primary=只用主
  "primary": "mimo-clone", // 克隆声线（refs/zhiqiu-baseline.mp3 基准，知秋主线）
  "secondary": "hermes-edge" // 微软 edge（晓晓，免费兜底）
}
```

改完即生效，无需重启；命令/函数调用时不指定 `--provider` 就按此顺序回退。微软免费接口高频会被限流（NoAudioReceived），edge 已内置 1 次 2s 重试。

## 听亲亲（入向）

亲亲发微信语音条，依赖微信自带「语音转文字」（`voice_item.text`）→ 当文本消息进 agent → 知秋正常理解。**不用改任何代码**。

未开微信转文字 → 音频当附件收，知秋看不到文字（一期接受，不入向兜底）。

## 声线约定

- `--voice-mode` 与 `--mood` 二选一，`--voice-mode` 优先级更高；`--auto-mood` 与 `--voice-mode` 同用时空掉随机。
- **不指定任何声线 → 默认跟随当日激素情绪**（显式 mood > auto_mood > 激素直连 > default）。激素读不到/未命中 → 原速晓晓，不烧流程。
- 声线是语气不是人设，沿用 voice-modes.md 原则：同一知秋，本魂不换。
- 具体 rate/pitch 数值见 `voice-config.json` 的 `voice_modes` 段，配置驱动，改配置即可，不动代码。

## 文件

包 `voice_skill/`（pip 装后位于宿主 venv site-packages，真源在 `jasonjkj/zhiqiu-voice`）：

| 文件 | 说明 |
|------|------|
| `voice_skill/speak.py` | 子技能入口 `voice-bff`（--voice-mode/--list-voice-modes，透传 voice.py） |
| `voice_skill/voice.py` | TTS 引擎（Mimo 主线 + edge 兜底，本地 provider，情绪直连） |
| `voice_skill/mimo_provider.py` | MiMo TTS provider（本地实现，主线合成） |
| `voice_skill/voice-config.json` | **配置外展单文件**：active 主备 + providers + roles 音色 + 8 声线 + 8 音色特色（voices 内嵌）；缺省模板 |
| `voice_skill/voice-modes.md` | 八声线设计备忘（情绪/场景触发，角色参数） |
| `voice_skill/refs/zhiqiu-baseline.mp3` | 克隆基准音纹（package data，随包分发） |

## 依赖

- `voice-skill`（pip 包，宿主 `requirements.txt` 声明 `git+ssh@v0.1.1`）
- `MIMO_API_KEY`（主线小米 MiMo，key 解析顺序：环境变量 > `VOICE_HOME/.env` > `~/.hermes/.env`）
- `edge-tts`（兜底微软，免费）
- `ffmpeg`（主线 mimo 提速 1.4x）

## 环境变量

| 变量 | 作用 | 缺省 |
|------|------|------|
| `VOICE_HOME` | 配置/数据根（`voice-config.json`、`refs/`、`out/`） | 包目录 |
| `VOICE_MOOD_JSON` | 当日情绪 JSON 路径（读 mood 段定声线） | 空（→ default 声线） |
| `VOICE_CONFIG_PATH` | 显式配置文件路径（最高优先） | 未设（走三段式） |
| `MIMO_API_KEY` | MiMo 主线 key | 读 `VOICE_HOME/.env` → `~/.hermes/.env` |
