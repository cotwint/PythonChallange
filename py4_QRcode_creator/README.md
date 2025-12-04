## QR Code Generator

Modern desktop QR code toolkit built with CustomTkinter. Features QR creation, beautification, decoding, history tracking, and configuration persistence.

### Requirements
- Python 3.11+
- [uv](https://github.com/astral-sh/uv)
- System dependencies for `pyzbar`/zbar (refer to platform docs)

### Setup
```bash
uv sync
```

### Run
```bash
uv run qrcode-generator
```

### Test
```bash
uv run pytest
```

### Key Features
- URL, text, WiFi, vCard, email, SMS, phone, geo templates
- Error correction and sizing controls
- Gradient and logo overlay styling
- Decode from files or clipboard
- History with favorites, search, cleanup
- Settings page with theme and output directory
- 全中文界面说明，新手友好
- 导出尺寸滑杆，实时调整二维码像素大小

### Project Layout
```
src/qrcode_generator/
├── app.py             # CustomTkinter GUI
├── beautify.py        # Styling helpers (gradient, logo, borders)
├── config.py          # Persistent configuration
├── decoder.py         # Pyzbar powered decoding
├── generator.py       # QR creation logic
├── history.py         # JSON backed history manager
├── templates.py       # Data templates (vCard, WiFi...)
├── utils.py           # Shared helpers
└── __main__.py        # Entry point
```

Persisted files live in `data/` (history/config) and generated assets default to `output/`.
