import os
from openai import OpenAI
from .base import BaseLLM

SUMMARIZE_PROMPT = """你是一个专业的视频内容总结助手。以下是视频 "{title}" 的文字转录内容：

{transcript}

请按章节分段详细总结。先识别出视频中的主要章节（通常3-8个），然后逐章整理。

输出格式：

## 📝 视频总览
(2-3 句话概括整期视频的核心主题和定位)

---

## 📑 章节详细总结

### 第一章：[章节标题]
⏱ 预估时间范围：xx:xx - xx:xx

**核心观点：**
[该章节的核心论点/主张]

**要点拆解：**
1. [具体要点1] — [展开说明]
2. [具体要点2] — [展开说明]
3. [具体要点3] — [展开说明]

**关键数据/案例：**
- [如有数据、统计、案例，列出]

---

### 第二章：[章节标题]
...

(以此类推覆盖全部章节)

---

## 💡 核心洞见与总结
(从全局视角提炼视频的核心洞见、方法论、 actionable 的建议)

## 🔑 关键词
(5-8 个关键词，覆盖视频主要话题)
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
                    {"role": "system", "content": "你是一个专业的视频内容总结助手，擅长将长视频内容拆解为章节并进行详细总结。"},
                    {"role": "user", "content": SUMMARIZE_PROMPT.format(title=title, transcript=transcript)},
                ],
                temperature=0.3,
                max_tokens=4096,
            )
            return resp.choices[0].message.content or ""
        except Exception as e:
            raise RuntimeError(f"LLM 总结失败: {e}") from e

