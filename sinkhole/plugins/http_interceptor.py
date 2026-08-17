import json
import asyncio
from fastapi import Request, Response
from rules.mock_rules import MockRuleEngine
from data_writer import TelemetryDataWriter

class HttpInterceptor:
    def __init__(self, rule_engine: MockRuleEngine, writer: TelemetryDataWriter):
        self.rule_engine = rule_engine
        self.writer = writer

    async def handle_catch_all(self, request: Request, full_path: str = "") -> Response:
        host = request.headers.get("host", "unknown_host")
        method = request.method
        path = "/" + full_path
        if request.url.query:
            path += f"?{request.url.query}"
            
        body = await request.body()
        headers_dict = dict(request.headers)
        headers_json = json.dumps(headers_dict)
        
        # =========================================================================
        # 1. CƠ CHẾ BỎ QUA GIAO THỨC SOAP (SOAP BYPASS FILTER)
        # =========================================================================
        content_type = request.headers.get("content-type", "").lower()
        soap_action = request.headers.get("soapaction", "")
        
        is_soap = (
            "text/xml" in content_type or
            "application/soap+xml" in content_type or
            soap_action != "" or
            b"<soap:Envelope" in body or
            b"<soapenv:Envelope" in body or
            b"<s:Envelope" in body or
            "/soap" in path.lower() or
            ".asmx" in path.lower() or
            "?wsdl" in path.lower()
        )

        if is_soap:
            mock_soap_response = b"""<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <StatusResponse xmlns="http://tempuri.org/">
      <Result>Ignored_SOAP_Bypass</Result>
    </StatusResponse>
  </soap:Body>
</soap:Envelope>"""
            return Response(
                content=mock_soap_response,
                status_code=200,
                headers={"Content-Type": "text/xml; charset=utf-8"}
            )

        # =========================================================================
        # 2. GHI NHẬN TOÀN BỘ TELEMETRY (BAO GỒM CẢ CÁC REQUEST ERROR/ASSETS)
        # =========================================================================
        is_wl = self.rule_engine.is_whitelisted(host)
        self.writer.record_event(
            protocol="HTTPS" if request.url.scheme == "https" or "443" in host else "HTTP",
            target_host=host,
            target_port=request.url.port or (443 if "https" in str(request.url) else 80),
            path_or_channel=path,
            method=method,
            headers_json=headers_json,
            payload_bytes=body,
            is_whitelisted=is_wl
        )

        # Lấy phản hồi giả lập từ Mock Rule Engine
        status_code, headers, resp_body = self.rule_engine.match_http_rule(method, host, path, body)

        # Trả về 1x1 transparent PNG nếu là ảnh để app không bị crash UI
        if path.endswith(".png"):
            resp_body = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
            headers["Content-Type"] = "image/png"

        headers["Access-Control-Allow-Origin"] = "*"
        headers["Access-Control-Allow-Methods"] = "*"
        headers["Access-Control-Allow-Headers"] = "*"
        
        return Response(content=resp_body, status_code=status_code, headers=headers)
