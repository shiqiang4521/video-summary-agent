# Video Summary Agent

🎬 交互式视频内容提取与总结 Agent — 输入视频链接，自动提取文字内容并用 LLM 总结为 Markdown 文档。

支持 **Bilibili** 和 **抖音** 平台。基于 LangGraph 构建，可扩展新平台和 LLM 后端。

## 效果

```
> https://www.bilibili.com/video/BV1Vb9hBVE4C/
[SAVED] output/【硬核】爆肝1.4万字提前退休可行性计划-总结.md

────────────────────────────────────────
## 📝 视频总览
本期视频以"提前退休"为目标，系统性为23岁左右的年轻人设计...
## 📑 章节详细总结
### 第一章：获得财富复利（投资理财基础）
...
────────────────────────────────────────
```

## 快速开始

### 前置依赖

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)（包管理器）
- ffmpeg（Whisper 语音转写需要）

### 安装

```bash
git clone https://github.com/shiqiang4521/video-summary-agent.git
cd video-summary-agent

uv venv
uv pip install -e .
```

### 配置

创建 `.env` 文件：

```bash
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-your-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-v4-flash
```

> 当前默认使用 DeepSeek V4 Flash。切换其他 OpenAI 兼容 API 只需修改 `LLM_PROVIDER` 和对应环境变量。

### 运行

```bash
uv run python main.py
```

进入交互式界面后，直接粘贴视频链接即可：

```
> https://www.bilibili.com/video/BVxxxxxxxxxx/
```

支持命令：

| 命令 | 功能 |
|------|------|
| `/exit` | 退出 |
| `/clear` | 清屏 |

## 技术架构

```
用户输入 → parse_url → extract → summarize → save_md → Markdown
                          │
              ┌───────────┴───────────┐
              ▼                       ▼
       BilibiliExtractor        DouyinExtractor
       (字幕API + Whisper)      (yt-dlp + Whisper)
```

- **LangGraph** — 显式工作流图，5 个顺序节点
- **bilibili-api-python** — B 站字幕 API 获取（优先），失败自动切换到 Whisper
- **yt-dlp** — 视频信息获取和音频下载
- **faster-whisper** — 语音转文字（比原版 openai-whisper 快 4-5 倍）
- **LLM 抽象层** — 默认 DeepSeek，支持切换 OpenAI / Claude

## 项目结构

```
urlVideo/
├── main.py                # REPL 入口
├── agent/
│   ├── state.py           # VideoAgentState
│   ├── nodes.py           # 图节点函数
│   └── graph.py           # LangGraph 工作流
├── extractors/
│   ├── base.py            # 提取器抽象基类
│   ├── bilibili.py        # B站提取器
│   ├── douyin.py          # 抖音提取器
│   └── transcriber.py     # Whisper 转写工具
├── llm/
│   ├── base.py            # LLM 抽象基类
│   └── openai_compat.py   # OpenAI 兼容适配器
├── output/                # 总结输出目录
└── cache/                 # 中间文件（转录文本等）
```

## 输出格式

生成的 Markdown 总结按章节分段组织：

```
📝 视频总览
📑 章节详细总结（含时间轴、要点拆解、关键数据）
  ├─ 第一章：...
  ├─ 第二章：...
  └─ ...
💡 核心洞见与总结
🔑 关键词
```

## 服务器部署

```bash
docker build -t video-summary-agent .
docker run -it --env-file .env video-summary-agent
```

## 扩展指南

- **新平台**：实现 `BaseExtractor`，在 `parse_url` 和 `extract` 节点添加路由
- **新 LLM**：实现 `BaseLLM`，在 `get_llm()` 工厂注册
- **Web 服务**：将 `run_agent()` 包装为 FastAPI 端点即可对外提供 API

## License

MIT
