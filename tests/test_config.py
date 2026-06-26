from config import AppConfig
from pathlib import Path

def test_app_config_defaults():
    cfg = AppConfig()
    assert cfg.translation_backend == "nllb"
    assert cfg.tts_backend == "piper"
    assert cfg.whisper_model == "medium"
    assert cfg.whisper_device == "cpu"
    assert "yt_translate_agent" in cfg.cache_dir

def test_app_config_cache_dir_is_absolute():
    cfg = AppConfig()
    assert Path(cfg.cache_dir).is_absolute()
