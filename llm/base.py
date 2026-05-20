from abc import ABC, abstractmethod


class BaseLLM(ABC):
    @abstractmethod
    def summarize(self, transcript: str, title: str) -> str:
        """将视频转录文本总结为 Markdown"""
        pass
