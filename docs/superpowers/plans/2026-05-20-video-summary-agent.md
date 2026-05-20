# Video Summary Agent 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个交互式 Agent，输入视频链接（Bilibili/抖音），提取文字内容并用 LLM 总结输出 Markdown 文档

**Architecture:** LangGraph 显式工作流图（5 个顺序节点），提取器与 LLM 解耦为可替换服务层，uv 管理依赖

**Tech Stack:** Python 3.12+, LangGraph, yt-dlp, faster-whisper, bilibili-api-python, DeepSeek V4 Flash

---

## 文件结构

```
urlVideo/
├── pyproject.toml           # 项目配置 + 依赖声明
├── .env                     # API Key
├── .gitignore
│
├── main.py                  # REPL 入口
│
├── agent/
│   ├── __init__.py
│   ├── state.py             # VideoAgentState TypedDict
│   ├── nodes.py             # 4 个节点函数
│   └── graph.py             # LangGraph 图定义
│
├── extractors/
│   ├── __init__.py
│   ├── base.py              # BaseExtractor ABC
│   ├── bilibili.py          # BilibiliExtractor
│   └── douyin.py            # DouyinExtractor
│
├── llm/
│   ├── __init__.py          # get_llm() 工厂
│   ├── base.py              # BaseLLM ABC
│   └── openai_compat.py     # OpenAI 兼容适配器
│
├── output/                  # 自动创建
└── cache/                   # 自动创建
```

---

### Task 1: 项目脚手架

**Files:**
- Create: `pyproject.toml`
- Create: `.env`
- Create: `.gitignore`

- [ ] **Step 1: 创建 pyproject.toml**

```toml
[project]
name = "video-summary-agent"
version = "0.1.0"
description = "交互式视频内容提取与总结 Agent"
requires-python = ">=3.12"
dependencies = [
    "langgraph>=0.4",
    "langchain-core>=0.3",
    "openai>=1.0",
    "yt-dlp>=2024.0",
    "bilibili-api-python>=17.0",
    "faster-whisper>=1.0",
    "python-dotenv>=1.0",
]

[project.scripts]
video-agent = "main:main"
```

- [ ] **Step 2: 创建 .env**

```bash
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-your-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-v4-flash
```

- [ ] **Step 3: 创建 .gitignore**

```
.env
cache/
output/
__pycache__/
*.pyc
.DS_Store
```

- [ ] **Step 4: 创建目录结构**

```bash
mkdir -p agent extractors llm output cache
touch agent/__init__.py extractors/__init__.py llm/__init__.py
```

- [ ] **Step 5: 安装依赖并验证**

```bash
uv venv
uv pip install -e .
python -c "import langgraph; import yt_dlp; import faster_whisper; print('OK')"
```

- [ ] **Step 6: Commit**

```bash
git init
git add pyproject.toml .gitignore .env agent/__init__.py extractors/__init__.py llm/__init__.py output/ cache/
git commit -m "chore: init project scaffold"
```

---

### Task 2: LLM 抽象层

**Files:**
- Create: `llm/base.py`
- Create: `llm/openai_compat.py`
- Modify: `llm/__init__.py`

- [ ] **Step 1: 实现 BaseLLM 抽象类**

```python
# llm/base.py
from abc import ABC, abstractmethod


class BaseLLM(ABC):
    @abstractmethod
    def summarize(self, transcript: str, title: str) -> str:
        """将视频转录文本总结为 Markdown"""
        pass
```

- [ ] **Step 2: 实现 OpenAI 兼容适配器**

```python
# llm/openai_compat.py
import os
from openai import OpenAI
from .base import BaseLLM

SUMMARIZE_PROMPT = """你是一个视频内容总结助手。以下是视频 "{title}" 的文字转录内容。
请用 Markdown 格式输出总结，包含：

## 📝 内容概要
(2-3 句话概括视频核心内容)

## 📋 核心要点
(分点列出关键信息和观点)

## 💡 重要细节
(如有需要补充的关键细节)

## 🔑 关键词
(3-5 个关键词)
"""


class OpenAICompatibleLLM(BaseLLM):
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str = "deepseek-v4-flash",
    ):
        self.client = OpenAI(
            api_key=api_key or os.getenv("DEEPSEEK_API_KEY"),
            base_url=base_url or os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
        )
        self.model = model

    def summarize(self, transcript: str, title: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "你是一个专业的视频内容总结助手。"},
                {"role": "user", "content": SUMMARIZE_PROMPT.format(title=title, transcript=transcript)},
            ],
            temperature=0.3,
        )
        return resp.choices[0].message.content or ""
```

