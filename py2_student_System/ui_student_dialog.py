from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QSpinBox,
)


class StudentDialog(QDialog):
    """Dialog used for both adding and editing a student."""

    def __init__(self, parent=None, data: Optional[Dict] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("学生信息")
        self.data = data or {}
        self._build_ui()
        if data:
            self._populate_fields(data)

    def _build_ui(self) -> None:
        layout = QFormLayout(self)

        self.name_input = QLineEdit()
        self.gender_input = QComboBox()
        self.gender_input.addItems(["", "男", "女"])
        self.age_input = QSpinBox()
        self.age_input.setRange(1, 120)
        self.class_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.address_input = QLineEdit()
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())

        layout.addRow("姓名*", self.name_input)
        layout.addRow("性别", self.gender_input)
        layout.addRow("年龄", self.age_input)
        layout.addRow("班级", self.class_input)
        layout.addRow("电话", self.phone_input)
        layout.addRow("地址", self.address_input)
        layout.addRow("入学日期", self.date_input)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addRow(self.buttons)

    def _populate_fields(self, data: Dict) -> None:
        self.name_input.setText(data.get("name", ""))
        self.gender_input.setCurrentText(data.get("gender", ""))
        age = data.get("age") or 18
        self.age_input.setValue(int(age))
        self.class_input.setText(data.get("class_name", ""))
        self.phone_input.setText(data.get("phone", ""))
        self.address_input.setText(data.get("address", ""))
        date_str = data.get("enrollment_date") or QDate.currentDate().toString("yyyy-MM-dd")
        try:
            qdate = QDate.fromString(date_str, "yyyy-MM-dd")
        except ValueError:
            qdate = QDate.currentDate()
        if not qdate.isValid():
            qdate = QDate.currentDate()
        self.date_input.setDate(qdate)

    def _validate(self) -> bool:
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "提示", "姓名为必填项")
            return False
        return True

    def get_data(self) -> Dict:
        if not self._validate():
            raise ValueError("Invalid form data")
        result = {
            "name": self.name_input.text().strip(),
            "gender": self.gender_input.currentText(),
            "age": self.age_input.value(),
            "class_name": self.class_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "address": self.address_input.text().strip(),
            "enrollment_date": self.date_input.date().toString("yyyy-MM-dd"),
        }
        return result
