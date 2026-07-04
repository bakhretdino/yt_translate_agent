from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QLabel,
)
from PySide6.QtCore import Qt, Signal, QThread, QObject
from core.youtube import search, VideoResult


class _SearchWorker(QObject):
    results_ready = Signal(list)  # list[VideoResult]
    error = Signal(str)

    def __init__(self, query: str):
        super().__init__()
        self._query = query

    def run(self):
        try:
            results = search(self._query)
            self.results_ready.emit(results)
        except Exception as e:
            self.error.emit(str(e))


class SearchPanel(QWidget):
    video_selected = Signal(VideoResult)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(320)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search YouTube…")
        self._search_input.returnPressed.connect(self._do_search)

        self._search_btn = QPushButton("Search")
        self._search_btn.clicked.connect(self._do_search)

        top = QHBoxLayout()
        top.addWidget(self._search_input)
        top.addWidget(self._search_btn)

        self._status = QLabel("")
        self._list = QListWidget()
        self._list.itemDoubleClicked.connect(self._on_item_double_clicked)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self._status)
        layout.addWidget(self._list)

        self._results: list[VideoResult] = []
        self._thread: QThread | None = None

    def _do_search(self):
        query = self._search_input.text().strip()
        if not query:
            return
        self._status.setText("Searching…")
        self._list.clear()
        self._results = []
        self._search_btn.setEnabled(False)

        self._thread = QThread()
        self._worker = _SearchWorker(query)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.results_ready.connect(self._on_results)
        self._worker.error.connect(self._on_error)
        self._worker.results_ready.connect(self._thread.quit)
        self._worker.error.connect(self._thread.quit)
        self._thread.start()

    def _on_results(self, results: list):
        self._results = results
        self._list.clear()
        for r in results:
            mins, secs = divmod(r.duration, 60)
            label = f"{r.title}  [{mins}:{secs:02d}]"
            item = QListWidgetItem(label)
            self._list.addItem(item)
        self._status.setText(f"{len(results)} results")
        self._search_btn.setEnabled(True)

    def _on_error(self, msg: str):
        self._status.setText(f"Error: {msg}")
        self._search_btn.setEnabled(True)

    def _on_item_double_clicked(self, item: QListWidgetItem):
        idx = self._list.row(item)
        if 0 <= idx < len(self._results):
            self.video_selected.emit(self._results[idx])
