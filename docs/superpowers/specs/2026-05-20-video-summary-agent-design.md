# Video Summary Agent 设计文档

## 概述

交互式 Agent 工具，输入视频链接（Bilibili/抖音），提取视频文字内容，通过 LLM 总结后输出 Markdown 文档。

## 技术栈

| 层 | 技术 |
|---|------|
| 框架 | Python 3.12+, LangGraph |
| 包管理 | uv (项目配置 + 版本锁定) |
| 部署 | Docker (可选) |
| LLM | DeepSeek V4 Flash (默认), 支持切换 OpenAI/Claude |

## 架构

### 整体流程

```
用户输入链接 → parse_url → extract → summarize → save_md → 输出路径
                            │
                ┌───────────┴───────────┐
                ▼                       ▼
         BilibiliExtractor        DouyinExtractor
         (字幕API优先)             (yt-dlp + Whisper)
         (Whisper 兜底)
```

### LangGraph 工作流

5 个节点顺序执行，无 ReAct 循环。每个节点读写共享 State。

**Agent State:**

```python
class VideoAgentState(TypedDict):
    url: str                    # 原始视频链接
    platform: str               # 平台: "bilibili" | "douyin" | "unknown"
    video_title: str            # 视频标题
    transcript: str             # 提取到的文本内容
    transcript_path: str        # 中间字幕文件路径
    summary: str                # LLM 总结内容
    output_path: str            # 最终 md 路径
    error: Optional[str]        # 错误信息
```

**节点定义:**

| 节点 | 功能 | 输入依赖 | 输出 |
|------|------|---------|------|
| `parse_url` | 解析域名, 提取视频 ID | url | platform, video_title |
| `extract` | 路由到对应提取器 | url, platform | transcript, transcript_path |
| `summarize` | LLM 总结 | transcript | summary |
| `save_md` | 写 Markdown 文件 | summary, video_title | output_path |

### 错误处理

- 每个节点执行前检查 state.error, 有错则跳过直达终点
- extract 节点 B 站字幕 API 失败自动 fallback Whisper
- summarize 节点 API 失败重试 1 次，仍失败返回原始转录
- 错误信息显示给用户，不中断 REPL 循环

## 组件设计

### 提取器

```python
class BaseExtractor(ABC):
    @abstractmethod
    def extract(self, url: str) -> tuple[str, str]:
        """返回 (transcript, file_path)"""
        pass
```

**BilibiliExtractor:**
1. 用 `bilibili-api-python` 通过 BVID 获取视频信息
2. 请求字幕 API，解析字幕 JSON
3. 无字幕 → fallback 到 yt-dlp 下载音频 + faster-whisper 转写

**DouyinExtractor:**
1. yt-dlp 下载音频
2. faster-whisper 语音转文字

### LLM 层

```python
llm/
├── __init__.py       # get_llm() 工厂函数
├── base.py           # BaseLLM 抽象类
├── openai_compat.py  # OpenAI 兼容适配器
└── claude.py         # Claude 适配器 (可选)
```

默认使用 DeepSeek V4 Flash（OpenAI 兼容格式），通过 `.env` 配置切换：

```bash
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxx
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-v4-flash
```

### 总结 Prompt

```
你是一个视频内容总结助手。以下是视频 "{title}" 的文字转录内容。
请用 Markdown 格式输出总结，包含：

## 📝 内容概要
(2-3 句话概括视频核心内容)

## 📋 核心要点
(分点列出关键信息和观点)

## 💡 重要细节
(如有需要补充的关键细节)

## 🔑 关键词
(3-5 个关键词)
```

## 项目结构

```
urlVideo/
├── main.py                  # 入口: REPL + LangGraph 编排
├── pyproject.toml           # uv 项目配置
├── uv.lock                  # 版本锁定
├── .env                     # API Key 配置
├── .gitignore
├── Dockerfile               # 服务器部署
│
├── agent/
│   ├── __init__.py
│   ├── state.py             # Agent State
│   ├── graph.py             # LangGraph 图定义
│   └── nodes.py             # 各节点函数
│
├── extractors/
│   ├── __init__.py
│   ├── base.py              # 抽象基类
│   ├── bilibili.py
│   └── douyin.py
│
├── llm/
│   ├── __init__.py
│   ├── base.py
│   ├── openai_compat.py
│   └── claude.py
│
├── output/                  # 总结输出 (自动创建)
├── cache/                   # 中间文件缓存
│
└── docs/superpowers/specs/
    └── 2026-05-20-video-summary-agent-design.md
```

## 依赖管理

### 本地开发

```bash
uv venv                    # 创建虚拟环境
uv pip install -e .        # 安装项目依赖
```

### 服务器部署 (Docker)

```dockerfile
FROM python:3.12-slim
RUN apt-get update && apt-get install -y ffmpeg
RUN pip install uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY . .
CMD ["uv", "run", "python", "main.py"]
```

### 核心依赖

| 包 | 用途 |
|---|------|
| langgraph | Agent 工作流编排 |
| openai | LLM 调用 (DeepSeek/OpenAI) |
| yt-dlp | 视频信息获取/音频下载 |
| bilibili-api-python | B 站字幕 API |
| faster-whisper | 语音转文字 |
| python-dotenv | 环境变量管理 |

## 交互流程 (REPL)

```
$ python main.py

🎬 Video Summary Agent
   输入视频链接，输入 /exit 退出
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

> https://www.bilibili.com/video/BV1Vb9hBVE4C/
⏳ Bilibili 字幕提取中... (字幕API命中) ✅
⏳ DeepSeek 总结中... ✅
📄 已保存: output/BV1Vb9hBVE4C-总结.md

> https://www.douyin.com/video/xxxxxx
⏳ 下载音频中...
⏳ 语音转写中... ✅
⏳ DeepSeek 总结中... ✅
📄 已保存: output/xxxxxx-总结.md

> /exit
```

## REPL 命令

| 命令 | 功能 |
|------|------|
| 直接粘贴链接 | 处理视频 |
| `/exit` | 退出 |
| `/clear` | 清屏 |

## 扩展性

- **新平台**: 新增 `extractors/xxx.py` 实现 `BaseExtractor`, 在 `parse_url` 和 `extract` 节点添加路由
- **新 LLM**: 新增 `llm/xxx.py` 实现 `BaseLLM`, 改 `.env` 配置即可
- **服务器部署**: Docker 包装后可通过 FastAPI 对外暴露 API
