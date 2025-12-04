"""PyQt main window hosting controls for server/client communication."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QCloseEvent, QFont
from PyQt5.QtWidgets import (
    QAction,
    QApplication,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollBar,
    QStatusBar,
    QToolBar,
    QWidget,
)

from ui.qt_controller import QtController

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5000


ClientInfoDict = Dict[str, Any]


class MainWindow(QMainWindow):
    """Single window UI for interacting with the communication service."""

    def __init__(self, controller: QtController, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.current_mode = "client"
        self._client_cache: list[ClientInfoDict] = []

        self.setWindowTitle("Communication Control Center")
        self.resize(900, 600)
        self._base_font = QFont("Microsoft YaHei", 11)
        self.setFont(self._base_font)

        self._build_menu()
        self._build_toolbar()
        self._build_central_widget()
        self._bind_controller_signals()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_menu(self) -> None:
        menu_bar = self.menuBar()
        if menu_bar is None:
            raise RuntimeError("Main window missing menu bar instance")
        mode_menu: Optional[QMenu] = menu_bar.addMenu("模式切换")
        if mode_menu is None:
            raise RuntimeError("Failed to create mode menu")

        server_action = QAction("Server 模式", self)
        client_action = QAction("Client 模式", self)
        server_action.triggered.connect(lambda: self._switch_mode("server"))
        client_action.triggered.connect(lambda: self._switch_mode("client"))
        mode_menu.addAction(server_action)
        mode_menu.addAction(client_action)

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Controls", self)
        self.addToolBar(toolbar)
        self.status_bar = QStatusBar(self)
        self.setStatusBar(self.status_bar)

        self.mode_label = QLabel("当前模式：Client", self)
        toolbar.addWidget(self.mode_label)

        self.start_button = QPushButton("启动", self)
        self.stop_button = QPushButton("停止", self)
        toolbar.addWidget(self.start_button)
        toolbar.addWidget(self.stop_button)
        self.stop_button.setEnabled(False)

        self.start_button.clicked.connect(self._on_start_clicked)
        self.stop_button.clicked.connect(self._on_stop_clicked)

    def _build_central_widget(self) -> None:
        central = QWidget(self)
        layout = QGridLayout(central)

        # Connection config
        connection_box = QGroupBox("连接配置", self)
        connection_layout = QGridLayout(connection_box)

        self.host_input = QLineEdit(DEFAULT_HOST, self)
        self.port_input = QLineEdit(str(DEFAULT_PORT), self)

        connection_layout.addWidget(QLabel("Host:"), 0, 0)
        connection_layout.addWidget(self.host_input, 0, 1)
        connection_layout.addWidget(QLabel("Port:"), 0, 2)
        connection_layout.addWidget(self.port_input, 0, 3)

        # Clients list
        self.client_selector = QComboBox(self)
        self.client_selector.addItem("<所有客户端>", None)
        connection_layout.addWidget(QLabel("目标客户端:"), 1, 0)
        connection_layout.addWidget(self.client_selector, 1, 1, 1, 3)

        self.nickname_input = QLineEdit(self)
        self.nickname_input.setPlaceholderText("输入新的昵称")
        self.nickname_button = QPushButton("更新昵称", self)
        nickname_row = QHBoxLayout()
        nickname_row.addWidget(QLabel("昵称:"))
        nickname_row.addWidget(self.nickname_input)
        nickname_row.addWidget(self.nickname_button)
        connection_layout.addLayout(nickname_row, 2, 0, 1, 4)

        layout.addWidget(connection_box, 0, 0)

        # Logs
        log_box = QGroupBox("聊天记录", self)
        log_layout = QHBoxLayout(log_box)
        self.log_view = QPlainTextEdit(self)
        self.log_view.setReadOnly(True)
        self.log_view.setStyleSheet(
            "QPlainTextEdit { background-color: #1e1e1e; color: white; font-weight: bold; border: 1px solid #3c3c3c; }"
        )
        log_layout.addWidget(self.log_view)
        layout.addWidget(log_box, 1, 0)

        # Input
        input_box = QGroupBox("发送消息", self)
        input_layout = QHBoxLayout(input_box)
        self.input_field = QLineEdit(self)
        self.input_field.setStyleSheet(
            "QLineEdit { background-color: #1e1e1e; color: white; font-weight: bold; border: 1px solid #3c3c3c; padding: 6px; }"
        )
        self.send_button = QPushButton("发送", self)
        input_layout.addWidget(self.input_field)
        input_layout.addWidget(self.send_button)
        layout.addWidget(input_box, 2, 0)

        self.setCentralWidget(central)

        self.input_field.returnPressed.connect(self._on_send_clicked)
        self.send_button.clicked.connect(self._on_send_clicked)
        self.nickname_button.clicked.connect(self._on_update_nickname_clicked)

    def _bind_controller_signals(self) -> None:
        self.controller.log_message.connect(self._append_log)
        self.controller.status_message.connect(self._show_status)
        self.controller.error_message.connect(self._show_error)
        self.controller.client_list_changed.connect(self._update_client_list)

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------
    def _switch_mode(self, mode: str) -> None:
        if mode == self.current_mode:
            return
        self.current_mode = mode
        self.mode_label.setText(f"当前模式：{mode.capitalize()}")
        self.status_bar.showMessage(f"切换到 {mode} 模式", 2000)
        self._append_log(f"切换到 {mode} 模式")

    def _on_start_clicked(self) -> None:
        host = self.host_input.text().strip()
        port = int(self.port_input.text() or DEFAULT_PORT)
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        if self.current_mode == "server":
            self.controller.start_server(host, port)
        else:
            self.controller.start_client(host, port)

    def _on_stop_clicked(self) -> None:
        self.controller.stop()
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self._append_log("已停止通信会话")

    def _on_send_clicked(self) -> None:
        text = self.input_field.text().strip()
        if not text:
            return
        target = None
        broadcast = True
        if self.client_selector.currentIndex() > 0:
            target = self.client_selector.currentData()
            broadcast = False
        self.controller.send_message(text, target=target, broadcast=broadcast)
        if not broadcast and target:
            recipient_label = self.client_selector.currentText()
            self._append_log(f"[我 -> {recipient_label}] {text}")
        self.input_field.clear()

    def closeEvent(self, a0: Optional[QCloseEvent]) -> None:  # noqa: N802
        self.controller.stop()
        super().closeEvent(a0)

    def _on_update_nickname_clicked(self) -> None:
        nickname = self.nickname_input.text().strip()
        if not nickname:
            self._show_error("昵称不能为空")
            return
        target: Optional[str] = None
        if self.current_mode == "server" and self.client_selector.currentIndex() > 0:
            target = self.client_selector.currentData()
        self.controller.update_nickname(nickname, target=target)
        if target is None:
            self._append_log(f"已更新本地昵称为 {nickname}")

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------
    def _append_log(self, text: str) -> None:
        timestamp = time.strftime("%H:%M:%S")
        self.log_view.appendPlainText(f"[{timestamp}] {text}")
        scrollbar: Optional[QScrollBar] = self.log_view.verticalScrollBar()
        if scrollbar is not None:
            scrollbar.setValue(scrollbar.maximum())

    def resizeEvent(self, a0) -> None:  # noqa: N802
        self._adjust_font_sizes()
        super().resizeEvent(a0)

    def _adjust_font_sizes(self) -> None:
        width = max(self.width(), 600)
        point_size = int(width / 60)
        font = QFont(self._base_font)
        font.setPointSize(point_size)
        self.setFont(font)

    def _show_status(self, text: str) -> None:
        self.status_bar.showMessage(text, 5000)
        self._append_log(f"状态: {text}")

    def _show_error(self, text: str) -> None:
        QMessageBox.warning(self, "错误", text)
        self._append_log(f"错误: {text}")

    def _update_client_list(self, clients: list[ClientInfoDict]) -> None:
        self.client_selector.blockSignals(True)
        self.client_selector.clear()
        self.client_selector.addItem("<所有客户端>", None)
        self._client_cache = list(clients)
        for info in clients:
            client_id = info.get("client_id", "")
            nickname = info.get("nickname") or client_id
            if not client_id:
                continue
            label = nickname
            if nickname != client_id:
                label = f"{nickname} ({client_id})"
            self.client_selector.addItem(label, client_id)
        self.client_selector.blockSignals(False)