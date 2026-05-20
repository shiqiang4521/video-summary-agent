import os
import subprocess
from faster_whisper import WhisperModel


def download_audio(url: str, output_dir: str = "cache") -> str:
    """用 yt-dlp 下载音频并转为 16kHz wav"""
    os.makedirs(output_dir, exist_ok=True)

    subprocess.run([
        "yt-dlp", "-x", "--audio-format", "wav",
        "--postprocessor-args", "-ar 16000 -ac 1",
        "-o", os.path.join(output_dir, "%(id)s.%(ext)s"),
        url,
    ], check=True)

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
        transcript_path = os.path.join(cache_dir, f"{os.path.splitext(os.path.basename(audio_path))[0]}_transcript.txt")
        with open(transcript_path, "w", encoding="utf-8") as f:
            f.write(text)
        return text, transcript_path
    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)
