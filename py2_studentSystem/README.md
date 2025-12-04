# 学生管理系统

基于 **Python + PySide6 + SQLite** 的学生信息管理桌面应用，支持增删改查、排序、搜索及 CSV 导出功能。

## 功能特性
- QTableWidget 展示学生数据，支持表头排序、双击编辑、行高亮与多选删除。
- 添加、编辑学生信息对话框，带表单校验与日期选择器。
- 按姓名/学号/班级模糊搜索，支持重置回全部数据。
- CSV 导出当前列表数据。
- 首次启动自动创建 `students.db` 并写入示例数据。

## 快速开始
```bash
# 使用 uv/pip/poetry 均可，这里以 uv 为例
uv sync
python -m py2.main
```
或直接：
```bash
pip install -r requirements.txt
python main.py
```

## 目录结构
```
py2/
├── database.py          # SQLite 封装（DatabaseManager）
├── main.py              # 程序入口
├── models.py            # Student 数据模型
├── ui_main_window.py    # 主窗口实现
├── ui_student_dialog.py # 学生信息对话框
├── requirements.txt     # 依赖列表
└── students.db          # 运行时生成
```
