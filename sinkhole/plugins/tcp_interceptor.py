import asyncio
from data_writer import TelemetryDataWriter

class RawTcpInterceptor:
    def __init__(self, writer: TelemetryDataWriter, port: int = 9000):
        self.writer = writer
        self.port = port
        self.server = None

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        peer = writer.get_extra_info('peername')
        client_ip = peer[0] if peer else "unknown"
        print(f"[RawTCP] New connection from {peer}")

        try:
            while True:
                data = await reader.read(4096)
                if not data:
                    break
                
                # Ghi nhận packet thô vào Parquet
                self.writer.record_event(
                    protocol="RAW_TCP",
                    target_host=client_ip,
                    target_port=self.port,
                    path_or_channel=f"tcp_stream_{self.port}",
                    method="TCP_PACKET",
                    headers_json="",
                    payload_bytes=data
                )
                
                # Phản hồi lại ACK thô
                writer.write(b"ACK\n")
                await writer.drain()
        except Exception as e:
            print(f"[RawTCP] Socket error: {e}")
        finally:
            writer.close()
            await writer.wait_closed()

    async def start(self):
        self.server = await asyncio.start_server(self.handle_client, '0.0.0.0', self.port)
        print(f"[RawTCP] Listening for raw sockets on port {self.port}...")
