#!/usr/bin/env python3
"""
Google 搜尋（agent-browser + 偽裝設定）。與 google_search.py 使用相同設定。

用法：
    python3 HARNESS/scripts/google_search_agent_browser.py "查詢詞"

Chromium 路徑：
    1. 環境變數 CHROMIUM_PATH（指向 chrome 執行檔）
    2. 否則取 Playwright 快取（Windows: %LOCALAPPDATA%\\ms-playwright，
       Linux: ~/.cache/ms-playwright，macOS: ~/Library/Caches/ms-playwright）內最新的 chromium-*

被阻擋（網址含 /sorry/）時回傳 exit code 2，不嘗試繞過驗證。
需要已安裝 agent-browser CLI。
"""

import glob
import os
import shutil
import subprocess
import sys
import urllib.parse
import uuid
from pathlib import Path

CHROMIUM_ARG = "--disable-blink-features=AutomationControlled"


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
    """Return the Chromium executable path, or None if not found."""
    env_path = os.environ.get("CHROMIUM_PATH")
    if env_path:
        return env_path
    candidates = sorted(glob.glob(playwright_cache_pattern()))
    return candidates[-1] if candidates else None


def agent_browser_cmd() -> str:
    """Windows 上 npm 安裝的 CLI 是 .cmd 檔，需解析完整路徑才能被 subprocess 找到。"""
    return shutil.which("agent-browser") or "agent-browser"


def run(session: str, *args: str) -> str:
    """Run one agent-browser command in the given session and return stdout."""
    result = subprocess.run(
        [agent_browser_cmd(), "--session", session, *args],
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
    )
    return result.stdout


def main() -> int:
    if len(sys.argv) < 2:
        print('用法：python3 google_search_agent_browser.py "查詢詞"', file=sys.stderr)
        return 1
    query = sys.argv[1]

    chromium = find_chromium()
    if not chromium:
        print("找不到 Chromium，請設定 CHROMIUM_PATH 或執行 npx playwright install chromium", file=sys.stderr)
        return 1

    url = "https://www.google.com/search?hl=zh-TW&q=" + urllib.parse.quote(query)
    session = f"gsearch_{uuid.uuid4().hex[:8]}"

    try:
        subprocess.run(
            [
                agent_browser_cmd(),
                "--session", session,
                "--executable-path", chromium,
                "--args", CHROMIUM_ARG,
                "--user-agent", user_agent(),
                "open", url,
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        )
        run(session, "wait", "2500")

        final_url = run(session, "get", "url").strip()
        if "/sorry/" in final_url:
            print("BLOCKED：Google 回傳異常流量驗證頁，未嘗試繞過。", file=sys.stderr)
            return 2

        print(final_url[:80])
        print(run(session, "get", "text", "body")[:3000])
        return 0
    finally:
        try:
            run(session, "close")
        except subprocess.SubprocessError:
            pass


if __name__ == "__main__":
    sys.exit(main())
