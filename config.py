from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AppConfig:
    translation_backend: str = "nllb"
    tts_backend: str = "piper"
    whisper_model: str = "medium"
    whisper_device: str = "cpu"
    piper_voice: str = "en_US-ryan-high"
    deepl_api_key: str = ""
    claude_api_key: str = ""
    cache_dir: str = field(
        default_factory=lambda: str(Path.home() / ".cache" / "yt_translate_agent")
    )
