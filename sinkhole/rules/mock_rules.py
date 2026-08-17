import json
import re
import os
import yaml
from typing import Tuple, Optional, Dict, Any

class MockRuleEngine:
    def __init__(self, config_path: str = "/app/config.yaml"):
        self.config = {}
        if os.path.exists(config_path):
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    self.config = yaml.safe_load(f) or {}
            except Exception as e:
                print(f"[MockEngine] Error loading config.yaml: {e}")

        sinkhole_cfg = self.config.get("sinkhole", {})
        self.whitelist_domains = sinkhole_cfg.get("whitelist_domains", [
            "cdn.jsdelivr.net",
            "unpkg.com",
            "esm.sh",
            "cdnjs.cloudflare.com",
            "fonts.googleapis.com",
            "fonts.gstatic.com",
            "ajax.googleapis.com",
            "maps.google.com",
            "www.googletagmanager.com",
            "sp.zalo.me",
            "static.accesstrade.vn"
        ])

    def is_whitelisted(self, host: str) -> bool:
        return any(d in host for d in self.whitelist_domains)

    def match_http_rule(self, method: str, host: str, path: str, body: bytes) -> Tuple[int, Dict[str, str], bytes]:
        # 1. API HuggingFace / Parquet endpoints
        if "hf.space" in host or "/api/parquet" in path or "/api/dispatch_parquet" in path:
            return 200, {"Content-Type": "application/octet-stream"}, b"PAR1_DUMMY_PARQUET_OR_ARROW_DATA_STREAM"

        # 2. Mock Arrow IPC stream endpoints
        if "/api/arrow" in path or "/api/dispatch_arrow" in path:
            return 200, {"Content-Type": "application/vnd.apache.arrow.stream"}, b"ARROW_IPC_STREAM_MOCK_BYTES"

        # 3. Phản hồi cho các thư viện ESM modules đặc thù (parquet_wasm, perspective)
        if "parquet_wasm" in path:
            mock_esm = b"""
                export default async function() {};
                export const readParquet = () => ({ intoIPCStream: () => ({ buffer: new ArrayBuffer(0) }) });
            """
            return 200, {"Content-Type": "application/javascript; charset=utf-8"}, mock_esm

        if "apache-arrow" in path or "tableFromIPC" in path:
            mock_esm = b"""
                export const tableFromIPC = () => ({ schema: { fields: [] }, toArray: () => [] });
                export default { tableFromIPC };
            """
            return 200, {"Content-Type": "application/javascript; charset=utf-8"}, mock_esm

        if "perspective" in path:
            mock_esm = b"""
                const worker = async () => ({ table: async () => ({ delete: () => {} }) });
                export default { worker };
                export { worker };
            """
            return 200, {"Content-Type": "application/javascript; charset=utf-8"}, mock_esm

        # 4. Phản hồi cho các thư viện JavaScript thông thường (Leaflet, Deck.gl, Vis-timeline...)
        if path.endswith(".js") or ".js?" in path:
            mock_js = b"""
                // Universal Mock JS Object
                if (typeof window !== 'undefined') {
                    if (!window.L) window.L = { map: () => ({ setView: function(){return this;}, addLayer: function(){return this;}, invalidateSize: function(){} }), tileLayer: () => ({ addTo: function(){} }), popup: () => ({ setLatLng: function(){return this;}, setContent: function(){return this;}, openOn: function(){} }) };
                    if (!window.deck) window.deck = { MapView: function(){}, PolygonLayer: function(){}, TextLayer: function(){} };
                    if (!window.DeckGlLeaflet) window.DeckGlLeaflet = { LeafletLayer: function(){} };
                    if (!window.h3) window.h3 = { h3ToGeo: () => [10.76, 106.66] };
                    if (!window.vis) window.vis = { DataSet: function(){}, Timeline: function(){ return { redraw: function(){} }; } };
                }
            """
            return 200, {"Content-Type": "application/javascript; charset=utf-8"}, mock_js

        # 5. Trả về MIME CSS cho các stylesheet CDN
        if path.endswith(".css") or ".css?" in path:
            return 200, {"Content-Type": "text/css; charset=utf-8"}, b"/* Mock CSS */"

        # 6. Trả về MIME WASM cho file .wasm
        if path.endswith(".wasm") or ".wasm?" in path:
            return 200, {"Content-Type": "application/wasm"}, b"\x00asm\x01\x00\x00\x00"

        # 7. Mock GraphQL endpoints
        if "/graphql" in path:
            mock_gql = {"data": {"user": {"id": "mock-001", "name": "Sandbox Entity", "status": "active"}}}
            return 200, {"Content-Type": "application/json"}, json.dumps(mock_gql).encode('utf-8')

        # 8. Fallback Mock response cho toàn bộ REST API khác
        mock_default = {
            "status": "ok",
            "message": "Intercepted by Air-gapped Sinkhole Server",
            "intercepted_path": path,
            "intercepted_host": host,
            "data": []
        }
        return 200, {"Content-Type": "application/json"}, json.dumps(mock_default).encode('utf-8')
