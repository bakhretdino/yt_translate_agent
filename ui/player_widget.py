import mpv
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QSlider, QLabel,
)
from PySide6.QtCore import Qt, QTimer


class PlayerWidget(QWidget):
    """Embeds an mpv player window inside a Qt widget."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_NativeWindow, True)
        self._player: mpv.MPV | None = None
        self._duration: float = 0.0
        self._seeking = False

        # Controls bar
        self._play_btn = QPushButton("▶")
        self._play_btn.setFixedWidth(40)
        self._play_btn.clicked.connect(self.toggle_play_pause)

        self._seek_slider = QSlider(Qt.Horizontal)
        self._seek_slider.setRange(0, 1000)
        self._seek_slider.sliderPressed.connect(self._on_slider_pressed)
        self._seek_slider.sliderReleased.connect(self._on_slider_released)

        self._time_label = QLabel("0:00 / 0:00")

        controls = QHBoxLayout()
        controls.addWidget(self._play_btn)
        controls.addWidget(self._seek_slider)
        controls.addWidget(self._time_label)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addStretch(1)  # mpv renders into the stretch area
        layout.addLayout(controls)

        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._update_position)

    def showEvent(self, event):
        super().showEvent(event)
        if self._player is None:
            self._player = mpv.MPV(
                wid=str(int(self.winId())),
                ytdl=True,
                input_default_bindings=True,
                input_vo_keyboard=True,
            )
            self._player.observe_property("duration", self._on_duration)

    def _on_duration(self, name, value):
        if value:
            self._duration = float(value)

    def _update_position(self):
        if self._player is None or self._seeking:
            return
        pos = self._player.time_pos or 0.0
        dur = self._duration or 1.0
        self._seek_slider.setValue(int(pos / dur * 1000))
        self._time_label.setText(f"{_fmt(pos)} / {_fmt(self._duration)}")

    def _on_slider_pressed(self):
        self._seeking = True

    def _on_slider_released(self):
        if self._player and self._duration:
            target = self._seek_slider.value() / 1000.0 * self._duration
            self._player.seek(target, reference="absolute")
        self._seeking = False

    def load_url(self, url: str):
        if self._player is None:
            return
        self._player.play(url)
        self._timer.start()
        self._play_btn.setText("⏸")

    def toggle_play_pause(self):
        if self._player is None:
            return
        self._player.pause = not self._player.pause
        self._play_btn.setText("▶" if self._player.pause else "⏸")

    def add_subtitle(self, path: str):
        """Add a local .srt file and make it the active subtitle track."""
        if self._player:
            self._player.sub_add(path, "select")

    def set_dubbed_audio(self, path: str):
        """Add a local .wav dubbed audio file and switch to it."""
        if self._player:
            self._player.audio_add(path, "select")

    def seek(self, seconds: float):
        if self._player:
            self._player.seek(seconds, reference="absolute")


def _fmt(seconds: float) -> str:
    s = int(seconds)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"