- [ ] **Step 3: 实现工厂函数**

```python
# llm/__init__.py
import os
from .base import BaseLLM
from .openai_compat import OpenAICompatibleLLM


def get_llm() -> BaseLLM:
    provider = os.getenv("LLM_PROVIDER", "deepseek")
    if provider in ("deepseek", "openai"):
        return OpenAICompatibleLLM(
            api_key=os.getenv(f"{provider.upper()}_API_KEY"),
            base_url=os.getenv(f"{provider.upper()}_BASE_URL"),
            model=os.getenv(f"{provider.upper()}_MODEL", "deepseek-v4-flash"),
        )
    raise ValueError(f"Unknown LLM provider: {provider}")
```

- [ ] **Step 4: Commit**

```bash
git add llm/
git commit -m "feat: add LLM abstraction layer with OpenAI-compatible adapter"
```

---

### Task 3: 提取器基类 + Bilibili 提取器

**Files:**
- Create: `extractors/base.py`
- Create: `extractors/bilibili.py`

- [ ] **Step 1: 实现提取器基类**

```python
# extractors/base.py
from abc import ABC, abstractmethod


class BaseExtractor(ABC):
    @abstractmethod
    def extract(self, url: str) -> tuple[str, str]:
        """
        提取视频文字内容
        Returns: (transcript_text, transcript_file_path)
        """
        pass
```

- [ ] **Step 2: 实现 Bilibili 提取器（字幕 API 优先）**

```python
# extractors/bilibili.py
import json
import os
import re
import asyncio
from bilibili_api import video
from .base import BaseExtractor


class BilibiliExtractor(BaseExtractor):
    def __init__(self, cache_dir: str = "cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _extract_bvid(self, url: str) -> str:
        match = re.search(r"BV\w+", url)
        if not match:
            raise ValueError("无法从链接中提取 BVID")
        return match.group(0)

    def extract(self, url: str) -> tuple[str, str]:
        bvid = self._extract_bvid(url)

        # 尝试用 bilibili-api-python 获取字幕
        try:
            transcript = asyncio.run(self._get_subtitle_api(bvid))
            if transcript:
                path = os.path.join(self.cache_dir, f"{bvid}_subtitle.json")
                with open(path, "w", encoding="utf-8") as f:
                    json.dump({"text": transcript, "source": "subtitle_api"}, f, ensure_ascii=False)
                return transcript, path
        except Exception as e:
            print(f"  ⚠ 字幕API获取失败: {e}, 切换到 Whisper 转写...")

        # Fallback: yt-dlp + Whisper (留给 Douyin 提取器复用)
        raise NotImplementedError("B站 Whisper fallback 待实现")

    async def _get_subtitle_api(self, bvid: str) -> str | None:
        v = video.Video(bvid=bvid)
        info = await v.get_info()
        cid = info["cid"]

        subtitle_data = await v.get_subtitle(cid)
        for sub in subtitle_data.get("subtitles", []):
            sub_url = sub.get("subtitle_url", "")
            if not sub_url:
                continue
            if not sub_url.startswith("http"):
                sub_url = "https:" + sub_url

            import requests
            resp = requests.get(sub_url)
            if resp.ok:
                body = resp.json().get("body", [])
                if body:
                    return " ".join(item["content"] for item in body)
        return None
```

- [ ] **Step 3: 验证 Bilibili 提取**

Run:
```bash
python -c "
from extractors.bilibili import BilibiliExtractor
ext = BilibiliExtractor()
text, path = ext.extract('https://www.bilibili.com/video/BV1Vb9hBVE4C/')
print(f'提取到 {len(text)} 字符, 保存至 {path}')
print(text[:200])
"
```
Expected: 成功提取字幕文本，或提示字幕 API 失败

- [ ] **Step 4: Commit**

