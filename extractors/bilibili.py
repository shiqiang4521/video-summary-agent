import json
import os
import re
import asyncio
import requests
from bilibili_api import video
from .base import BaseExtractor


class BilibiliExtractor(BaseExtractor):
    def __init__(self, cache_dir: str = "cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _extract_bvid(self, url: str) -> str:
        match = re.search(r"BV[0-9A-Za-z]{10}", url)
        if not match:
            raise ValueError("无法从链接中提取有效的 BVID")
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
            print(f"  [!] 字幕API获取失败: {e}, 切换到 Whisper 转写...")

        # Fallback: yt-dlp + Whisper
        from .transcriber import audio_to_text
        # Construct a B站 video URL for yt-dlp
        video_url = f"https://www.bilibili.com/video/{bvid}"
        text, path = audio_to_text(video_url, self.cache_dir)
        return text, path

    async def _get_subtitle_api(self, bvid: str) -> str | None:
        v = video.Video(bvid=bvid)
        info = await v.get_info()
        self.video_title = info.get("title", "")
        cid = info["cid"]

        subtitle_data = await v.get_subtitle(cid)
        for sub in subtitle_data.get("subtitles", []):
            sub_url = sub.get("subtitle_url", "")
            if not sub_url:
                continue
            if not sub_url.startswith("http"):
                sub_url = "https:" + sub_url

            resp = requests.get(sub_url)
            if resp.ok:
                body = resp.json().get("body", [])
                if body:
                    return " ".join(item["content"] for item in body)
        return None
