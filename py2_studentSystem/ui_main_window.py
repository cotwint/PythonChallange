from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from database import DatabaseManager
from ui_student_dialog import StudentDialog


class MainWindow(QMainWindow):
    """Primary application window for the student management system."""

    SEARCH_FIELDS = [
        ("姓名", "name"),
        ("学号", "id"),
        ("班级", "class_name"),
    ]

    def __init__(self, db_path: str | Path = "students.db") -> None:
        super().__init__()
        self.db_manager = DatabaseManager(db_path)
        self.setWindowTitle("学生管理系统")
        self.resize(1100, 640)
        self._current_order_by = "id"
        self._current_descending = False
        self._build_ui()
        self._load_students()

    def closeEvent(self, event):  # noqa: N802 - Qt naming convention
        self.db_manager.close()
        super().closeEvent(event)

    # UI BUILDING
    def _build_ui(self) -> None:
        self._build_toolbar()
        self._build_search_area()
        self._build_table()
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.addLayout(self.search_layout)
        layout.addWidget(self.table)
        self.setCentralWidget(central_widget)

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, toolbar)

        add_button = QPushButton("添加学生")
        add_button.clicked.connect(self._handle_add_student)
        edit_button = QPushButton("编辑")
        edit_button.clicked.connect(self._handle_edit_student)
        delete_button = QPushButton("删除")
        delete_button.clicked.connect(self._handle_delete_student)
        refresh_button = QPushButton("刷新")
        refresh_button.clicked.connect(lambda: self._load_students())
        export_button = QPushButton("导出 CSV")
        export_button.clicked.connect(self._handle_export_csv)

        for btn in (add_button, edit_button, delete_button, refresh_button, export_button):
            toolbar.addWidget(btn)

    def _build_search_area(self) -> None:
        self.search_layout = QHBoxLayout()
        self.search_field_combo = QComboBox()
        for label, field in self.SEARCH_FIELDS:
            self.search_field_combo.addItem(label, field)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入关键字")
        search_button = QPushButton("搜索")
        search_button.clicked.connect(self._handle_search)
        reset_button = QPushButton("重置")
        reset_button.clicked.connect(self._handle_reset)

        self.search_layout.addWidget(QLabel("搜索："))
        self.search_layout.addWidget(self.search_input)
        self.search_layout.addWidget(self.search_field_combo)
        self.search_layout.addWidget(search_button)
        self.search_layout.addWidget(reset_button)
        self.search_layout.addStretch(1)

    def _build_table(self) -> None:
        self.table = QTableWidget()
        self.table.setColumnCount(len(DatabaseManager.COLUMN_NAMES))
        self.table.setHorizontalHeaderLabels(
            ["学号", "姓名", "性别", "年龄", "班级", "电话", "地址", "入学日期"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.cellDoubleClicked.connect(lambda *_: self._handle_edit_student())
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().sectionClicked.connect(self._handle_header_sort)

    # DATA LOADING & RENDERING
    def _load_students(
        self,
        rows: Optional[List[Dict]] = None,
        order_by: Optional[str] = None,
        descending: Optional[bool] = None,
    ) -> None:
        if order_by is not None:
            self._current_order_by = order_by
        if descending is not None:
            self._current_descending = descending
        if rows is None:
            rows = self.db_manager.get_all_students(
                order_by=self._current_order_by, descending=self._current_descending
            )
        self.table.setRowCount(len(rows))
        for row_index, student in enumerate(rows):
            for col_index, column_name in enumerate(DatabaseManager.COLUMN_NAMES):
                item = QTableWidgetItem(str(student.get(column_name, "")))
                item.setData(Qt.ItemDataRole.UserRole, student.get("id"))
                self.table.setItem(row_index, col_index, item)
        self.status_bar.showMessage(f"当前共 {len(rows)} 条记录", 5000)

    def _get_selected_student_ids(self) -> List[int]:
        selection = self.table.selectionModel().selectedRows()
        ids: List[int] = []
        for model_index in selection:
            item = self.table.item(model_index.row(), 0)
            if item is None:
                continue
            student_id = item.data(Qt.ItemDataRole.UserRole)
            if student_id is not None:
                ids.append(int(student_id))
        return ids

    # EVENT HANDLERS
    def _handle_add_student(self) -> None:
        dialog = StudentDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                data = dialog.get_data()
            except ValueError:
                return
            self.db_manager.add_student(data)
            self._load_students()

    def _handle_edit_student(self) -> None:
        selected_ids = self._get_selected_student_ids()
        if not selected_ids:
            QMessageBox.information(self, "提示", "请先选择要编辑的学生")
            return
        student_id = selected_ids[0]
        data = self.db_manager.get_student(student_id)
        dialog = StudentDialog(self, data)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                updated_data = dialog.get_data()
            except ValueError:
                return
            self.db_manager.update_student(student_id, updated_data)
            self._load_students()

    def _handle_delete_student(self) -> None:
        student_ids = self._get_selected_student_ids()
        if not student_ids:
            QMessageBox.information(self, "提示", "请先选择要删除的学生")
            return
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定删除选中的 {len(student_ids)} 名学生吗？",
            QMessageBox.StandardButton.Yes,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db_manager.delete_students(student_ids)
            self._load_students()

    def _handle_search(self) -> None:
        keyword = self.search_input.text().strip()
        field = self.search_field_combo.currentData()
        if not keyword:
            QMessageBox.information(self, "提示", "请输入搜索关键字")
            return
        rows = self.db_manager.search_students(keyword, field)
        self._load_students(rows=rows)

    def _handle_reset(self) -> None:
        self.search_input.clear()
        self._load_students(order_by="id", descending=False)

    def _handle_header_sort(self, logical_index: int) -> None:
        column = DatabaseManager.COLUMN_NAMES[logical_index]
        descending = (
            not self._current_descending if column == self._current_order_by else False
        )
        rows = self.db_manager.get_all_students(order_by=column, descending=descending)
        self._load_students(rows=rows, order_by=column, descending=descending)

    def _handle_export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "导出 CSV", "students.csv", "CSV Files (*.csv)")
        if not path:
            return
        rows = []
        for row_index in range(self.table.rowCount()):
            row_data = {}
            for col_index, column_name in enumerate(DatabaseManager.COLUMN_NAMES):
                item = self.table.item(row_index, col_index)
                row_data[column_name] = item.text() if item else ""
            rows.append(row_data)
        output_path = self.db_manager.export_students(rows, Path(path))
        QMessageBox.information(self, "提示", f"数据已导出到 {output_path}")