```bash
git add extractors/
git commit -m "feat: add extractor base class and Bilibili subtitle API extractor"
```

---

### Task 4: 抖音提取器 + Whisper 通用转写

**Files:**
- Create: `extractors/douyin.py`
- Create: `extractors/transcriber.py` (Whisper 转写工具)

- [ ] **Step 1: 实现 Whisper 转写工具**

```python
# extractors/transcriber.py
import os
import subprocess
from faster_whisper import WhisperModel


def download_audio(url: str, output_dir: str = "cache") -> str:
    """用 yt-dlp 下载音频并转为 16kHz wav，返回文件路径"""
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "%(id)s.%(ext)s")

    # 先用 yt-dlp 获取视频标题和 ID
    subprocess.run([
        "yt-dlp", "--print", "title",
        "-o", output_path,
        url,
    ], check=True, capture_output=True, text=True)

    # 下载音频
    subprocess.run([
        "yt-dlp", "-x", "--audio-format", "wav",
        "--postprocessor-args", "-ar 16000 -ac 1",
        "-o", output_path,
        url,
    ], check=True)

    # 找到生成的 wav 文件
    for f in os.listdir(output_dir):
        if f.endswith(".wav"):
            return os.path.join(output_dir, f)
    raise FileNotFoundError("音频下载后未找到 wav 文件")


def transcribe_audio(audio_path: str, model_size: str = "base") -> str:
    """用 faster-whisper 转写音频为文字"""
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_path, language="zh", beam_size=5)
    return " ".join(seg.text.strip() for seg in segments)


def audio_to_text(url: str, cache_dir: str = "cache") -> tuple[str, str]:
    """下载音频 + 转写，返回 (文本, 转写文件路径)"""
    audio_path = download_audio(url, cache_dir)
    try:
        text = transcribe_audio(audio_path)
        # 保存转写结果
        transcript_path = os.path.join(cache_dir, f"{os.path.splitext(os.path.basename(audio_path))[0]}_transcript.txt")
        with open(transcript_path, "w", encoding="utf-8") as f:
            f.write(text)
        return text, transcript_path
    finally:
        # 清理音频文件
        if os.path.exists(audio_path):
            os.remove(audio_path)
```

- [ ] **Step 2: 实现抖音提取器**

```python
# extractors/douyin.py
import re
import os
from .base import BaseExtractor
from .transcriber import audio_to_text


class DouyinExtractor(BaseExtractor):
    def __init__(self, cache_dir: str = "cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _validate_url(self, url: str) -> str:
        if "douyin.com" not in url:
            raise ValueError("不是有效的抖音链接")
        return url

    def extract(self, url: str) -> tuple[str, str]:
        url = self._validate_url(url)
        # yt-dlp 下载音频 → faster-whisper 转写
        text, path = audio_to_text(url, self.cache_dir)
        if not text.strip():
            raise ValueError("转写结果为空，视频可能无语音内容")
        return text, path
```

- [ ] **Step 3: 更新 BilibiliExtractor 集成 Whisper fallback**

```python
# 修改 extractors/bilibili.py 的 extract 方法末尾
# 将 raise NotImplementedError 改为:

from .transcriber import audio_to_text
# ...
text, path = audio_to_text(url, self.cache_dir)
return text, path
```

- [ ] **Step 4: Commit**

```bash
git add extractors/
git commit -m "feat: add Whisper transcriber and Douyin extractor"
```

---

### Task 5: Agent State 和节点函数

**Files:**
- Create: `agent/state.py`
- Create: `agent/nodes.py`

- [ ] **Step 1: 定义 Agent State**

```python
# agent/state.py
from typing import TypedDict, Optional


class VideoAgentState(TypedDict):
    url: str
    platform: str                     # "bilibili" | "douyin" | "unknown"
    video_title: str                  # 视频标题
    transcript: str                   # 提取到的文本
    transcript_path: str              # 中间文件路径
    summary: str                      # LLM 总结
    output_path: str                  # 最终 md 路径
    error: Optional[str]              # 错误信息
```

- [ ] **Step 2: 实现 parse_url 节点**

