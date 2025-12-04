from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence


class DatabaseManager:
    """Encapsulates all SQLite access for the student management system."""

    TABLE_NAME = "students"
    COLUMN_NAMES = [
        "id",
        "name",
        "gender",
        "age",
        "class_name",
        "phone",
        "address",
        "enrollment_date",
    ]
    ORDERABLE_FIELDS = set(COLUMN_NAMES)

    def __init__(self, db_path: str | Path = "students.db") -> None:
        self.db_path = Path(db_path)
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        self.create_table()
        self._ensure_seed_data()

    def create_table(self) -> None:
        query = f"""
        CREATE TABLE IF NOT EXISTS {self.TABLE_NAME} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            gender TEXT,
            age INTEGER,
            class_name TEXT,
            phone TEXT,
            address TEXT,
            enrollment_date TEXT
        )
        """
        with self.connection:
            self.connection.execute(query)

    def _ensure_seed_data(self) -> None:
        with self.connection:
            cursor = self.connection.execute(
                f"SELECT COUNT(*) AS total FROM {self.TABLE_NAME}"
            )
            total = cursor.fetchone()["total"]
        if total:
            return
        sample_students = [
            {
                "name": "张三",
                "gender": "男",
                "age": 20,
                "class_name": "计科 1 班",
                "phone": "13800000001",
                "address": "北京市朝阳区",
                "enrollment_date": "2022-09-01",
            },
            {
                "name": "李四",
                "gender": "女",
                "age": 21,
                "class_name": "计科 2 班",
                "phone": "13800000002",
                "address": "上海市浦东新区",
                "enrollment_date": "2021-09-01",
            },
            {
                "name": "王五",
                "gender": "男",
                "age": 19,
                "class_name": "软件 1 班",
                "phone": "13800000003",
                "address": "广州市天河区",
                "enrollment_date": "2023-09-01",
            },
        ]
        for student in sample_students:
            self.add_student(student)

    def add_student(self, data: Dict[str, Any]) -> int:
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        query = f"INSERT INTO {self.TABLE_NAME} ({columns}) VALUES ({placeholders})"
        with self.connection:
            cursor = self.connection.execute(query, tuple(data.values()))
        last_row_id = cursor.lastrowid
        if last_row_id is None:
            msg = "Failed to retrieve inserted student id."
            raise RuntimeError(msg)
        return int(last_row_id)

    def delete_students(self, student_ids: Iterable[int]) -> int:
        ids = list(student_ids)
        if not ids:
            return 0
        placeholder = ", ".join(["?"] * len(ids))
        query = f"DELETE FROM {self.TABLE_NAME} WHERE id IN ({placeholder})"
        with self.connection:
            cursor = self.connection.execute(query, ids)
        return cursor.rowcount

    def update_student(self, student_id: int, data: Dict[str, Any]) -> int:
        if not data:
            return 0
        assignments = ", ".join([f"{key} = ?" for key in data])
        query = f"UPDATE {self.TABLE_NAME} SET {assignments} WHERE id = ?"
        params = list(data.values()) + [student_id]
        with self.connection:
            cursor = self.connection.execute(query, params)
        return cursor.rowcount

    def _fetch_students(
        self,
        where_clause: str = "",
        params: Sequence[Any] | None = None,
        order_by: str = "id",
        descending: bool = False,
    ) -> List[Dict[str, Any]]:
        if order_by not in self.ORDERABLE_FIELDS:
            order_by = "id"
        direction = "DESC" if descending else "ASC"
        query = f"SELECT * FROM {self.TABLE_NAME}"
        if where_clause:
            query += f" WHERE {where_clause}"
        query += f" ORDER BY {order_by} {direction}"
        cursor = self.connection.execute(query, params or [])
        rows = [dict(row) for row in cursor.fetchall()]
        return rows

    def get_all_students(
        self, order_by: str = "id", descending: bool = False
    ) -> List[Dict[str, Any]]:
        return self._fetch_students(order_by=order_by, descending=descending)

    def get_student(self, student_id: int) -> Dict[str, Any] | None:
        rows = self._fetch_students("id = ?", (student_id,))
        return rows[0] if rows else None

    def search_students(
        self,
        keyword: str,
        field: str = "name",
        order_by: str = "id",
        descending: bool = False,
    ) -> List[Dict[str, Any]]:
        if field not in self.ORDERABLE_FIELDS:
            field = "name"
        where_clause = f"{field} LIKE ?"
        params = (f"%{keyword}%",)
        return self._fetch_students(where_clause, params, order_by, descending)

    def export_students(self, rows: Sequence[Dict[str, Any]], output_path: Path) -> Path:
        output_path = Path(output_path)
        if not rows:
            rows = self.get_all_students()
        with output_path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=self.COLUMN_NAMES)
            writer.writeheader()
            for row in rows:
                writer.writerow({key: row.get(key, "") for key in self.COLUMN_NAMES})
        return output_path

    def close(self) -> None:
        self.connection.close()
