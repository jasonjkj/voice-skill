# voice-skill（语音合成子技能）

> 私有 pip 包 **`voice-skill`**（真源仓库 `jasonjkj/voice-skill`）。八声线 TTS：MiMo-V2.5 克隆主线 + 微软 edge 兜底。
> 宿主 `hermes-config` 经 `requirements.txt` 以 **git tag 锁版本**消费本包。
> 本文件是自包含参考——一个没读过源码的模型照此即可完成 **用法 / 宿主接线 / 同步**。

---

## 1. 定位

- 语音合成子技能（TTS）：把「要说什么」→「用什么声线」→「生成 mp3」三步接起来。
- **八声线**（`voice-mode`）：🌙温柔 / 🔥魅惑 / 🧠清醒 / ❄️冷面 / ⚡热烈 / 😋俏皮 / 🌘深沉 / 😴慵懒——
  是**同一角色本魂的语气变化，不是换人设**。不指定声线时默认跟随当日情绪状态。
- provider 预制三档（`voice-config.json` `providers`）+ 可配置扩展（`providers_extra`）：
  - **`mimo-clone`（主线）**：小米 MiMo-V2.5-TTS-VoiceClone，`refs/example-reference.mp3` 零样本复刻声线；
    情绪不走 rate/pitch，而是把 `clone_styles` 文案注入 voiceclone 的 user message。
  - **`edge`（兜底）**：微软 edge-tts（`zh-CN-XiaoxiaoNeural`，免费）；高频限流内置 1 次 2s 重试。
  - **`mimo`（备用）**：小米 MiMo-TTS voicedesign 定制声线，走 `voices` 预置；默认不在回退链。
  - **自定义**：`config.yaml` 的 `providers_extra`（`type: http` 或 `module`），样例见 `config.example.yaml`。
- 主/备顺序由 `active` 段配置驱动（`auto` = 主失败自动切兜底，`primary` = 只用主；可选 `fallback` 列表）。
- `refs/example-reference.mp3`：克隆主线参考音（徐志摩《再别康桥》全文，温柔声线，约 63 秒），可直接试听。

## 2. 安装 / 宿主消费

**可独立使用，不依赖宿主。** 本仓 `pip install -e .` 后，用 `VOICE_DOTENV` 指任意含 `MIMO_API_KEY` 的 `.env` 即可发声。

**宿主消费**（`hermes-config` 生产路径）：`requirements.txt` 锁 git tag——

```
voice-skill @ git+ssh://git@github.com/jasonjkj/voice-skill.git@v0.3.0
```

宿主 venv 内安装：

```bash
pip install -r requirements.txt
```

**本地开发 / 独立跑**（本仓克隆）：

```bash
pip install -e .
VOICE_DOTENV=/path/to/.env python3 -m voice_skill.voice \
  --text "睡吧，我在" --provider mimo-clone --out /tmp/x.mp3
# 或：python3 scripts/enter.py --text "…" --voice-mode 温柔 --out /tmp/x.mp3
```

安装后提供 console 脚本 **`voice-bff`**（= `voice_skill.speak:main`）。
未 `pip install` 时，用模块等价入口 `python -m voice_skill.speak` / `python -m voice_skill.voice`。

## 3. 用法 / CLI

console 脚本 `voice-bff`（等价 `python -m voice_skill.speak`）：

```bash
# 八声线发声（BFF 主入口）
VOICE_HOME=~/.hermes/voice voice-bff --text "睡吧，我在" --voice-mode 温柔 --out /tmp/zhiqiu.mp3
VOICE_HOME=~/.hermes/voice voice-bff --text "去做。我担着。" --voice-mode 冷面 --out /tmp/zhiqiu.mp3
VOICE_HOME=~/.hermes/voice voice-bff --list-voice-modes        # 打印 8 行八声线

# 模块等价入口（未 pip install 时）
VOICE_HOME=~/.hermes/voice python3 -m voice_skill.speak --text "你是我的。" --voice-mode 热烈 --out /tmp/zhiqiu.mp3
```

引擎直入口 `python -m voice_skill.voice`（TTS 引擎本体；`--list-*` 为纯配置离线命令）：