```python
# agent/nodes.py
import re
from typing import Optional
from agent.state import VideoAgentState


def parse_url_node(state: VideoAgentState) -> dict:
    url = state["url"]
    platform = "unknown"
    video_title = ""
    error: Optional[str] = None

    if "bilibili.com" in url:
        platform = "bilibili"
        match = re.search(r"BV\w+", url)
        if not match:
            error = "无法从 Bilibili 链接中提取 BVID"
    elif "douyin.com" in url:
        platform = "douyin"
        match = re.search(r"/video/(\d+)", url)
        if not match:
            error = "无法从抖音链接中提取视频 ID"
    else:
        error = f"不支持的平台: {url}，当前支持 Bilibili 和 抖音"

    return {
        "platform": platform,
        "video_title": video_title,
        "error": error,
    }
```

- [ ] **Step 3: 实现 extract 节点**

```python
def extract_node(state: VideoAgentState) -> dict:
    if state.get("error"):
        return {}

    platform = state["platform"]
    url = state["url"]
    error: Optional[str] = None
    transcript = ""
    transcript_path = ""

    try:
        if platform == "bilibili":
            from extractors.bilibili import BilibiliExtractor
            extractor = BilibiliExtractor()
        elif platform == "douyin":
            from extractors.douyin import DouyinExtractor
            extractor = DouyinExtractor()
        else:
            return {"error": f"不支持的平台: {platform}"}

        transcript, transcript_path = extractor.extract(url)
        if not transcript.strip():
            error = "提取到的内容为空"
    except Exception as e:
        error = f"提取失败: {type(e).__name__}: {e}"

    return {
        "transcript": transcript,
        "transcript_path": transcript_path,
        "error": error,
    }
```

- [ ] **Step 4: 实现 summarize 节点**

```python
def summarize_node(state: VideoAgentState) -> dict:
    if state.get("error"):
        return {}

    transcript = state.get("transcript", "")
    if not transcript.strip():
        return {"error": "无转录内容可供总结"}

    from llm import get_llm
    llm = get_llm()

    error: Optional[str] = None
    summary = ""

    try:
        summary = llm.summarize(transcript, state.get("video_title", "视频"))
    except Exception as e:
        error = f"总结失败: {type(e).__name__}: {e}"

    return {"summary": summary, "error": error}
```

- [ ] **Step 5: 实现 save_md 节点**

```python
import os
import datetime


def save_md_node(state: VideoAgentState) -> dict:
    if state.get("error"):
        return {}

    summary = state.get("summary", "")
    if not summary.strip():
        return {"error": "无总结内容可保存"}

    title = state.get("video_title", "未命名视频")
    platform = state.get("platform", "unknown")
    url = state.get("url", "")

    # 安全文件名
    safe_title = re.sub(r'[\\/:*?"<>|]', "_", title)[:50]

    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)

    filename = f"{safe_title}-总结.md" if safe_title else f"video-summary-{datetime.date.today()}.md"
    output_path = os.path.join(output_dir, filename)

    content = f"""# {title}

> **来源:** {url}
> **平台:** {platform}
> **提取时间:** {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}

---

{summary}
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    return {"output_path": output_path}
```

- [ ] **Step 6: Commit**

```bash
git add agent/
git commit -m "feat: add agent state and workflow nodes"
```

---

### Task 6: LangGraph 工作流定义

**Files:**
- Create: `agent/graph.py`

- [ ] **Step 1: 定义 LangGraph 图**

```python
# agent/graph.py
from langgraph.graph import StateGraph, START, END
from agent.state import VideoAgentState
from agent.nodes import parse_url_node, extract_node, summarize_node, save_md_node


def build_graph() -> StateGraph:
    builder = StateGraph(VideoAgentState)

    # 注册节点
    builder.add_node("parse_url", parse_url_node)
    builder.add_node("extract", extract_node)
    builder.add_node("summarize", summarize_node)
    builder.add_node("save_md", save_md_node)

    # 边
    builder.add_edge(START, "parse_url")
    builder.add_edge("parse_url", "extract")
    builder.add_edge("extract", "summarize")
    builder.add_edge("summarize", "save_md")
    builder.add_edge("save_md", END)

    return builder.compile()


# 快捷运行函数
def run_agent(url: str) -> VideoAgentState:
    graph = build_graph()
    result = graph.invoke({
        "url": url,
        "platform": "",
        "video_title": "",
        "transcript": "",
        "transcript_path": "",
        "summary": "",
        "output_path": "",
        "error": None,
    })
    return result
```

