import os
import subprocess
from functools import lru_cache
from faster_whisper import WhisperModel


@lru_cache(maxsize=1)
def _get_model(model_size: str = "base"):
    return WhisperModel(model_size, device="cpu", compute_type="int8")


def _get_video_id(url: str) -> str:
    result = subprocess.run(
        ["yt-dlp", "--print", "id", url],
        capture_output=True, text=True, check=True, timeout=30,
    )
    return result.stdout.strip()


def download_audio(url: str, output_dir: str = "cache") -> str:
    """用 yt-dlp 下载音频并转为 16kHz wav，返回 wav 路径"""
    os.makedirs(output_dir, exist_ok=True)
    video_id = _get_video_id(url)
    output_path = os.path.join(output_dir, f"{video_id}.%(ext)s")

    subprocess.run([
        "yt-dlp", "-x", "--audio-format", "wav",
        "--postprocessor-args", "-ar 16000 -ac 1",
        "-o", output_path,
        url,
    ], check=True, timeout=300)

    wav_path = os.path.join(output_dir, f"{video_id}.wav")
    if not os.path.exists(wav_path):
        raise FileNotFoundError(f"音频下载后未找到文件: {wav_path}")
    return wav_path


def transcribe_audio(audio_path: str, model_size: str = "base") -> str:
    """用 faster-whisper 转写音频为文字"""
    model = _get_model(model_size)
    segments, _ = model.transcribe(audio_path, language="zh", beam_size=5)
    return " ".join(seg.text.strip() for seg in segments)


def audio_to_text(url: str, cache_dir: str = "cache") -> tuple[str, str]:
    """下载音频 + 转写，返回 (文本, 转写文件路径)"""
    audio_path = download_audio(url, cache_dir)
    try:
        text = transcribe_audio(audio_path)
        base = os.path.splitext(os.path.basename(audio_path))[0]
        transcript_path = os.path.join(cache_dir, f"{base}_transcript.txt")
        with open(transcript_path, "w", encoding="utf-8") as f:
            f.write(text)
        return text, transcript_path
    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)
