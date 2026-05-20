import os
from openai import OpenAI
from .base import BaseLLM

SUMMARIZE_PROMPT = """你是一个视频内容总结助手。以下是视频 "{title}" 的文字转录内容：

{transcript}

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
        api_key: str,
        base_url: str | None = None,
        model: str = "deepseek-v4-flash",
    ):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def summarize(self, transcript: str, title: str) -> str:
        if not transcript.strip():
            return ""

        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个专业的视频内容总结助手。"},
                    {"role": "user", "content": SUMMARIZE_PROMPT.format(title=title, transcript=transcript)},
                ],
                temperature=0.3,
            )
            return resp.choices[0].message.content or ""
        except Exception as e:
            raise RuntimeError(f"LLM 总结失败: {e}") from e
