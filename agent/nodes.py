import os
import re
import datetime
from typing import Optional

from agent.state import VideoAgentState


def parse_url_node(state: VideoAgentState) -> dict:
    url = state["url"]
    platform = "unknown"
    video_title = ""
    error: Optional[str] = None

    if "bilibili.com" in url:
        platform = "bilibili"
        match = re.search(r"BV[0-9A-Za-z]{10}", url)
        if not match:
            error = "无法从 Bilibili 链接中提取有效的 BVID"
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


def extract_node(state: VideoAgentState) -> dict:
    if state.get("error"):
        return {}

    platform = state["platform"]
    url = state["url"]
    error: Optional[str] = None
    transcript = ""
    transcript_path = ""
    video_title = ""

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
        video_title = getattr(extractor, "video_title", "")
        if not transcript.strip():
            error = "提取到的内容为空"
    except Exception as e:
        error = f"提取失败: {type(e).__name__}: {e}"

    return {
        "transcript": transcript,
        "transcript_path": transcript_path,
        "video_title": video_title,
        "error": error,
    }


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
        for attempt in range(2):
            try:
                summary = llm.summarize(transcript, state.get("video_title", "视频"))
                break
            except Exception as e:
                if attempt == 0:
                    continue  # 重试一次
                raise  # 第二次失败则抛出
    except Exception as e:
        error = f"总结失败: {type(e).__name__}: {e}"

    return {"summary": summary, "error": error}


def save_md_node(state: VideoAgentState) -> dict:
    if state.get("error"):
        return {}

    summary = state.get("summary", "")
    if not summary.strip():
        return {"error": "无总结内容可保存"}

    title = state.get("video_title", "未命名视频")
    platform = state.get("platform", "unknown")
    url = state.get("url", "")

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