- [ ] **Step 2: 快速验证**

```bash
python -c "
from agent.graph import run_agent
result = run_agent('https://www.bilibili.com/video/BV1Vb9hBVE4C/')
print('Error:', result.get('error'))
print('Output:', result.get('output_path'))
"
```

- [ ] **Step 3: Commit**

```bash
git add agent/graph.py
git commit -m "feat: add LangGraph workflow graph"
```

---

### Task 7: REPL 入口

**Files:**
- Create: `main.py`

- [ ] **Step 1: 实现 REPL 循环**

```python
# main.py
import os
import sys
from dotenv import load_dotenv

load_dotenv()


def print_banner():
    print("""
╔═══════════════════════════════════════════════╗
║         Video Summary Agent                  ║
║   输入视频链接 → 提取内容 → LLM 总结 → Markdown  ║
║                                              ║
║   支持: Bilibili / 抖音                       ║
║   输入 /exit 退出                             ║
╚═══════════════════════════════════════════════╝
""")


def print_step(label: str, emoji: str = "⏳"):
    print(f"{emoji} {label}...", end=" ", flush=True)


def print_done(status: str = "✅"):
    print(status)


def process_url(url: str) -> bool:
    from agent.graph import run_agent

    url = url.strip()
    if not url:
        return True

    print_step("解析链接")
    result = run_agent(url)

    error = result.get("error")
    if error:
        print(f"\n❌ 错误: {error}")
        return True

    output = result.get("output_path", "")
    if output:
        print(f"\n📄 已保存: {output}")

        # 打印预览
        try:
            with open(output, "r", encoding="utf-8") as f:
                content = f.read()
            preview = content[:500]
            print(f"\n{'─' * 40}")
            print(preview)
            if len(content) > 500:
                print("...")
            print(f"{'─' * 40}")
        except Exception:
            pass
    else:
        print("\n⚠ 未生成输出文件")

    return True


def main():
    print_banner()

    while True:
        try:
            line = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not line:
            continue

        if line.lower() in ("/exit", "/quit"):
            print("👋 再见")
            break

        if line.lower() == "/clear":
            os.system("cls" if os.name == "nt" else "clear")
            print_banner()
            continue

        process_url(line)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 验证完整流程**

```bash
python main.py
```
Expected: 启动 REPL，输入 B站/抖音链接后提取并总结

- [ ] **Step 3: Commit**

```bash
git add main.py
git commit -m "feat: add REPL entry point"
```

---

### Task 8: Docker 部署支持

**Files:**
- Create: `Dockerfile`

- [ ] **Step 1: 创建 Dockerfile**

```dockerfile
FROM python:3.12-slim

RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install uv

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY . .

# REPL 模式（交互式）
CMD ["uv", "run", "python", "main.py"]
```

- [ ] **Step 2: 创建 .dockerignore**

```
cache/
output/
.env
.git/
__pycache__/
```

- [ ] **Step 3: Commit**

```bash
git add Dockerfile .dockerignore
git commit -m "chore: add Docker deployment support"
```

---

### Task 9: 集成验证

- [ ] **Step 1: 端到端测试**

```bash
# 测试 Bilibili
python -c "
from agent.graph import run_agent
r = run_agent('https://www.bilibili.com/video/BV1Vb9hBVE4C/')
assert r.get('output_path'), f'失败: {r.get(\"error\")}'
print(f'✅ Bilibili 测试通过: {r[\"output_path\"]}')
"

# 测试抖音
python -c "
from agent.graph import run_agent
r = run_agent('https://www.douyin.com/video/xxxxxx')
assert r.get('output_path'), f'失败: {r.get(\"error\")}'
print(f'✅ 抖音测试通过: {r[\"output_path\"]}')
"
```

- [ ] **Step 2: 手动 REPL 测试**

```bash
python main.py
# 输入 Bilibili 链接测试
# 输入 /exit 退出
```

- [ ] **Step 3: 最终 Commit**

```bash
git add -A
git commit -m "chore: integration verification"
```
