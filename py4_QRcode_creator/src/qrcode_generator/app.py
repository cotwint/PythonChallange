from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable

import customtkinter as ctk
from tkinter import filedialog, messagebox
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
        tab = self.tabview.add("生成")
        tab.columnconfigure(0, weight=2)
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(0, weight=1)

        # left input area
        input_frame = ctk.CTkFrame(tab)
        input_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=10)
        input_frame.columnconfigure(0, weight=1)

        ctk.CTkLabel(input_frame, text="信息类型（选择需要编码的内容）").grid(row=0, column=0, sticky="w", padx=10, pady=(10, 0))
        self.template_var = ctk.StringVar(value=TemplateType.URL.value)
        template_menu = ctk.CTkOptionMenu(
            input_frame,
            values=[t.value for t in TemplateType],
            variable=self.template_var,
            command=lambda _: self._handle_template_change(),
        )
        template_menu.grid(row=1, column=0, sticky="ew", padx=10, pady=5)

        ctk.CTkLabel(input_frame, text="在下方输入/粘贴文字、链接或联系方式").grid(row=2, column=0, sticky="w", padx=10)
        self.data_text = ctk.CTkTextbox(input_frame, height=220)
        self.data_text.grid(row=3, column=0, sticky="nsew", padx=10, pady=5)
        self.data_text.insert("1.0", "https://example.com")

        ctk.CTkLabel(input_frame, text="常用模板快捷填充（单击即可套用）").grid(row=4, column=0, sticky="w", padx=10)
        shortcuts_frame = ctk.CTkFrame(input_frame)
        shortcuts_frame.grid(row=5, column=0, sticky="ew", padx=10, pady=(5, 10))
        for idx, template in enumerate(TemplateType):
            btn = ctk.CTkButton(
                shortcuts_frame,
                text=template.value,
                width=90,
                command=lambda tt=template: self._insert_template(tt),
            )
            btn.grid(row=idx // 3, column=idx % 3, padx=5, pady=5, sticky="ew")

        # settings frame
        settings_frame = ctk.CTkFrame(tab)
        settings_frame.grid(row=0, column=1, sticky="nsew", pady=10)
        settings_frame.columnconfigure(0, weight=1)

        ctk.CTkLabel(settings_frame, text="纠错等级（越高越耐污损）").grid(row=0, column=0, sticky="w", padx=10, pady=(10, 0))
        self.error_correction_var = ctk.StringVar(value=self.app_config.default_error_correction)
        ctk.CTkOptionMenu(
            settings_frame,
            values=[ec.value for ec in ErrorCorrection],
            variable=self.error_correction_var,
        ).grid(row=1, column=0, sticky="ew", padx=10, pady=5)

        ctk.CTkLabel(settings_frame, text="模块大小（控制二维码方块粗细）").grid(row=2, column=0, sticky="w", padx=10)
        self.box_size_var = ctk.IntVar(value=self.app_config.default_box_size)
        ctk.CTkSlider(settings_frame, from_=2, to=20, number_of_steps=18, variable=self.box_size_var).grid(
            row=3, column=0, sticky="ew", padx=10, pady=5
        )

        ctk.CTkLabel(settings_frame, text="二维码尺寸（导出像素）").grid(row=4, column=0, sticky="w", padx=10)
        ctk.CTkSlider(
            settings_frame,
            from_=256,
            to=1024,
            number_of_steps=24,
            variable=self.qr_size_var,
            command=lambda _: self._update_size_display(),
        ).grid(row=5, column=0, sticky="ew", padx=10, pady=5)
        ctk.CTkLabel(settings_frame, textvariable=self.qr_size_text).grid(row=6, column=0, sticky="w", padx=10)

        color_frame = ctk.CTkFrame(settings_frame)
        color_frame.grid(row=7, column=0, sticky="ew", padx=10, pady=5)
        color_frame.columnconfigure(1, weight=1)
        ctk.CTkLabel(color_frame, text="前景色（二维码颜色）").grid(row=0, column=0, padx=5, pady=5)
        self.fill_entry = ctk.CTkEntry(color_frame)
        self.fill_entry.insert(0, "#000000")
        self.fill_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ctk.CTkLabel(color_frame, text="背景色").grid(row=1, column=0, padx=5, pady=5)
        self.back_entry = ctk.CTkEntry(color_frame)
        self.back_entry.insert(0, "#FFFFFF")
        self.back_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        self.style_var = ctk.StringVar(value=QRStyle.SQUARE.value)
        ctk.CTkLabel(settings_frame, text="点阵样式（柔和/圆点更易美化）").grid(row=8, column=0, sticky="w", padx=10)
        ctk.CTkOptionMenu(
            settings_frame,
            values=[style.value for style in QRStyle],
            variable=self.style_var,
        ).grid(row=9, column=0, sticky="ew", padx=10, pady=5)

        gradient_frame = ctk.CTkFrame(settings_frame)
        gradient_frame.grid(row=10, column=0, sticky="ew", padx=10, pady=5)
        self.gradient_switch = ctk.BooleanVar(value=False)
        ctk.CTkSwitch(gradient_frame, text="启用渐变填充", variable=self.gradient_switch).grid(row=0, column=0, padx=5, pady=5)
        self.gradient_type_var = ctk.StringVar(value=GradientType.LINEAR.value)
        ctk.CTkOptionMenu(
            gradient_frame,
            values=[g.value for g in GradientType],
            variable=self.gradient_type_var,
        ).grid(row=0, column=1, padx=5, pady=5)
        self.gradient_colors_entry = ctk.CTkEntry(
            gradient_frame,
            placeholder_text="#000000,#FF0000（至少两种颜色）",
        )
        self.gradient_colors_entry.grid(row=1, column=0, columnspan=2, sticky="ew", padx=5, pady=5)

        logo_frame = ctk.CTkFrame(settings_frame)
        logo_frame.grid(row=11, column=0, sticky="ew", padx=10, pady=5)
        ctk.CTkButton(logo_frame, text="选择 Logo 图片", command=self._choose_logo).grid(row=0, column=0, padx=5, pady=5)
        self.logo_label = ctk.CTkLabel(logo_frame, text="未选择图片")
        self.logo_label.grid(row=0, column=1, padx=5, pady=5)

        button_frame = ctk.CTkFrame(settings_frame)
        button_frame.grid(row=12, column=0, sticky="ew", padx=10, pady=10)
        ctk.CTkButton(button_frame, text="🔄 生成二维码", command=self.generate_qr).grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        ctk.CTkButton(button_frame, text="💾 保存图片", command=self.save_qr).grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ctk.CTkButton(button_frame, text="📋 复制文字内容", command=self.copy_payload).grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="ew")

        # preview area
        preview_frame = ctk.CTkFrame(tab)
        preview_frame.grid(row=0, column=2, sticky="nsew", padx=(10, 0), pady=10)
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(0, weight=1)

        self.preview_label = ctk.CTkLabel(preview_frame, text="二维码实时预览")
        self.preview_label.grid(row=0, column=0, padx=10, pady=10)

        self.info_label = ctk.CTkLabel(preview_frame, text="尺寸: 0x0 | 字符数: 0")
        self.info_label.grid(row=1, column=0, padx=10, pady=5)
        self._update_size_display()

    def _build_decode_tab(self) -> None:
        tab = self.tabview.add("解码")
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)

        button_frame = ctk.CTkFrame(tab)
        button_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        ctk.CTkLabel(button_frame, text="选择任意方式导入二维码图片").pack(fill="x", padx=10, pady=(10, 0))
        ctk.CTkButton(button_frame, text="📁 从电脑选择图片", command=self._decode_from_file).pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(button_frame, text="📋 从剪贴板读取", command=self._decode_from_clipboard).pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(button_frame, text="提示：也可以直接拖拽图片到主窗口", wraplength=220).pack(fill="x", padx=10, pady=(0, 10))

        result_frame = ctk.CTkFrame(tab)
        result_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        result_frame.columnconfigure(0, weight=1)
        ctk.CTkLabel(result_frame, text="解码结果（识别成功后可复制使用）").grid(row=0, column=0, padx=10, pady=5, sticky="w")
        self.decode_text = ctk.CTkTextbox(result_frame, height=260)
        self.decode_text.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        ctk.CTkLabel(result_frame, text="小提示：若结果为空，请更换清晰图片重试。", text_color="gray").grid(
            row=2, column=0, padx=10, pady=(0, 5), sticky="w"
        )

    def _build_history_tab(self) -> None:
        tab = self.tabview.add("历史记录")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)

        top_frame = ctk.CTkFrame(tab)
        top_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        ctk.CTkLabel(top_frame, text="搜索关键字").grid(row=0, column=0, padx=5)
        self.history_search_var = ctk.StringVar()
        search_entry = ctk.CTkEntry(top_frame, textvariable=self.history_search_var)
        search_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        search_entry.bind("<Return>", lambda _: self.refresh_history())
        ctk.CTkButton(top_frame, text="🗑 清空所有", command=self._clear_history).grid(row=0, column=2, padx=5)

        self.history_container = ctk.CTkScrollableFrame(tab)
        self.history_container.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.refresh_history()

    def _build_settings_tab(self) -> None:
        tab = self.tabview.add("设置")
        tab.columnconfigure(0, weight=1)

        ctk.CTkLabel(tab, text="界面主题").grid(row=0, column=0, padx=10, pady=5, sticky="w")
        ctk.CTkOptionMenu(
            tab,
            values=list(THEME_CHOICES.keys()),
            variable=self.theme_display_var,
            command=self._on_theme_choice,
        ).grid(row=1, column=0, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(tab, text="二维码默认保存位置").grid(row=2, column=0, padx=10, pady=5, sticky="w")
        self.output_dir_var = ctk.StringVar(value=self.app_config.default_output_dir)
        output_frame = ctk.CTkFrame(tab)
        output_frame.grid(row=3, column=0, padx=10, pady=5, sticky="ew")
        output_frame.columnconfigure(0, weight=1)
        ctk.CTkEntry(output_frame, textvariable=self.output_dir_var).grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        ctk.CTkButton(output_frame, text="浏览", command=self._choose_output_dir).grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkButton(tab, text="保存设置", command=self._save_settings).grid(row=4, column=0, padx=10, pady=15, sticky="ew")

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
            fill_color=self.fill_entry.get() or "#000000",
            back_color=self.back_entry.get() or "#FFFFFF",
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
        image = image.resize((target_size, target_size), Image.NEAREST)

        self.current_image = image
        self.current_payload = payload
        self._update_preview()
        self._add_history(payload)

    def _update_preview(self) -> None:
        if not self.current_image:
            return
        preview = self.current_image.resize((320, 320))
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
        for item in items:
            label_text = self._format_template_label(item.template_type)
            frame = ctk.CTkFrame(self.history_container)
            frame.pack(fill="x", padx=5, pady=5)
            ctk.CTkLabel(frame, text=f"[{label_text}] {item.content[:40]}").pack(side="left", padx=5)
            ctk.CTkButton(frame, text="⭐" if item.is_favorite else "✩", width=50,
                          command=lambda iid=item.id: self._toggle_favorite(iid)).pack(side="right", padx=5)
            ctk.CTkButton(frame, text="🗑 删除", width=70, command=lambda iid=item.id: self._delete_history(iid)).pack(side="right", padx=5)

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
