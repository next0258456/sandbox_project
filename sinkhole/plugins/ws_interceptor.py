import json
import asyncio
from fastapi import WebSocket, WebSocketDisconnect
from data_writer import TelemetryDataWriter

class WebSocketInterceptor:
    def __init__(self, writer: TelemetryDataWriter):
        self.writer = writer

    async def handle_ws(self, websocket: WebSocket, channel_path: str = ""):
        await websocket.accept()
        host = websocket.headers.get("host", "unknown_ws_host")
        channel = "/" + channel_path
        headers_json = json.dumps(dict(websocket.headers))

        # Ghi log sự kiện kết nối WebSocket
        self.writer.record_event(
            protocol="WS_CONNECT",
            target_host=host,
            target_port=websocket.url.port or 80,
            path_or_channel=channel,
            method="CONNECT",
            headers_json=headers_json,
            payload_bytes=b""
        )
        print(f"[WS] Established connection on channel: {channel} (Host: {host})")

        try:
            while True:
                # Bắt cả text lẫn binary frames
                message = await websocket.receive()
                if "text" in message:
                    text_data = message["text"]
                    self.writer.record_event(
                        protocol="WS_FRAME",
                        target_host=host,
                        target_port=80,
                        path_or_channel=channel,
                        method="TEXT_FRAME",
                        headers_json="",
                        payload_bytes=text_data.encode('utf-8')
                    )
                    # Phản hồi giả lập để duy trì kết nối
                    await websocket.send_text(json.dumps({
                        "event": "ack",
                        "status": "received",
                        "echo": text_data
                    }))
                elif "bytes" in message:
                    bin_data = message["bytes"]
                    self.writer.record_event(
                        protocol="WS_FRAME",
                        target_host=host,
                        target_port=80,
                        path_or_channel=channel,
                        method="BINARY_FRAME",
                        headers_json="",
                        payload_bytes=bin_data
                    )
                    await websocket.send_bytes(b'{"status":"ack_binary"}')
        except WebSocketDisconnect:
            print(f"[WS] Disconnected: {channel}")
            self.writer.record_event(
                protocol="WS_DISCONNECT",
                target_host=host,
                target_port=80,
                path_or_channel=channel,
                method="DISCONNECT",
                headers_json="",
                payload_bytes=b""
            )
        except Exception as e:
            print(f"[WS] Error: {e}")
