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
        text, path = audio_to_text(url, self.cache_dir)
        if not text.strip():
            raise ValueError("转写结果为空，视频可能无语音内容")
        return text, path
