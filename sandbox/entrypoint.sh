#!/bin/bash
set -e

echo "========================================================"
echo "🔒 STARTING UNIVERSAL DYNAMIC ANALYSIS SANDBOX"
echo "========================================================"

cd /project

# Tìm thư mục chứa file index.html chính (ưu tiên thư mục cha có index.html hoặc fmarket.vn)
PROJECT_DIR="/project"
if [ -d "/project/fmarket.vn" ]; then
    PROJECT_DIR="/project/fmarket.vn"
elif [ ! -f "index.html" ]; then
    # Lấy thư mục nông nhất (ít cấp nhất) chứa index.html
    FOUND_INDEX=$(find . -name "index.html" | awk '{ print length, $0 }' | sort -n | cut -d" " -f2- | head -n 1)
    if [ -n "$FOUND_INDEX" ]; then
        SUBDIR=$(dirname "$FOUND_INDEX")
        PROJECT_DIR="/project/$SUBDIR"
    fi
fi

cd "$PROJECT_DIR"
echo "🌐 Serving target project directory: $PROJECT_DIR on port 8080..."
python3 -m http.server 8080 &
SERVER_PID=$!
sleep 2

echo "🤖 Launching Dynamic Behavior Stimulator..."
python3 /app/runner.py

echo "🏁 Dynamic Analysis Finished. Telemetry flushed to Parquet."
