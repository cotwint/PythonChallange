from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from urllib.parse import quote


class TemplateType(str, Enum):
    URL = "网址"
    TEXT = "文本"
    VCARD = "名片"
    WIFI = "WiFi"
    EMAIL = "邮件"
    SMS = "短信"
    PHONE = "电话"
    GEO = "定位"


@dataclass
class VCardData:
    first_name: str
    last_name: str
    phone: str = ""
    email: str = ""
    organization: str = ""
    title: str = ""
    website: str = ""

    def to_vcard(self) -> str:
        lines = [
            "BEGIN:VCARD",
            "VERSION:3.0",
            f"N:{self.last_name};{self.first_name};;;",
            f"FN:{self.first_name} {self.last_name}".strip(),
        ]
        if self.organization:
            lines.append(f"ORG:{self.organization}")
        if self.title:
            lines.append(f"TITLE:{self.title}")
        if self.phone:
            lines.append(f"TEL;TYPE=CELL:{self.phone}")
        if self.email:
            lines.append(f"EMAIL:{self.email}")
        if self.website:
            lines.append(f"URL:{self.website}")
        lines.append("END:VCARD")
        return "\n".join(lines)


@dataclass
class WiFiData:
    ssid: str
    password: str = ""
    security: str = "WPA"
    hidden: bool = False

    def to_wifi_string(self) -> str:
        auth = self.security if self.security else "nopass"
        return f"WIFI:T:{auth};S:{self.ssid};P:{self.password};H:{'true' if self.hidden else 'false'};;"


@dataclass
class EmailData:
    to: str
    subject: str = ""
    body: str = ""

    def to_mailto(self) -> str:
        params = []
        if self.subject:
            params.append(f"subject={quote(self.subject)}")
        if self.body:
            params.append(f"body={quote(self.body)}")
        query = f"?{'&'.join(params)}" if params else ""
        return f"mailto:{self.to}{query}"


@dataclass
class SMSData:
    phone: str
    message: str = ""

    def to_sms_string(self) -> str:
        message = quote(self.message) if self.message else ""
        query = f":{message}" if message else ""
        return f"smsto:{self.phone}{query}"


@dataclass
class GeoData:
    latitude: float
    longitude: float

    def to_geo_string(self) -> str:
        return f"geo:{self.latitude},{self.longitude}"