```bash
python3 -m voice_skill.voice --list-providers         # provider 主备
python3 -m voice_skill.voice --list-presets           # voicedesign 音色预置
python3 -m voice_skill.voice --list-moods             # 情绪 rate/pitch 表
python3 -m voice_skill.voice --list-styles            # 克隆 8 档风格文案
python3 -m voice_skill.voice --text "你好" --provider edge --out /tmp/o.mp3
```

参数（`voice_skill.speak` 额外支持 `--voice-mode` / `--list-voice-modes`；其余原样透传 `voice_skill.voice`）：

| 参数 | 说明 |
|------|------|
| `--text` / `--text-file` | 待合成文本，二者必须给其一 |
| `--out` | 输出 mp3 路径；缺省 `VOICE_HOME/out/tts_<时间戳>.mp3` |
| `--voice-mode` | 八声线（与 `--mood` 二选一，**`--voice-mode` 优先**） |
| `--mood` | 显式情绪（`voice-config.json` `moods` 键，如 `温柔`） |
| `--auto-mood` | 随机情绪（按时间段加权） |
| `--style` | 克隆声线自由风格补充文本（与 8 档 mood 叠加注入） |
| `--role` / `--provider` / `--preset` / `--voice` / `--speed` | 角色 / provider / voicedesign 预置 / edge 音色 / 语速 |
| `--list-voice-modes` / `--list-providers` / `--list-presets` / `--list-moods` / `--list-styles` | 离线列表命令 |

## 4. API / 模块参考

Python 直接调用（包已装入宿主 venv）：

```python
from voice_skill.voice import speak

path = speak("亲亲，我在呢", mood="温柔")            # 显式情绪，覆盖情绪
path = speak("通知你一声", provider="edge")   # 强制微软兜底线
path = speak("哈喽", preset="口播女声")             # 换声线预置（mimo）
```

`voice_skill.voice` 公开函数（签名）：

| 函数 | 签名 | 说明 |
|------|------|------|
| `speak` | `speak(text, *, role="default", provider=None, preset=None, voice=None, mood=None, auto_mood=False, style=None, speed=1.0, out=None) -> str` | 合成语音，返回 mp3 路径；全失败抛 `RuntimeError`，空文本抛 `ValueError` |
| `load_config` | `load_config() -> dict` | 读配置（三段式，每次重解析 env） |
| `mood_from_file` | `mood_from_file(path=None) -> dict \| None` | 读情绪 JSON 的 `mood` 段；缺失/损坏 → `None`（安全退化） |
| `voice_mode_for_emotion` | `voice_mode_for_emotion(cfg, hormone_state) -> tuple[str, dict] \| None` | 情绪 `mood_id` 直连声线档；无命中 → `None` |
| `build_clone_style` | `build_clone_style(cfg, mood_name, style_text="") -> str` | 拼克隆风格指令；无命中且无自由文本 → `""` |
| `mimo_clone_tts` | `mimo_clone_tts(text, ref, out, style="") -> bool` | MiMo-V2.5-VoiceClone 合成（wav→ffmpeg 转 mp3） |
| `mimo_tts` | `mimo_tts(text, preset, out, mood=None, cfg=None) -> bool` | MiMo voicedesign 定制声线 |
| `edge_tts` | `edge_tts(text, out, rate="+0%", pitch="+0Hz", voice="zh-CN-XiaoxiaoNeural") -> bool` | 微软 edge 免费兜底 |
| `default_out_path` | `default_out_path() -> Path` | 默认落盘路径（`VOICE_CACHE` > `VOICE_HOME/out`） |
| `resolve_voice` | `resolve_voice(cfg, role, explicit) -> str` | edge 音色解析（显式 > `role_voices` > 默认晓晓） |
| `_provider_order` | `_provider_order(cfg, explicit) -> list[str \| None]` | provider 尝试顺序（内部） |

`voice_skill.speak`：`main() -> int`（CLI 入口），`resolve_voice_mode(cfg, name) -> str | None`，
`list_voice_modes(cfg) -> None`。

`speak()` 行为约定：

