"""Example script to run a TCP client that receives broadcasts."""
from __future__ import annotations

import os
import sys
import time
from typing import Any

CURRENT_DIR = os.path.dirname(__file__)
SRC_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if SRC_ROOT not in sys.path:
    sys.path.insert(0, SRC_ROOT)

from communication import Client, CommunicationError, ConnectionClosedError

PROMPT = "客户端> "


def _format_payload(payload: Any) -> str:
    if isinstance(payload, dict):
        payload_copy = payload.copy()
        payload_copy.pop("timestamp", None)
        return str(payload_copy)
    return str(payload)


def _compose_text_message(text: str) -> dict[str, Any]:
    return {
        "type": "text",
        "payload": text,
        "timestamp": int(time.time()),
    }


def main() -> None:
    client = Client(server_host="127.0.0.1", server_port=5000)

    def _print_with_prompt(text: str) -> None:
        print(f"\n{text}")
        print(PROMPT, end="", flush=True)

    def on_message(msg):
        _print_with_prompt(f"[服务器 -> 客户端] {_format_payload(msg)}")

    client.on_message_received = on_message
    client.on_disconnected = lambda: _print_with_prompt("[客户端] 已与服务器断开")

    try:
        client.connect()
    except CommunicationError as exc:
        print(f"[客户端] 连接服务器失败: {exc}")
        return

    print("已连接服务器，可直接输入消息或 exit 退出。")

    try:
        while True:
            user_input = input(PROMPT).strip()
            if user_input.lower() in {"exit", "quit"}:
                break
            if not user_input:
                continue
            try:
                client.send(_compose_text_message(user_input))
            except ConnectionClosedError as exc:
                print(f"[客户端] 发送失败: {exc}")
                break
    except KeyboardInterrupt:
        print("\n[客户端] 收到中断信号，准备断开...")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
