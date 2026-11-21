#!/usr/bin/env python3
"""
Interactive CLI tool selector for harness-install.
Discovers installed AI tools and lets users choose which to symlink.
"""

import json
import os
import shutil
import sys
import subprocess
from typing import Dict, List, Tuple

# 子程序輸出與 emoji 在 Windows 管線重導時可能是 cp950，統一改成 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Tool packages mapping (from PowerShell script equivalents)
TOOL_PACKAGES = {
    "claude": ["claude"],
    "copilot": ["copilot", "@github/copilot"],
    "codex": ["codex", "codex-cli"],
    "opencode": ["opencode", "oh-my-claudecode"],
    "gemini": ["gemini", "google-gemini-cli"],
    "hermes": ["hermes"],
    "antigravity": ["antigravity", "codex-antigravity", "agy"],
}


def discover_tool_in_path() -> Dict[str, str]:
    """Scan PATH for installed tools (shutil.which 同時處理 Windows 的 PATHEXT)。"""
    tools = {}
    for tool_name, pkgs in TOOL_PACKAGES.items():
        for cmd in [tool_name] + pkgs:
            path = shutil.which(cmd)
            if path and os.path.isfile(path) and os.access(path, os.X_OK):
                tools[tool_name] = path
                break
    return tools


def npm_global_bin_dir(npm: str) -> str | None:
    """取得 npm 全域 bin 目錄：Unix 在 <prefix>/bin，Windows 直接在 <prefix>。"""
    try:
        result = subprocess.run(
            [npm, "config", "get", "prefix"],
            stdin=subprocess.DEVNULL,  # 探索用子程序不可讀取使用者的 stdin
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )
    except (subprocess.TimeoutExpired, OSError):
        return None
    prefix = result.stdout.strip()
    if not prefix:
        return None
    return prefix if sys.platform == "win32" else os.path.join(prefix, "bin")


def discover_tool_in_npm_global() -> Dict[str, str]:
    """Scan npm global packages for installed tools."""
    tools = {}
    npm = shutil.which("npm")
    if not npm:
        return tools
    try:
        result = subprocess.run(
            [npm, "list", "-g", "--json"],
            stdin=subprocess.DEVNULL,  # 探索用子程序不可讀取使用者的 stdin
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        if result.returncode != 0:
            return tools
        dependencies = json.loads(result.stdout).get("dependencies", {})
    except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError):
        return tools

    bin_dir = None
    for tool_name, packages in TOOL_PACKAGES.items():
        if not any(pkg in dependencies for pkg in packages):
            continue
        if bin_dir is None:
            bin_dir = npm_global_bin_dir(npm)
            if not bin_dir:
                break
        # Windows 上 npm 的 bin 是 .cmd 包裝檔，需一併檢查
        names = [tool_name, tool_name + ".cmd"] if sys.platform == "win32" else [tool_name]
        for name in names:
            bin_path = os.path.join(bin_dir, name)
            if os.path.isfile(bin_path) and os.access(bin_path, os.X_OK):
                tools[tool_name] = bin_path
                break
    return tools


def discover_tools() -> Dict[str, str]:
    """Discover all installed tools."""
    tools = {}
    tools.update(discover_tool_in_path())
    tools.update(discover_tool_in_npm_global())
    return tools


def interactive_selection(tools: Dict[str, str]) -> List[Tuple[str, str]]:
    """Interactive tool selection UI."""
    if not tools:
        print("❌ 沒有找到任何 AI CLI 工具")
        return []

    print("\n🔍 找到的 AI 工具：\n")
    sorted_tools = sorted(tools.items())
    for i, (name, path) in enumerate(sorted_tools, 1):
        print(f"  {i}. {name:12} → {path}")

    print("\n選擇方式：")
    print("  a  - 全選")
    print("  1,2,3 - 指定編號（用逗號分隔）")
    print("  skip - 跳過")

    while True:
        try:
            choice = input("\n請選擇 (a/編號/skip): ").strip().lower()
        except EOFError:
            # 無互動輸入（例如 stdin 被關閉）時視為跳過
            return []

        if choice == "skip":
            return []

        if choice == "a":
            return sorted_tools

        try:
            indices = [int(x.strip()) - 1 for x in choice.split(",")]
            selected = [sorted_tools[i] for i in indices if 0 <= i < len(sorted_tools)]
            if selected:
                return selected
        except (ValueError, IndexError):
            pass

        print("❌ 輸入無效，請重試")


def format_output(selected: List[Tuple[str, str]]) -> str:
    """Format selected tools as tool=/path output."""
    return ",".join(f"{name}={path}" for name, path in selected)


def main():
    tools = discover_tools()

    if not tools:
        print("❌ 沒有找到任何 AI CLI 工具")
        print("\n需要安裝：")
        for tool_name in TOOL_PACKAGES.keys():
            print(f"  - {tool_name}")
        sys.exit(1)

    selected = interactive_selection(tools)

    if not selected:
        print("⏭️  跳過 CLI 工具 symlink")
        sys.exit(0)

    output = format_output(selected)
    print(f"\n✅ 已選擇：{output}")
    print(output)


if __name__ == "__main__":
    main()
