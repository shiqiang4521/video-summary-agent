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
