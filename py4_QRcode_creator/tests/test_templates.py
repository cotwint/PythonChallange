from qrcode_generator.templates import EmailData, GeoData, SMSData, VCardData, WiFiData


def test_vcard_contains_name():
    data = VCardData(first_name="John", last_name="Doe", phone="12345")
    result = data.to_vcard()
    assert "FN:John Doe" in result
    assert "TEL;TYPE=CELL:12345" in result


def test_wifi_string_structure():
    data = WiFiData(ssid="Home", password="secret", security="WPA")
    result = data.to_wifi_string()
    assert result.startswith("WIFI:")
    assert "S:Home" in result


def test_email_mailto():
    data = EmailData(to="user@example.com", subject="Hi", body="Test")
    result = data.to_mailto()
    assert result.startswith("mailto:user@example.com")
    assert "subject=" in result and "body=" in result


def test_sms_format():
    data = SMSData(phone="123", message="Hello")
    assert data.to_sms_string().startswith("smsto:")


def test_geo_format():
    data = GeoData(latitude=1.23, longitude=4.56)
    assert data.to_geo_string() == "geo:1.23,4.56"
