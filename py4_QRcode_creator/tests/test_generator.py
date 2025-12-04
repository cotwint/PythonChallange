from qrcode_generator.generator import QRCodeGenerator, QRConfig


def test_generate_basic_qr():
    generator = QRCodeGenerator(QRConfig(box_size=5, border=4))
    image = generator.generate("hello")
    assert image.size[0] == image.size[1]
    assert image.mode == "RGB"