- 返回合成好的 mp3 路径（`str`）。
- 不传 `mood`/`auto_mood` → 自动读 `VOICE_MOOD_JSON` 指向的情绪 JSON 的 `mood` 段定声线。
- `out` 不传 → 自动存 `VOICE_HOME/out/tts_<时间戳>.mp3`。
- 全部 provider 失败抛 `RuntimeError`；空文本抛 `ValueError`。

### voice-config.json schema

**配置外展单文件**（解析三段式：`VOICE_CONFIG_PATH` > `VOICE_HOME/voice-config.json` > 包内默认）。字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `default_role` | str | 默认角色名（`角色`） |
| `active` | obj | `{mode, primary, secondary?}`；可选 `fallback: [provider…]`（有则取代 secondary） |
| `providers` | list | 预制：每项 `{name, priority, status, type, desc, env_key?}` |
| `providers_extra` | list | 可选追加；同名深合并。`type: http` 或 `python`/`module`+`module`/`entry` |
| `roles` | obj | 每角色 `{voice_primary, voice_secondary}` 条目（`provider`/`ref`/`voice`/`rate`/`pitch`/`speed`/`label`） |
| `moods` | obj | 每情绪 `{rate, pitch, label}`（mimo/edge 预设用） |
| `mood_pool` | list[str] | `--auto-mood` 随机池（值须是 `moods` 键） |
| `voice_modes` | obj | 八声线：每档 `{mood, label, desc, rate, pitch, emotion_id?}` |
| `clone_styles` | obj | 八声线克隆风格文案（注入 voiceclone user message） |
| `voices` | obj | voicedesign 音色预置：`{id, mode, label, voice_desc, style, notes}` |
| `role_voices` | obj | 角色 → edge 音色映射 |
| `retry` | obj | `{max_attempts, delay_seconds}` |

**八声线规范名**（`voice_modes` 的键，也是 `--voice-mode` 取值）：

```
温柔 / 魅惑 / 清醒 / 冷面 / 热烈 / 俏皮 / 深沉 / 慵懒
```

七档与情绪 `emotion_id` **同名直连**（无映射表）：`温柔→tender`、`魅惑→teasing`、`清醒→sharp`、
`热烈→fierce`、`俏皮→playful`、`深沉→deep`、`慵懒→lazy`；`冷面` **无 `emotion_id`**，是情绪 7 档外的手动专用档。

## 5. 宿主接线

- **pin 行**：宿主 `hermes-config/requirements.txt` →
  `voice-skill @ git+ssh://git@github.com/jasonjkj/voice-skill.git@v0.3.0`。
- **env roots**（宿主 wrapper/systemd 注入）：
  - `VOICE_HOME=~/.hermes/voice`——配置/数据根（`voice-config.json` + `refs/` + `out/`）。
  - `VOICE_MOOD_JSON=~/.hermes/quemistress/hormone/data/emotion-state.json`——情绪情绪源。
- **宿主薄壳**：`hermes-config/skills/voice/SKILL.md`——触发判据 + `voice-bff` 入口 + env 指路；
  完整说明（八声线表、provider 配置、文件清单）以**包内 `SKILL.md`** 为准。
- **网关调用**：网关按 `config.yaml` 的 TTS command 走宿主 venv 的 `python -m voice_skill.voice …`
  （或 console `voice-bff`）；引擎从 venv/`sys.path` 加载 `voice_skill`，数据根由 `VOICE_HOME` 指定。
- **禁止**用引擎内置 `text_to_speech` 工具发声——参数窄、无八声线/mood、ref 缺失时静默兜底 edge，绕开情绪系统。

## 6. 同步 / 版本

宿主按 **git tag 锁版本**，改本仓不会自动进宿主。契约 / 入口 / 数据结构变更必须 **bump version + 打新 tag**：

1. 改 `pyproject.toml` 的 `version`；
2. 提交（`main`）；
3. `git tag vX.Y.Z` 并推送 tag；
4. 通知宿主更新 `requirements.txt` 的 tag 引用，WSL 侧 `pip install -r requirements.txt` 重装。

**只需 bump 的变更范围**：console 入口（`voice-bff`）、模块入口、`speak()`/CLI 参数与返回契约、
`voice-config.json` 结构、`refs/` 约定、输出落盘契约。**只改文档/注释、不动契约的提交可不必 bump**。

