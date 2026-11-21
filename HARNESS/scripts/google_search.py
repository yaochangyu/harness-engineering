#!/usr/bin/env python3
"""
Google 搜尋（Playwright 無頭 Chromium + stealth 隱身、偽裝設定）。
Google 會擋 agent-browser / webwright 預設 Firefox，此腳本為已驗證可用的替代做法。

核心 stealth（隱身、偽裝）建議做法：
    - 啟動參數移除自動化特徵：--disable-blink-features=AutomationControlled
    - 指定特定真實的 User-Agent 與 locale（如 zh-TW）
    - 進階反爬場景可搭配 playwright-stealth 工具庫進一步修補瀏覽器指紋

用法：
    uv run --with playwright python HARNESS/scripts/google_search.py "查詢詞"

Chromium 路徑：
    1. 環境變數 CHROMIUM_PATH（指向 chrome 執行檔）
    2. 否則取 Playwright 快取（Windows: %LOCALAPPDATA%\\ms-playwright，
       Linux: ~/.cache/ms-playwright，macOS: ~/Library/Caches/ms-playwright）內最新的 chromium-*
    3. 都找不到就交給 Playwright 預設（需先 `npx playwright install chromium`）

遇到異常流量驗證頁（/sorry/）時只回報，不嘗試繞過。
"""

import glob
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def user_agent() -> str:
    """依平台回傳 User-Agent，避免在 Windows 上宣稱自己是 Linux。"""
    if sys.platform == "win32":
        os_token = "Windows NT 10.0; Win64; x64"
    elif sys.platform == "darwin":
        os_token = "Macintosh; Intel Mac OS X 10_15_7"
    else:
        os_token = "X11; Linux x86_64"
    return (
        f"Mozilla/5.0 ({os_token}) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0.0.0 Safari/537.36"
    )


def playwright_cache_pattern() -> str:
    """依平台決定 Playwright Chromium 的執行檔搜尋樣式。"""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "ms-playwright"
        return str(base / "chromium-*" / "chrome-win64" / "chrome.exe")
    if sys.platform == "darwin":
        # 未在 macOS 實測，目錄結構依 Playwright 慣例推定
        base = Path.home() / "Library" / "Caches" / "ms-playwright"
        return str(base / "chromium-*" / "chrome-mac*" / "Chromium.app" / "Contents" / "MacOS" / "Chromium")
    base = Path.home() / ".cache" / "ms-playwright"
    return str(base / "chromium-*" / "chrome-linux64" / "chrome")


def find_chromium() -> str | None:
    """Return the Chromium executable path, or None to use Playwright's default."""
    env_path = os.environ.get("CHROMIUM_PATH")
    if env_path:
        return env_path
    candidates = sorted(glob.glob(playwright_cache_pattern()))
    return candidates[-1] if candidates else None


def main() -> int:
    if len(sys.argv) < 2:
        print('用法：python google_search.py "查詢詞"', file=sys.stderr)
        return 1
    query = sys.argv[1]

    with sync_playwright() as p:
        launch_args = {
            "headless": True,
            "args": ["--disable-blink-features=AutomationControlled"],
        }
        chromium = find_chromium()
        if chromium:
            launch_args["executable_path"] = chromium
        browser = p.chromium.launch(**launch_args)
        context = browser.new_context(locale="zh-TW", user_agent=user_agent())
        page = context.new_page()
        page.goto(
            "https://www.google.com/search?hl=zh-TW&q=" + query,
            timeout=30000,
        )
        page.wait_for_timeout(2500)

        if "/sorry/" in page.url:
            print("BLOCKED：Google 回傳異常流量驗證頁，未嘗試繞過。請稍後再試或改請使用者提供結果。")
            browser.close()
            return 2

        print(page.url[:80])
        print(page.inner_text("body")[:3000])
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
