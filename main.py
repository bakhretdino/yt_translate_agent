import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from ui.player_widget import PlayerWidget


def main():
    app = QApplication(sys.argv)
    win = QMainWindow()
    win.setWindowTitle("YT Translate Agent")
    win.resize(1000, 600)
    player = PlayerWidget()
    win.setCentralWidget(player)
    win.show()
    # Test: load a YouTube video
    player.load_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
