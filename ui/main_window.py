from PySide6.QtWidgets import QMainWindow, QWidget, QSplitter, QVBoxLayout
from PySide6.QtCore import Qt
from ui.search_panel import SearchPanel
from ui.player_widget import PlayerWidget
from core.youtube import VideoResult


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YT Translate Agent")
        self.resize(1280, 720)

        self._search_panel = SearchPanel()
        self._player = PlayerWidget()

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._search_panel)
        splitter.addWidget(self._player)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        self.setCentralWidget(splitter)

        self._search_panel.video_selected.connect(self._on_video_selected)
        self._current_video: VideoResult | None = None

    def _on_video_selected(self, result: VideoResult):
        self._current_video = result
        self._player.load_url(result.url)
