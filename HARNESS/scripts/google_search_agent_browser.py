#!/usr/bin/env python3
"""
Google 搜尋（agent-browser + 偽裝設定）。與 google_search.py 使用相同設定。

用法：
    python3 HARNESS/scripts/google_search_agent_browser.py "查詢詞"

Chromium 路徑：
    1. 環境變數 CHROMIUM_PATH（指向 chrome 執行檔）
    2. 否則取 ~/.cache/ms-playwright/ 內最新的 chromium-*/chrome-linux64/chrome

被阻擋（網址含 /sorry/）時回傳 exit code 2，不嘗試繞過驗證。
需要已安裝 agent-browser CLI。
"""

import glob
import os
import subprocess
import sys
import urllib.parse
import uuid
from pathlib import Path

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/130.0.0.0 Safari/537.36"
)
CHROMIUM_ARG = "--disable-blink-features=AutomationControlled"


def find_chromium() -> str | None:
    """Return the Chromium executable path, or None if not found."""
    env_path = os.environ.get("CHROMIUM_PATH")
    if env_path:
        return env_path
    pattern = str(Path.home() / ".cache" / "ms-playwright" / "chromium-*" / "chrome-linux64" / "chrome")
    candidates = sorted(glob.glob(pattern))
    return candidates[-1] if candidates else None


def run(session: str, *args: str) -> str:
    """Run one agent-browser command in the given session and return stdout."""
    result = subprocess.run(
        ["agent-browser", "--session", session, *args],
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
                "agent-browser",
                "--session", session,
                "--executable-path", chromium,
                "--args", CHROMIUM_ARG,
                "--user-agent", USER_AGENT,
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
