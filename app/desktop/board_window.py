"""独立棋艺对弈窗口（五子棋 / 围棋 / 国际象棋 / 中国象棋，可自由拖拽缩放并与桌宠实时联动）."""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, QUrl
from PySide6.QtGui import QColor, QCloseEvent
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget


class BoardWindow(QWidget):
    DEFAULT_WIDTH = 1000
    DEFAULT_HEIGHT = 710

    def __init__(self, base_url: str) -> None:
        super().__init__(None)
        self._base_url = base_url.rstrip("/")
        self._page_ready = False
        self._positioned_once = False

        self.setWindowTitle("YuiDesk 棋艺对弈")
        self.setWindowFlags(Qt.WindowType.Window)
        self.setMinimumSize(780, 560)
        self.resize(self.DEFAULT_WIDTH, self.DEFAULT_HEIGHT)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._view = QWebEngineView(self)
        self._view.page().setBackgroundColor(QColor("#F6F3EE"))
        self._view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
        )
        self._view.loadFinished.connect(lambda _ok: setattr(self, "_page_ready", True))
        self._view.setUrl(QUrl(self._base_url + "/board"))
        layout.addWidget(self._view)

    def _center_on_screen(self) -> None:
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else QRect(0, 0, 1920, 1080)
        w = min(self.width(), max(780, avail.width() - 40))
        h = min(self.height(), max(560, avail.height() - 40))
        self.resize(w, h)
        # 略微偏左摆放，方便右侧桌宠保持可见并实时展示思考/欢呼动画
        tx = max(avail.left() + 16, avail.center().x() - w // 2 - 40)
        ty = max(avail.top() + 16, avail.center().y() - h // 2)
        self.move(tx, ty)

    def refresh(self) -> None:
        if self._page_ready:
            self._view.page().runJavaScript("window.refreshBoardMeta && window.refreshBoardMeta();")

    def show_window(self) -> None:
        if not self._positioned_once:
            self._center_on_screen()
            self._positioned_once = True
        self.show()
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()
        self.refresh()

    def hide_window(self) -> None:
        self.hide()

    def toggle_window(self) -> None:
        if self.isVisible() and not self.isMinimized():
            self.hide_window()
        else:
            self.show_window()

    def closeEvent(self, event: QCloseEvent) -> None:  # type: ignore[override]
        event.ignore()
        self.hide_window()
