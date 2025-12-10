from __future__ import annotations

from enum import Enum
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


class QRStyle(Enum):
    SQUARE = "方块"
    ROUNDED = "圆角"
    CIRCLE = "圆点"


class GradientType(Enum):
    LINEAR = "线性渐变"
    RADIAL = "径向渐变"


def add_logo(
    qr_image: Image.Image,
    logo_path: str,
    logo_size_ratio: float = 0.25,
    border_radius: int = 10,
    border_color: str = "#FFFFFF",
    border_width: int = 5,
) -> Image.Image:
    if not Path(logo_path).exists():
        raise FileNotFoundError(logo_path)

    logo = Image.open(logo_path).convert("RGBA")
    qr = qr_image.convert("RGBA")

    max_logo_size = int(min(qr.size) * logo_size_ratio)
    logo.thumbnail((max_logo_size, max_logo_size), Image.LANCZOS)

    if border_radius:
        mask = Image.new("L", logo.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle(
            [(0, 0), logo.size],
            radius=border_radius,
            fill=255,
        )
        logo.putalpha(mask)

    if border_width > 0:
        border_size = (logo.size[0] + 2 * border_width, logo.size[1] + 2 * border_width)
        border = Image.new("RGBA", border_size, border_color)
        border_mask = Image.new("L", border_size, 0)
        draw = ImageDraw.Draw(border_mask)
        draw.rounded_rectangle(
            [(0, 0), border_size],
            radius=border_radius + border_width,
            fill=255,
        )
        border.paste(logo, (border_width, border_width), logo)
        logo = Image.composite(border, Image.new("RGBA", border_size, (0, 0, 0, 0)), border_mask)

    position = ((qr.size[0] - logo.size[0]) // 2, (qr.size[1] - logo.size[1]) // 2)
    qr.paste(logo, position, logo)
    return qr


def apply_style(qr_image: Image.Image, style: QRStyle) -> Image.Image:
    if style == QRStyle.SQUARE:
        return qr_image

    qr = qr_image.convert("RGBA")
    width, height = qr.size
    pixels = qr.load()

    styled = Image.new("RGBA", qr.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(styled)

    for x in range(width):
        for y in range(height):
            pixel = pixels[x, y]
            if pixel[:3] == (255, 255, 255):
                continue
            bbox = [
                x,
                y,
                x + 1,
                y + 1,
            ]
            if style == QRStyle.ROUNDED:
                draw.rounded_rectangle(bbox, radius=0.4, fill=pixel)
            elif style == QRStyle.CIRCLE:
                draw.ellipse(bbox, fill=pixel)

    return styled.resize(qr.size, Image.Resampling.NEAREST)


def apply_gradient(
    qr_image: Image.Image,
    colors: list[str],
    gradient_type: GradientType = GradientType.LINEAR,
) -> Image.Image:
    if len(colors) < 2:
        raise ValueError("At least two colors required for gradients")

    width, height = qr_image.size
    gradient = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(gradient)

    if gradient_type == GradientType.LINEAR:
        for i, color in enumerate(colors):
            draw.rectangle(
                [
                    0,
                    int(i * height / (len(colors) - 1)),
                    width,
                    int((i + 1) * height / (len(colors) - 1)),
                ],
                fill=color,
            )
        gradient = gradient.filter(ImageFilter.GaussianBlur(radius=width * 0.02))
    else:  # radial
        center = (width // 2, height // 2)
        max_radius = max(center)
        for i, color in enumerate(reversed(colors)):
            radius = int(max_radius * (i + 1) / len(colors))
            draw.ellipse(
                [center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius],
                fill=color,
            )
        gradient = gradient.filter(ImageFilter.GaussianBlur(radius=width * 0.05))

    qr = qr_image.convert("RGBA")
    gradient = gradient.resize(qr.size)
    return Image.composite(gradient, qr, qr)


def add_border(
    qr_image: Image.Image,
    border_width: int = 20,
    border_color: str = "#000000",
    corner_radius: int = 0,
) -> Image.Image:
    if border_width <= 0:
        return qr_image

    new_size = (qr_image.size[0] + 2 * border_width, qr_image.size[1] + 2 * border_width)
    background = Image.new("RGB", new_size, border_color)

    if corner_radius > 0:
        mask = Image.new("L", new_size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle([(0, 0), new_size], radius=corner_radius, fill=255)
        background = Image.composite(background.convert("RGBA"), Image.new("RGBA", new_size), mask)
        background.paste(qr_image, (border_width, border_width))
        return background.convert("RGB")

    background.paste(qr_image, (border_width, border_width))
    return background
