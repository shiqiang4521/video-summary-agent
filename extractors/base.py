from abc import ABC, abstractmethod


class BaseExtractor(ABC):
    @abstractmethod
    def extract(self, url: str) -> tuple[str, str]:
        """
        提取视频文字内容
        Returns: (transcript_text, transcript_file_path)
        """
        pass
