import sys
from pathlib import Path

_DUB_GEN_DIR = str(Path(__file__).parent.parent.parent / "dub_gen")
if _DUB_GEN_DIR not in sys.path:
    sys.path.insert(0, _DUB_GEN_DIR)

from config import AppConfig
from core.dub_pipeline import make_pipeline_config


def test_make_pipeline_config_basic():
    app_cfg = AppConfig()
    cfg = make_pipeline_config(
        video_url="https://www.youtube.com/watch?v=abc123",
        target_lang="en",
        output_dir="/tmp/test_output",
        app_config=app_cfg,
    )
    assert cfg.youtube_url == "https://www.youtube.com/watch?v=abc123"
    assert cfg.target_lang == "en"
    assert cfg.output_dir == "/tmp/test_output"
    assert cfg.translation_backend == "nllb"
    assert cfg.tts_backend == "piper"
    assert cfg.piper_voice == "en_US-ryan-high"


def test_make_pipeline_config_custom_backend():
    app_cfg = AppConfig(translation_backend="ollama", tts_backend="chatterbox")
    cfg = make_pipeline_config(
        video_url="https://youtube.com/watch?v=x",
        target_lang="es",
        output_dir="/tmp/x",
        app_config=app_cfg,
    )
    assert cfg.translation_backend == "ollama"
    assert cfg.tts_backend == "chatterbox"
    assert cfg.target_lang == "es"


def test_make_pipeline_config_whisper_settings():
    app_cfg = AppConfig(whisper_model="small", whisper_device="mps")
    cfg = make_pipeline_config(
        video_url="https://youtube.com/watch?v=y",
        target_lang="fr",
        output_dir="/tmp/y",
        app_config=app_cfg,
    )
    assert cfg.whisper_model == "small"
    assert cfg.whisper_device == "mps"
