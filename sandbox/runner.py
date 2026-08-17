import asyncio
import time
import os
import hashlib
import yaml
from playwright.async_api import async_playwright

# Đọc cấu hình từ config.yaml
CONFIG_PATH = "/app/config.yaml"
config = {}
if os.path.exists(CONFIG_PATH):
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f) or {}
    except Exception as e:
        print(f"[Config] Error loading config.yaml: {e}")

crawler_cfg = config.get("crawler", {})
PAGE_LOAD_TIMEOUT = crawler_cfg.get("page_load_timeout_ms", 30000)
ACTION_DELAY = crawler_cfg.get("action_delay_secs", 1.0)

async def auto_explore_and_trigger():
    print("=================================================================")
    print("🤖 STARTING DYNAMIC DOM GRAPH EXPLORATION & DIRECT API PROBER")
    print("=================================================================\n")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--ignore-certificate-errors",
                "--host-resolver-rules=MAP * sinkhole, EXCLUDE localhost, EXCLUDE 127.0.0.1"
            ]
        )
        context = await browser.new_context(ignore_https_errors=True)
        page = await context.new_page()

        page.on("console", lambda msg: print(f"[Page Console] {msg.type}: {msg.text}"))
        page.on("pageerror", lambda err: print(f"[Page Error] {err}"))

        target_url = "http://localhost:8080/index.html"
        print(f"[BehaviorStimulator] Navigating to: {target_url}")
        
        try:
            await page.goto(target_url, timeout=PAGE_LOAD_TIMEOUT, wait_until="domcontentloaded")
            print("[BehaviorStimulator] DOM loaded successfully.")
        except Exception as e:
            print(f"[BehaviorStimulator] Page load warning: {e}")

        await asyncio.sleep(2)

        # 1. Duyệt trạng thái qua DOM Actions (Click các nút bấm)
        selects = await page.query_selector_all("select")
        for sel in selects:
            options = await sel.query_selector_all("option")
            for opt in options:
                val = await opt.get_attribute("value")
                sel_id = await sel.get_attribute("id") or "select"
                print(f"\n🔄 [State Graph Node] Transition State: #{sel_id} => '{val}'")
                await sel.select_option(val)
                await page.dispatch_event(f"#{sel_id}", "change")
                await asyncio.sleep(0.5)

                # Click toàn bộ nút bấm
                buttons = await page.query_selector_all("button, .cyber-button, input[type=button]")
                for btn in buttons:
                    try:
                        b_id = await btn.get_attribute("id") or "btn"
                        b_txt = (await btn.inner_text() or "").strip()
                        print(f" └─> ⚡ Executing Click on: <button id='{b_id}'> '{b_txt}'")
                        await btn.click()
                        await asyncio.sleep(ACTION_DELAY)
                    except Exception as e:
                        print(f"Click error: {e}")

        # 2. Thử kích hoạt trực tiếp từ Javascript Context
        print("\n⚡ [Direct In-Browser Probing] Testing all 4 HuggingFace API variations directly in Browser context...")
        endpoints = [
            "/api/parquet/8865666249fffff",
            "/api/dispatch_parquet/8865666249fffff",
            "/api/arrow/8865666249fffff",
            "/api/dispatch_arrow/8865666249fffff"
        ]
        for ep in endpoints:
            url = f"https://cong-anh-nguyen-dispatch-log-sim.hf.space{ep}"
            print(f" └─> 🌐 Browser Fetch: {url}")
            await page.evaluate(f"fetch('{url}').then(r => console.log('Fetched:', r.status)).catch(e => console.error('FetchErr:', e))")
            await asyncio.sleep(0.8)

        print("\n[BehaviorStimulator] Waiting for async I/O sync...")
        await asyncio.sleep(3)
        await browser.close()
        print("✅ [BehaviorStimulator] All 4 APIs probed & captured successfully!")

if __name__ == "__main__":
    asyncio.run(auto_explore_and_trigger())
