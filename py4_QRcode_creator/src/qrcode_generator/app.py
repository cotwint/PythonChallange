from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable

import customtkinter as ctk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageTk

from .beautify import QRStyle, GradientType, add_logo, apply_gradient, apply_style
from .config import AppConfig, ConfigManager
from .decoder import decode_from_clipboard, decode_from_file, DecodedResult
from .generator import ErrorCorrection, QRCodeGenerator, QRConfig
from .history import HistoryItem, HistoryManager
from .templates import EmailData, GeoData, SMSData, TemplateType, VCardData, WiFiData
from .utils import copy_to_clipboard, ensure_dir, generate_id


THEME_CHOICES = {"浅色模式": "light", "深色模式": "dark"}
DEFAULT_QR_SIZE = 512
HEADER_FONT = ("Microsoft YaHei UI", 16, "bold")
SUBHEADER_FONT = ("Microsoft YaHei UI", 13, "bold")
NORMAL_FONT = ("Microsoft YaHei UI", 12)
SMALL_FONT = ("Microsoft YaHei UI", 11)

COLOR_PRESETS = [
    "#000000",
    "#1D3557",
    "#457B9D",
    "#2A9D8F",
    "#E76F51",
    "#F4A261",
    "#E9C46A",
    "#F1FAEE",
    "#FFFFFF",
    "#8ECAE6",
    "#8338EC",
    "#FF006E",
]


class QRCodeApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.config_manager = ConfigManager()
        self.app_config = self.config_manager.load()
        self.history_manager = HistoryManager(max_items=self.app_config.max_history_items)
        self.generator = QRCodeGenerator(QRConfig.from_app_config(self.app_config))

        ctk.set_appearance_mode(self.app_config.theme)
        ctk.set_default_color_theme("blue")

        self.title("二维码创作工具")
        self.geometry(f"{self.app_config.window_width}x{self.app_config.window_height}")

        self.current_image: Image.Image | None = None
        self.preview_photo: ImageTk.PhotoImage | None = None
        self.current_payload: str = ""
        self.logo_path: Path | None = None
        self.theme_value = self.app_config.theme
        self.qr_size_var = ctk.IntVar(value=DEFAULT_QR_SIZE)
        self.qr_size_text = ctk.StringVar(value=f"{DEFAULT_QR_SIZE} 像素")
        self.theme_display_var = ctk.StringVar(value=self._theme_label(self.theme_value))
        self.fill_color_var = ctk.StringVar(value="#000000")
        self.back_color_var = ctk.StringVar(value="#FFFFFF")

        self._build_layout()
        self._bind_shortcuts()

    # region layout
    def _build_layout(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self._build_generate_tab()
        self._build_decode_tab()
        self._build_history_tab()
        self._build_settings_tab()

    def _build_generate_tab(self) -> None:
        # Initialize variables that were previously attached to widgets
        self.template_var = ctk.StringVar(value=TemplateType.URL.value)
        self.box_size_var = ctk.IntVar(value=self.app_config.default_box_size)

        tab = self.tabview.add("生成")
        tab.columnconfigure(0, weight=2)  # Input
        tab.columnconfigure(1, weight=3)  # Settings
        tab.columnconfigure(2, weight=4)  # Preview (Larger)
        tab.rowconfigure(0, weight=1)

        # === Left: Input Area ===
        input_frame = ctk.CTkFrame(tab, fg_color="transparent")
        input_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=10)
        input_frame.columnconfigure(0, weight=1)
        input_frame.rowconfigure(1, weight=1)

        # 1. Quick Templates (Moved to top)
        ctk.CTkLabel(input_frame, text="快速模板", font=SUBHEADER_FONT).grid(row=0, column=0, sticky="w", padx=5, pady=(0, 5))
        shortcuts_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        shortcuts_frame.grid(row=1, column=0, sticky="new", padx=0, pady=(0, 10))
        shortcuts_frame.columnconfigure((0, 1), weight=1)

        for idx, template in enumerate(TemplateType):
            btn = ctk.CTkButton(
                shortcuts_frame,
                text=template.value,
                font=SMALL_FONT,
                height=32,
                fg_color="transparent",
                border_width=1,
                text_color=("gray10", "gray90"),
                command=lambda tt=template: self._insert_template(tt),
            )
            btn.grid(row=idx // 2, column=idx % 2, padx=3, pady=3, sticky="ew")

        # 2. Content Input
        ctk.CTkLabel(input_frame, text="内容输入", font=SUBHEADER_FONT).grid(row=2, column=0, sticky="w", padx=5, pady=(10, 5))
        self.data_text = ctk.CTkTextbox(input_frame, font=NORMAL_FONT, wrap="word")
        self.data_text.grid(row=3, column=0, sticky="nsew", padx=0, pady=0)
        self.data_text.insert("1.0", "https://example.com")

        # === Middle: Settings Area (Compact, No Scroll) ===
        settings_frame = ctk.CTkFrame(tab, fg_color="transparent") # Removed ScrollableFrame
        settings_frame.grid(row=0, column=1, sticky="nsew", pady=10, padx=10)
        settings_frame.columnconfigure((0, 1), weight=1)

        # Group 1: Basic Style
        ctk.CTkLabel(settings_frame, text="样式设置", font=SUBHEADER_FONT).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        
        # Row 1: Error Correction & Style
        ctk.CTkLabel(settings_frame, text="纠错等级", font=SMALL_FONT).grid(row=1, column=0, sticky="w", padx=5)
        ctk.CTkLabel(settings_frame, text="点阵样式", font=SMALL_FONT).grid(row=1, column=1, sticky="w", padx=5)
        
        self.error_correction_var = ctk.StringVar(value=self.app_config.default_error_correction)
        ctk.CTkOptionMenu(
            settings_frame,
            values=[ec.value for ec in ErrorCorrection],
            variable=self.error_correction_var,
            font=SMALL_FONT,
            height=28
        ).grid(row=2, column=0, sticky="ew", padx=5, pady=(0, 10))

        self.style_var = ctk.StringVar(value=QRStyle.SQUARE.value)
        ctk.CTkOptionMenu(
            settings_frame,
            values=[style.value for style in QRStyle],
            variable=self.style_var,
            font=SMALL_FONT,
            height=28
        ).grid(row=2, column=1, sticky="ew", padx=5, pady=(0, 10))

        # Row 2: Size
        ctk.CTkLabel(settings_frame, text="导出尺寸", font=SMALL_FONT).grid(row=3, column=0, sticky="w", padx=5)
        ctk.CTkLabel(settings_frame, textvariable=self.qr_size_text, font=SMALL_FONT, text_color="gray").grid(row=3, column=1, sticky="e", padx=5)
        ctk.CTkSlider(
            settings_frame,
            from_=256,
            to=2048, # Increased max size
            number_of_steps=32,
            variable=self.qr_size_var,
            command=lambda _: self._update_size_display(),
        ).grid(row=4, column=0, columnspan=2, sticky="ew", padx=5, pady=(0, 15))

        # Row 3: Colors (Side by Side)
        ctk.CTkLabel(settings_frame, text="色彩配置", font=SUBHEADER_FONT).grid(row=5, column=0, columnspan=2, sticky="w", pady=(5, 5))
        
        color_container = ctk.CTkFrame(settings_frame, fg_color="transparent")
        color_container.grid(row=6, column=0, columnspan=2, sticky="ew")
        color_container.columnconfigure((0, 1), weight=1)
        
        self._build_compact_color_selector(color_container, "前景色", self.fill_color_var, 0, 0)
        self._build_compact_color_selector(color_container, "背景色", self.back_color_var, 0, 1)

        # Row 4: Advanced (Gradient & Logo)
        ctk.CTkLabel(settings_frame, text="高级选项", font=SUBHEADER_FONT).grid(row=7, column=0, columnspan=2, sticky="w", pady=(15, 5))
        
        adv_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        adv_frame.grid(row=8, column=0, columnspan=2, sticky="ew")
        adv_frame.columnconfigure(1, weight=1)

        # Gradient
        self.gradient_switch = ctk.BooleanVar(value=False)
        ctk.CTkSwitch(adv_frame, text="渐变", variable=self.gradient_switch, font=NORMAL_FONT, width=60).grid(row=0, column=0, padx=5, pady=5)
        
        grad_opts = ctk.CTkFrame(adv_frame, fg_color="transparent")
        grad_opts.grid(row=0, column=1, sticky="ew")
        grad_opts.columnconfigure(0, weight=1)
        
        self.gradient_type_var = ctk.StringVar(value=GradientType.LINEAR.value)
        ctk.CTkOptionMenu(grad_opts, values=[g.value for g in GradientType], variable=self.gradient_type_var, font=SMALL_FONT, width=80, height=24).pack(side="right", padx=2)
        self.gradient_colors_entry = ctk.CTkEntry(grad_opts, placeholder_text="#000,#F00", font=SMALL_FONT, height=24)
        self.gradient_colors_entry.pack(side="left", fill="x", expand=True, padx=2)

        # Logo
        ctk.CTkButton(adv_frame, text="Logo", command=self._choose_logo, font=SMALL_FONT, width=60, height=24).grid(row=1, column=0, padx=5, pady=5)
        self.logo_label = ctk.CTkLabel(adv_frame, text="未选择", font=SMALL_FONT, text_color="gray", anchor="w")
        self.logo_label.grid(row=1, column=1, sticky="ew", padx=5)

        # Row 5: Actions
        action_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        action_frame.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(20, 0))
        action_frame.columnconfigure(0, weight=1)
        
        ctk.CTkButton(action_frame, text="✨ 生成二维码", command=self.generate_qr, font=HEADER_FONT, height=50).grid(row=0, column=0, columnspan=2, sticky="ew", pady=5)
        ctk.CTkButton(action_frame, text="💾 保存", command=self.save_qr, font=NORMAL_FONT, width=100).grid(row=1, column=0, sticky="ew", padx=(0, 5), pady=5)
        ctk.CTkButton(action_frame, text="📋 复制", command=self.copy_payload, font=NORMAL_FONT, width=100).grid(row=1, column=1, sticky="ew", padx=(5, 0), pady=5)

        # === Right: Preview Area (Large) ===
        preview_frame = ctk.CTkFrame(tab, fg_color="transparent")
        preview_frame.grid(row=0, column=2, sticky="nsew", padx=(10, 0), pady=10)
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(0, weight=1)

        self.preview_label = ctk.CTkLabel(preview_frame, text="预览区域", font=HEADER_FONT, text_color="gray")
        self.preview_label.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        self.info_label = ctk.CTkLabel(preview_frame, text="", font=SMALL_FONT)
        self.info_label.grid(row=1, column=0, padx=10, pady=5)
        self._update_size_display()

    def _build_compact_color_selector(self, parent, label, var, row, col):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=col, sticky="nsew", padx=5, pady=5)
        
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.pack(fill="x")
        ctk.CTkLabel(header, text=label, font=SMALL_FONT).pack(side="left")
        ctk.CTkButton(header, text="🎨", width=24, height=24, font=SMALL_FONT, fg_color="transparent", border_width=1, 
                      command=lambda: self._open_color_dialog(var)).pack(side="right")
        
        ctk.CTkEntry(frame, textvariable=var, font=SMALL_FONT, height=26).pack(fill="x", pady=(2, 0))

    def _build_color_selector(
        self,
        parent: ctk.CTkFrame,
        label: str,
        color_var: ctk.StringVar,
        row: int,
    ) -> None:
        section = ctk.CTkFrame(parent, fg_color="transparent")
        section.grid(row=row, column=0, sticky="ew", pady=5)
        section.columnconfigure(0, weight=1)

        header = ctk.CTkFrame(section, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=0, pady=(0, 5))
        header.columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text=label, font=SMALL_FONT).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            header,
            text="🎨",
            width=30,
            height=24,
            font=SMALL_FONT,
            fg_color="transparent",
            text_color=("gray10", "gray90"),
            hover_color=("gray80", "gray30"),
            command=lambda: self._open_color_dialog(color_var),
        ).grid(row=0, column=1, sticky="e")

        entry = ctk.CTkEntry(section, textvariable=color_var, font=SMALL_FONT, height=28)
        entry.grid(row=1, column=0, sticky="ew", padx=0, pady=2)

        palette_frame = ctk.CTkFrame(section, fg_color="transparent")
        palette_frame.grid(row=2, column=0, sticky="ew", padx=0, pady=(2, 0))
        for idx, color_hex in enumerate(COLOR_PRESETS):
            btn = ctk.CTkButton(
                palette_frame,
                text="",
                width=20,
                height=20,
                fg_color=color_hex,
                hover_color=color_hex,
                corner_radius=10,
                command=lambda c=color_hex: color_var.set(c.upper()),
            )
            btn.grid(row=idx // 6, column=idx % 6, padx=2, pady=2)

    def _open_color_dialog(self, target_var: ctk.StringVar) -> None:
        _, hex_color = colorchooser.askcolor(color=target_var.get() or "#000000")
        if hex_color:
            target_var.set(hex_color.upper())

    def _build_decode_tab(self) -> None:
        tab = self.tabview.add("解码")
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(0, weight=1)

        button_frame = ctk.CTkFrame(tab)
        button_frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        button_frame.columnconfigure(0, weight=1)
        button_frame.rowconfigure((1, 2), weight=0)

        ctk.CTkLabel(button_frame, text="导入图片", font=HEADER_FONT).pack(pady=(30, 20))

        ctk.CTkButton(button_frame, text="📁 选择文件", command=self._decode_from_file, font=SUBHEADER_FONT, height=50).pack(fill="x", padx=30, pady=10)
        ctk.CTkButton(button_frame, text="📋 粘贴剪贴板", command=self._decode_from_clipboard, font=SUBHEADER_FONT, height=50, fg_color="transparent", border_width=2, text_color=("gray10", "gray90")).pack(fill="x", padx=30, pady=10)

        ctk.CTkLabel(button_frame, text="支持拖拽图片到窗口", font=SMALL_FONT, text_color="gray").pack(pady=(20, 10))

        result_frame = ctk.CTkFrame(tab)
        result_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        result_frame.columnconfigure(0, weight=1)
        result_frame.rowconfigure(1, weight=1)

        ctk.CTkLabel(result_frame, text="识别结果", font=SUBHEADER_FONT).grid(row=0, column=0, padx=15, pady=15, sticky="w")
        self.decode_text = ctk.CTkTextbox(result_frame, font=NORMAL_FONT, wrap="word")
        self.decode_text.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0, 15))
        ctk.CTkLabel(result_frame, text="小提示：若结果为空，请更换清晰图片重试。", text_color="gray", font=SMALL_FONT).grid(
            row=2, column=0, padx=15, pady=(0, 5), sticky="w"
        )

    def _build_history_tab(self) -> None:
        tab = self.tabview.add("历史记录")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)

        top_frame = ctk.CTkFrame(tab, fg_color="transparent")
        top_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        top_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(top_frame, text="🔍", font=NORMAL_FONT).grid(row=0, column=0, padx=(5, 0))
        self.history_search_var = ctk.StringVar()
        search_entry = ctk.CTkEntry(top_frame, textvariable=self.history_search_var, placeholder_text="搜索历史记录...", font=NORMAL_FONT)
        search_entry.grid(row=0, column=1, padx=10, pady=5, sticky="ew")
        search_entry.bind("<Return>", lambda _: self.refresh_history())

        ctk.CTkButton(top_frame, text="清空", command=self._clear_history, font=SMALL_FONT, width=60, fg_color="firebrick").grid(row=0, column=2, padx=5)

        self.history_container = ctk.CTkScrollableFrame(tab)
        self.history_container.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.refresh_history()

    def _build_settings_tab(self) -> None:
        tab = self.tabview.add("设置")
        tab.columnconfigure(0, weight=1)

        container = ctk.CTkFrame(tab, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=40, pady=40)
        container.columnconfigure(0, weight=1)

        ctk.CTkLabel(container, text="全局设置", font=HEADER_FONT).grid(row=0, column=0, sticky="w", pady=(0, 20))

        ctk.CTkLabel(container, text="界面主题", font=SUBHEADER_FONT).grid(row=1, column=0, sticky="w", pady=(10, 5))
        ctk.CTkOptionMenu(
            container,
            values=list(THEME_CHOICES.keys()),
            variable=self.theme_display_var,
            command=self._on_theme_choice,
            font=NORMAL_FONT
        ).grid(row=2, column=0, sticky="ew", pady=5)

        ctk.CTkLabel(container, text="默认保存位置", font=SUBHEADER_FONT).grid(row=3, column=0, sticky="w", pady=(20, 5))
        self.output_dir_var = ctk.StringVar(value=self.app_config.default_output_dir)
        output_frame = ctk.CTkFrame(container, fg_color="transparent")
        output_frame.grid(row=4, column=0, sticky="ew", pady=5)
        output_frame.columnconfigure(0, weight=1)

        ctk.CTkEntry(output_frame, textvariable=self.output_dir_var, font=NORMAL_FONT).grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkButton(output_frame, text="📂", width=40, command=self._choose_output_dir).grid(row=0, column=1)

        ctk.CTkButton(container, text="保存并应用", command=self._save_settings, font=SUBHEADER_FONT, height=40).grid(row=5, column=0, pady=40, sticky="ew")

    # endregion

    def _bind_shortcuts(self) -> None:
        self.bind("<Control-g>", lambda _: self.generate_qr())
        self.bind("<Control-s>", lambda _: self.save_qr())
        self.bind("<Control-c>", lambda _: self.copy_payload())
        self.bind("<Control-v>", lambda _: self._decode_from_clipboard())

    # region actions
    def _insert_template(self, template: TemplateType) -> None:
        builder = self._template_builders().get(template)
        if builder:
            payload = builder()
            if payload:
                self.data_text.delete("1.0", ctk.END)
                self.data_text.insert("1.0", payload)
                self.template_var.set(template.value)

    def _template_builders(self) -> dict[TemplateType, Callable[[], str | None]]:
        return {
            TemplateType.URL: lambda: "https://example.com",
            TemplateType.TEXT: lambda: "示例文本",
            TemplateType.PHONE: lambda: f"tel:{self._simple_prompt('电话号码')}",
            TemplateType.EMAIL: self._build_email,
            TemplateType.SMS: self._build_sms,
            TemplateType.VCARD: self._build_vcard,
            TemplateType.WIFI: self._build_wifi,
            TemplateType.GEO: self._build_geo,
        }

    def _simple_prompt(self, prompt: str, default: str = "") -> str:
        dialog = ctk.CTkInputDialog(text=prompt, title="输入")
        value = dialog.get_input() if dialog else None
        return value or default

    def _build_vcard(self) -> str:
        data = VCardData(
            first_name=self._simple_prompt("名"),
            last_name=self._simple_prompt("姓"),
            phone=self._simple_prompt("电话"),
            email=self._simple_prompt("邮箱"),
            organization=self._simple_prompt("公司"),
            title=self._simple_prompt("职位"),
            website=self._simple_prompt("网站"),
        )
        return data.to_vcard()

    def _build_wifi(self) -> str:
        data = WiFiData(
            ssid=self._simple_prompt("WiFi 名"),
            password=self._simple_prompt("密码"),
            security=self._simple_prompt("安全类型 (WPA/WEP/nopass)", "WPA"),
            hidden=self._simple_prompt("是否隐藏 (true/false)", "false").lower() == "true",
        )
        return data.to_wifi_string()

    def _build_email(self) -> str:
        data = EmailData(
            to=self._simple_prompt("收件人"),
            subject=self._simple_prompt("主题"),
            body=self._simple_prompt("正文"),
        )
        return data.to_mailto()

    def _build_sms(self) -> str:
        data = SMSData(
            phone=self._simple_prompt("手机号"),
            message=self._simple_prompt("短信内容"),
        )
        return data.to_sms_string()

    def _build_geo(self) -> str:
        try:
            lat = float(self._simple_prompt("纬度", "0"))
            lon = float(self._simple_prompt("经度", "0"))
        except ValueError:
            messagebox.showerror("错误", "请输入数字坐标")
            return ""
        data = GeoData(latitude=lat, longitude=lon)
        return data.to_geo_string()

    def _handle_template_change(self) -> None:
        # reserved for future template specific UI
        pass

    def generate_qr(self) -> None:
        payload = self.data_text.get("1.0", ctk.END).strip()
        if not payload:
            messagebox.showwarning("提示", "请输入内容")
            return

        config = QRConfig(
            version=None,
            error_correction=ErrorCorrection(self.error_correction_var.get()),
            box_size=self.box_size_var.get(),
            border=self.app_config.default_border,
            fill_color=self.fill_color_var.get() or "#000000",
            back_color=self.back_color_var.get() or "#FFFFFF",
        )
        self.generator.config = config
        image = self.generator.generate(payload)

        style = QRStyle(self.style_var.get())
        if style != QRStyle.SQUARE:
            image = apply_style(image, style)

        if self.gradient_switch.get():
            colors = [c.strip() for c in self.gradient_colors_entry.get().split(",") if c.strip()]
            if len(colors) >= 2:
                image = apply_gradient(image, colors, GradientType(self.gradient_type_var.get()))

        if self.logo_path:
            try:
                image = add_logo(image, str(self.logo_path))
            except Exception as exc:  # pragma: no cover - UI message
                messagebox.showerror("Logo 处理失败", str(exc))

        target_size = max(256, int(self.qr_size_var.get()))
        image = image.resize((target_size, target_size), Image.Resampling.NEAREST)

        self.current_image = image
        self.current_payload = payload
        self._update_preview()
        self._add_history(payload)

    def _update_preview(self) -> None:
        if not self.current_image:
            return
        # Resize preview to be larger (e.g., 500x500 or fit window)
        # Using a fixed larger size for better visibility
        preview_size = 500
        preview = self.current_image.resize((preview_size, preview_size), Image.Resampling.NEAREST)
        self.preview_photo = ImageTk.PhotoImage(preview)
        self.preview_label.configure(image=self.preview_photo, text="")
        width, height = self.current_image.size
        self.info_label.configure(text=f"尺寸: {width}x{height} | 字符数: {len(self.current_payload)}")

    def save_qr(self) -> None:
        if not self.current_image:
            messagebox.showwarning("提示", "请先生成二维码")
            return
        initial_dir = ensure_dir(self.output_dir_var.get())
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG 图片", "*.png"), ("JPEG 图片", "*.jpg"), ("SVG 矢量", "*.svg")],
            initialdir=initial_dir,
        )
        if file_path:
            fmt = Path(file_path).suffix.replace(".", "").upper() or "PNG"
            self.generator.save(self.current_image, file_path, format=fmt)
            messagebox.showinfo("保存成功", f"已保存到 {file_path}")

    def copy_payload(self) -> None:
        if not self.current_payload:
            return
        try:
            copy_to_clipboard(self.current_payload)
            messagebox.showinfo("复制成功", "文字内容已复制到系统剪贴板")
        except RuntimeError as exc:
            messagebox.showerror("复制失败", str(exc))

    def _choose_logo(self) -> None:
        file_path = filedialog.askopenfilename(filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.svg")])
        if file_path:
            self.logo_path = Path(file_path)
            self.logo_label.configure(text=self.logo_path.name)

    def _decode_from_file(self) -> None:
        file_path = filedialog.askopenfilename(filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.webp;*.bmp")])
        if not file_path:
            return
        try:
            results = decode_from_file(file_path)
        except Exception as exc:
            messagebox.showerror("解码失败", str(exc))
            return
        self._display_decoded(results)

    def _decode_from_clipboard(self) -> None:
        try:
            results = decode_from_clipboard()
        except Exception as exc:
            messagebox.showerror("解码失败", str(exc))
            return
        self._display_decoded(results)

    def _display_decoded(self, results: Iterable[DecodedResult]) -> None:
        self.decode_text.delete("1.0", ctk.END)
        if not results:
            self.decode_text.insert("1.0", "未识别到二维码")
            return
        for result in results:
            self.decode_text.insert(ctk.END, f"类型：{result.type}\n内容：{result.data}\n\n")

    def _update_size_display(self) -> None:
        self.qr_size_text.set(f"{int(self.qr_size_var.get())} 像素")

    def _theme_label(self, value: str) -> str:
        for label, code in THEME_CHOICES.items():
            if code == value:
                return label
        return next(iter(THEME_CHOICES))

    def _on_theme_choice(self, label: str) -> None:
        self.theme_value = THEME_CHOICES.get(label, "light")
        ctk.set_appearance_mode(self.theme_value)
        self.theme_display_var.set(label)

    def _add_history(self, payload: str) -> None:
        if not self.app_config.history_enabled:
            return
        item = HistoryItem(
            id=generate_id(),
            content=payload,
            template_type=self.template_var.get(),
            created_at=datetime.now(),
        )
        self.history_manager.add(item)
        self.refresh_history()

    def refresh_history(self) -> None:
        for child in self.history_container.winfo_children():
            child.destroy()
        keyword = self.history_search_var.get()
        items = self.history_manager.search(keyword) if keyword else self.history_manager.get_all()

        if not items:
             ctk.CTkLabel(self.history_container, text="暂无记录", font=NORMAL_FONT, text_color="gray").pack(pady=20)
             return

        for item in items:
            label_text = self._format_template_label(item.template_type)
            frame = ctk.CTkFrame(self.history_container)
            frame.pack(fill="x", padx=5, pady=5)

            # Content preview
            content_preview = item.content[:50] + "..." if len(item.content) > 50 else item.content
            ctk.CTkLabel(frame, text=f"[{label_text}]", font=SMALL_FONT, text_color="gray").pack(side="left", padx=(10, 5))
            ctk.CTkLabel(frame, text=content_preview, font=NORMAL_FONT).pack(side="left", padx=5)

            # Actions
            ctk.CTkButton(frame, text="🗑", width=30, fg_color="transparent", text_color="firebrick", hover_color=("gray90", "gray20"),
                          command=lambda iid=item.id: self._delete_history(iid)).pack(side="right", padx=5)

            fav_text = "★" if item.is_favorite else "☆"
            fav_color = "orange" if item.is_favorite else ("gray10", "gray90")
            ctk.CTkButton(frame, text=fav_text, width=30, fg_color="transparent", text_color=fav_color, hover_color=("gray90", "gray20"),
                          command=lambda iid=item.id: self._toggle_favorite(iid)).pack(side="right", padx=5)

    def _toggle_favorite(self, item_id: str) -> None:
        self.history_manager.toggle_favorite(item_id)
        self.refresh_history()

    def _delete_history(self, item_id: str) -> None:
        self.history_manager.delete(item_id)
        self.refresh_history()

    def _clear_history(self) -> None:
        if messagebox.askyesno("确认", "确定清空所有历史记录？"):
            self.history_manager.clear_all()
            self.refresh_history()

    def _choose_output_dir(self) -> None:
        directory = filedialog.askdirectory()
        if directory:
            self.output_dir_var.set(directory)

    def _format_template_label(self, raw: str) -> str:
        for template in TemplateType:
            if raw == template.value:
                return template.value
        legacy_map = {
            "url": TemplateType.URL.value,
            "text": TemplateType.TEXT.value,
            "vcard": TemplateType.VCARD.value,
            "wifi": TemplateType.WIFI.value,
            "email": TemplateType.EMAIL.value,
            "sms": TemplateType.SMS.value,
            "phone": TemplateType.PHONE.value,
            "geo": TemplateType.GEO.value,
        }
        return legacy_map.get(raw.lower(), raw)

    def _save_settings(self) -> None:
        self.app_config = self.config_manager.update(
            theme=self.theme_value,
            default_output_dir=self.output_dir_var.get(),
        )
        ctk.set_appearance_mode(self.app_config.theme)
        self.theme_display_var.set(self._theme_label(self.app_config.theme))
        messagebox.showinfo("设置", "保存成功，已更新默认配置")

    # endregion


def run_app() -> None:
    app = QRCodeApp()
    app.mainloop()
