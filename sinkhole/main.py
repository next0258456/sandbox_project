import asyncio
import os
import atexit
import ssl
from fastapi import FastAPI, Request, WebSocket, Response
from fastapi.middleware.cors import CORSMiddleware
from data_writer import TelemetryDataWriter
from rules.mock_rules import MockRuleEngine
from plugins.http_interceptor import HttpInterceptor
from plugins.ws_interceptor import WebSocketInterceptor
from plugins.tcp_interceptor import RawTcpInterceptor

app = FastAPI(title="Air-Gapped Multi-Protocol Sinkhole")

# Khởi tạo các Core Components
writer = TelemetryDataWriter(output_dir="/data/outputs", flush_interval_secs=1)
rule_engine = MockRuleEngine()
http_plugin = HttpInterceptor(rule_engine, writer)
ws_plugin = WebSocketInterceptor(writer)
tcp_plugin = RawTcpInterceptor(writer, port=9000)

# Flush log khi server tắt
@app.on_event("shutdown")
def shutdown_event():
    print("[Sinkhole] Server shutting down, flushing remaining logs...")
    writer.flush()

# Khởi chạy Raw TCP Socket song song
@app.on_event("startup")
async def startup_event():
    asyncio.create_task(tcp_plugin.start())
    print("🚀 Sinkhole Server online! Intercepting HTTP (80), HTTPS (443), WS, WebRTC, TCP (9000)...")

# Handlers cho CORS Preflight
@app.options("/{full_path:path}")
async def options_handler(full_path: str):
    headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "*",
        "Access-Control-Allow-Headers": "*",
    }
    return Response(status_code=200, headers=headers)

# Catch-all cho WebSocket
@app.websocket("/ws/{full_path:path}")
@app.websocket("/{full_path:path}")
async def websocket_catch_all(websocket: WebSocket, full_path: str = ""):
    await ws_plugin.handle_ws(websocket, full_path)

# Catch-all cho HTTP/REST/GraphQL/WebRTC
@app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD"])
async def catch_all_http(request: Request, full_path: str = ""):
    return await http_plugin.handle_catch_all(request, full_path)

if __name__ == "__main__":
    import uvicorn
    # Chạy uvicorn trên cả 80
    uvicorn.run(app, host="0.0.0.0", port=80)
