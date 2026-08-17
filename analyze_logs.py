import polars as pl
import os
import sys
import glob
import re

sys.stdout.reconfigure(encoding='utf-8')

def get_target_parquet_file(input_arg: str = None) -> str:
    outputs_dir = "data/outputs"
    
    # 1. Nếu người dùng truyền số nguyên (vd: 1, 2, 3...)
    if input_arg and input_arg.isdigit():
        target = os.path.join(outputs_dir, f"audit_log_{input_arg}.parquet")
        if os.path.exists(target):
            return target
        print(f"[!] Khong tim thay tep: {target}")

    # 2. Nếu người dùng truyền thẳng tên file hoặc đường dẫn
    if input_arg and os.path.exists(input_arg):
        return input_arg
    if input_arg and os.path.exists(os.path.join(outputs_dir, input_arg)):
        return os.path.join(outputs_dir, input_arg)

    # 3. Mặc định: Tự động tìm file có số thứ tự lớn nhất (Lần chạy mới nhất)
    pattern = os.path.join(outputs_dir, "audit_log_*.parquet")
    files = glob.glob(pattern)
    if files:
        # Sắp xếp theo số thứ tự tự tăng
        def extract_num(f):
            m = re.search(r"audit_log_(\d+)\.parquet$", f)
            return int(m.group(1)) if m else 0
        latest_file = max(files, key=extract_num)
        return latest_file

    # Fallback về file audit_log.parquet nếu có
    fallback = os.path.join(outputs_dir, "audit_log.parquet")
    if os.path.exists(fallback):
        return fallback

    return None

def analyze_telemetry(file_path: str):
    if not file_path or not os.path.exists(file_path):
        print(f"[!] Khong tim thay tep log Parquet nao de phan tich!")
        print("💡 Huong dan: Chay 'python analyze_logs.py <so_thu_tu_hoac_ten_file>'")
        print("   Vi du: python analyze_logs.py 2   (se mo audit_log_2.parquet)")
        return

    print("=================================================================")
    print(f" DYNAMIC TELEMETRY AUDIT REPORT: [{os.path.basename(file_path)}]")
    print("=================================================================\n")

    df = pl.read_parquet(file_path)
    print(f"[*] Tong so su kien I/O bat duoc: {df.height}\n")

    # 1. Thống kê theo Giao thức
    print("--- [1] Thong ke theo Giao thuc (Protocol) ---")
    proto_summary = df.group_by("protocol").agg(
        pl.len().alias("total_events"),
        pl.sum("payload_size").alias("total_bytes")
    )
    print(proto_summary)
    print("-" * 65)

    # 2. Thống kê theo Tên miền & Host mục tiêu
    print("\n--- [2] Top Tên Miền / Endpoints Gọi Nhiều Nhất ---")
    host_summary = df.group_by(["protocol", "target_host", "method"]).agg(
        pl.len().alias("calls_count"),
        pl.col("path_or_channel").first().alias("sample_path")
    ).sort("calls_count", descending=True)
    print(host_summary)
    print("-" * 65)

    # 3. Phân loại riêng: Các Endpoint Thông thường vs Request Error/Missing
    error_requests = df.filter(pl.col("path_or_channel").str.contains("error"))
    print(f"\n--- [3] Thong ke cac Request Error/Missing ({error_requests.height} events) ---")
    if error_requests.height > 0:
        err_summary = error_requests.group_by(["protocol", "target_host", "path_or_channel"]).agg(
            pl.len().alias("count")
        ).sort("count", descending=True)
        print(err_summary.head(10))
    print("-" * 65)

    # 4. Chi tiết các cuộc gọi API / Dữ liệu nghiệp vụ
    api_calls = df.filter(~pl.col("path_or_channel").str.contains("error"))
    print(f"\n--- [4] Chi Tiet Cac Cuoc Goi API / Du Lieu Khac ({api_calls.height} events) ---")
    api_summary = api_calls.group_by(["protocol", "target_host", "path_or_channel", "method"]).agg(
        pl.len().alias("count")
    ).sort("count", descending=True)
    print(api_summary.head(15))

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    target_parquet = get_target_parquet_file(arg)
    analyze_telemetry(target_parquet)