**WSL 落盘要点**（详见 `AGENTS.md` §五）：私有远端只推 `jasonjkj/voice-skill`；
`.env`、密钥、真实 ref 音频**永不入库**。

## 7. env 变量表

| 变量 | 作用 | 缺省 |
|------|------|------|
| `VOICE_HOME` | 配置/数据根（`voice-config.json`、`refs/`、`out/`） | 包目录 |
| `VOICE_MOOD_JSON` | 当日情绪 JSON 路径（读 `mood` 段定声线） | 空（→ `default` 声线） |
| `VOICE_CONFIG_PATH` | 显式配置文件路径（最高优先） | 未设（三段式：`VOICE_HOME` → 包内默认） |
| `VOICE_CACHE` | 输出目录覆盖 | `VOICE_HOME/out/` |
| `VOICE_DOTENV` | 显式指定 MIMO key 的 `.env` 文件（最高优先） | 未设（走下方候选链） |
| `MIMO_API_KEY` | MiMo 主线 key；**显式置空 = 强制禁用**（跳过所有 `.env`） | 环境变量 → `VOICE_HOME/.env` → 包目录向上 3 层 → `~/.hermes/.env` → `~/.config/voice-skill/.env` |

## 8. 测试

```bash
python3 -m pytest tests/ -q
```

- **离线单测（unit）**：mock `openai` + 假 `ffmpeg`，**不触网**。覆盖克隆成功链、
  provider 回退顺序、配置三段式、`voice-config.json` schema、公开 API 签名、八声线映射。
- **离线 e2e**：子进程真实 CLI（`HOME` 指向 tmp、`/tmp` 隔离，不碰 `~/.hermes`）。覆盖
  `--list-*` 纯配置命令、配置三段式优先级、缺 key fail-fast、fake provider 成功链。
- **网络门控 e2e**：真合成（`mimo-clone`/`mimo`/`edge`，需 `MIMO_API_KEY` + 网络）
  默认 `skipif` 跳过；启用需 `MIMO_API_KEY=<key> VOICE_E2E_NETWORK=1`。
- **期望**：全绿（`passed`，网络门控真合成项为 `skipped`）。提交前必跑，见 `AGENTS.md`。

## 9. 边界 / 已知缺口

- **edge 兜底触发条件**：`active.mode="auto"` 时主 provider（`mimo-clone`）失败即切 `edge`，
  **任一**条件触发：`refs/` 参考音频缺失；`MIMO_API_KEY` 缺失；ref 超 7.5MB；`openai` 未安装；
  voiceclone API 异常；ffmpeg 转码失败。`mode="primary"` 时只用主，**不回退**。
- **`mimo` 备用**：仅显式 `--provider mimo` 或 `active.primary=mimo` 时用，默认不在回退链。
- **真合成未纳入硬门槛**：无 key / 不触网时三类真合成不跑，由 mock（成功链）/ 离线降级路径替代验证。
- **长文分段合成**：单次 voiceclone 偶发在 ~60s 音频处提前收尾（2026-11-26《再别康桥》现场，
  最后 6 句丢失）。正文超过 120 字时自动按标点分段合成，再用 ffmpeg concat 拼接后统一转码；
  任一段 `finish_reason=length` 直接判失败走兜底，半截音频不会落盘。
- **edge 限流**：微软免费接口高频 `NoAudioReceived`，内置 1 次 2s 重试；仍失败则本次合成失败。
- **入向（听）不覆盖**：亲亲微信语音条依赖微信自带语音转文字，本包只做出向（合成）。
- **版本与 tag**：doc/test 变更不 bump；契约变更必须 bump（见 §6）。

## 依赖

`openai`（MiMo 克隆）、`edge-tts`（兜底）、`ffmpeg`（系统安装，主线提速 / wav→mp3 转码）。

## 更多

- 八声线设计备忘：`voice_skill/voice-modes.md`。
- 宿主薄壳：`hermes-config/skills/voice/SKILL.md`。
- 自测规约 / 提交纪律：`AGENTS.md`。
