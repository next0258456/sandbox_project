import os
import time
import glob
import re
import hashlib
from typing import List, Dict, Any
import pyarrow as pa
import pyarrow.parquet as pq

# Định nghĩa Schema dữ liệu Telemetry chuẩn
LOG_SCHEMA = pa.schema([
    ('timestamp', pa.int64()),
    ('protocol', pa.string()),
    ('target_host', pa.string()),
    ('target_port', pa.int32()),
    ('path_or_channel', pa.string()),
    ('method', pa.string()),
    ('headers_json', pa.string()),
    ('payload_raw', pa.binary()),
    ('payload_size', pa.int64()),
    ('payload_hash', pa.string()),
    ('is_whitelisted', pa.bool_())
])

class TelemetryDataWriter:
    def __init__(self, output_dir: str = "/data/outputs", flush_interval_secs: int = 2):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Tự động tìm số thứ tự lớn nhất hiện tại để sinh tên file tự tăng (audit_log_1.parquet, audit_log_2.parquet...)
        self.output_file = self._get_next_incremental_filename()
        self.buffer: List[Dict[str, Any]] = []
        self.flush_interval = flush_interval_secs
        self.last_flush = time.time()
        print(f"📝 [TelemetryDataWriter] Session Log File created: {self.output_file}")

    def _get_next_incremental_filename(self) -> str:
        pattern = os.path.join(self.output_dir, "audit_log_*.parquet")
        existing_files = glob.glob(pattern)
        max_idx = 0
        for f in existing_files:
            match = re.search(r"audit_log_(\d+)\.parquet$", os.path.basename(f))
            if match:
                idx = int(match.group(1))
                if idx > max_idx:
                    max_idx = idx
        
        # Nếu đã có audit_log cũ (không có số), coi như index 1
        if os.path.exists(os.path.join(self.output_dir, "audit_log.parquet")) and max_idx == 0:
            max_idx = 1

        next_idx = max_idx + 1
        return os.path.join(self.output_dir, f"audit_log_{next_idx}.parquet")

    def record_event(
        self,
        protocol: str,
        target_host: str,
        target_port: int,
        path_or_channel: str,
        method: str,
        headers_json: str,
        payload_bytes: bytes,
        is_whitelisted: bool = False
    ):
        p_bytes = payload_bytes if isinstance(payload_bytes, bytes) else str(payload_bytes).encode('utf-8')
        p_hash = hashlib.sha256(p_bytes).hexdigest() if p_bytes else ""
        
        event = {
            'timestamp': int(time.time() * 1000),
            'protocol': protocol,
            'target_host': target_host,
            'target_port': target_port,
            'path_or_channel': path_or_channel,
            'method': method,
            'headers_json': headers_json,
            'payload_raw': p_bytes,
            'payload_size': len(p_bytes),
            'payload_hash': p_hash,
            'is_whitelisted': is_whitelisted
        }
        self.buffer.append(event)
        print(f"[{protocol}] Captured: {method} {target_host}:{target_port}{path_or_channel} ({len(p_bytes)} bytes)")
        
        if time.time() - self.last_flush >= self.flush_interval:
            self.flush()

    def flush(self):
        if not self.buffer:
            return
        
        events = self.buffer.copy()
        self.buffer.clear()
        self.last_flush = time.time()

        table = pa.Table.from_pylist(events, schema=LOG_SCHEMA)
        
        if os.path.exists(self.output_file):
            try:
                existing_table = pq.read_table(self.output_file)
                combined_table = pa.concat_tables([existing_table, table])
                pq.write_table(combined_table, self.output_file, compression='snappy')
            except Exception as e:
                print(f"[Telemetry] Error appending parquet: {e}")
                pq.write_table(table, self.output_file, compression='snappy')
        else:
            pq.write_table(table, self.output_file, compression='snappy')
            
        print(f"[Telemetry] Flushed {len(events)} events to {self.output_file}")
