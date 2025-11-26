"""Example script to run the TCP server with multi-client support."""
from __future__ import annotations

import os
import sys
import time
from typing import Any

CURRENT_DIR = os.path.dirname(__file__)
SRC_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if SRC_ROOT not in sys.path:
    sys.path.insert(0, SRC_ROOT)

from communication import CommunicationError, ConnectionClosedError, Server

PROMPT = "服务器> "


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
    server = Server(host="127.0.0.1", port=5000, backlog=10)

    def _print_with_prompt(text: str) -> None:
        print(f"\n{text}")
        print(PROMPT, end="", flush=True)

    def on_connected(client_id, addr):
        _print_with_prompt(f"新客户端已连接：{client_id} @ {addr}")

    def on_message(client_id, message):
        _print_with_prompt(
            f"收到来自 {client_id} 的消息：{_format_payload(message)}"
        )

    def on_disconnected(client_id):
        _print_with_prompt(f"客户端已断开：{client_id}")

    server.on_client_connected = on_connected
    server.on_message_received = on_message
    server.on_client_disconnected = on_disconnected

    server.start()
    print("服务器正在 127.0.0.1:5000 监听，指令：/broadcast、/send、/clients、exit。")

    try:
        while True:
            user_input = input(PROMPT).strip()
            if not user_input:
                continue
            if user_input.lower() in {"exit", "quit"}:
                break
            if user_input.startswith("/broadcast "):
                message = user_input[len("/broadcast "):].strip()
                if message:
                    server.broadcast(_compose_text_message(message))
                else:
                    print("[服务器] 广播内容不能为空。")
                continue
            if user_input.startswith("/send "):
                try:
                    _, client_id, *parts = user_input.split()
                except ValueError:
                    print("[服务器] 使用方式：/send <client_id> <message>")
                    continue
                if not parts:
                    print("[服务器] 需要提供消息内容。")
                    continue
                message = " ".join(parts)
                try:
                    server.send_to(client_id, _compose_text_message(message))
                except ConnectionClosedError as exc:
                    print(f"[服务器] 发送失败：{exc}")
                continue
            if user_input == "/clients":
                clients = server.get_clients()
                print(f"[服务器] 当前客户端：{clients or '无'}")
                continue

            clients = server.get_clients()
            if len(clients) == 1:
                try:
                    server.send_to(clients[0], _compose_text_message(user_input))
                except ConnectionClosedError as exc:
                    print(f"[服务器] 无法发送：{exc}")
            elif not clients:
                print("[服务器] 暂无客户端连接。")
            else:
                print("[服务器] 多个客户端在线，请使用 /send 或 /broadcast。")
    except KeyboardInterrupt:
        print("\n[服务器] 收到中断信号，准备关闭...")
    except CommunicationError as exc:
        print(f"[服务器] 错误：{exc}")
    finally:
        server.stop()
        print("[服务器] 已停止")


if __name__ == "__main__":
    main()
