#!/usr/bin/env python3
import difflib
import sys
from datetime import datetime
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
TODAY = datetime.now().strftime("%Y-%m-%d")


def relink_cmd(src: Path, dst: Path) -> str:
    """依平台給出重建 symlink 的指令。"""
    if IS_WINDOWS:
        return f'New-Item -ItemType SymbolicLink -Path "{dst}" -Target "{src}" -Force'
    return f"ln -sf {src} {dst}"


def copy_cmd(src: Path, dst: Path) -> str:
    """依平台給出複製檔案的指令。"""
    if IS_WINDOWS:
        return f'Copy-Item "{src}" "{dst}"'
    return f"cp {src} {dst}"


def print_installer_diff(src: Path, entry: Path) -> None:
    """取代 `diff | head | sed`：以 difflib 輸出前 40 行差異（+ 為安裝器新增）。"""
    try:
        a = src.read_text(encoding="utf-8").splitlines()
        b = entry.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as error:
        print(f"  │ （無法讀取差異：{error}）")
        return
    diff_lines = [
        line for line in difflib.unified_diff(a, b, fromfile=str(src), tofile=str(entry), lineterm="")
        if not line.startswith(("---", "+++", "@@")) and line[:1] in ("+", "-")
    ]
    for line in diff_lines[:40]:
        print(f"  │ {line}")


def main():
    harness = Path(__file__).parent.resolve()
    entry = Path.home() / ".claude" / "CLAUDE.md"
    gemini_entry = Path.home() / ".gemini" / "GEMINI.md"
    copilot_entry1 = Path.home() / ".github" / "copilot-instructions.md"
    copilot_entry2 = Path.home() / ".copilot" / "copilot-instructions.md"
    src = harness / "CLAUDE.md"
    problems = 0

    print("=== harness 健康檢查 ===")

    if entry.is_symlink() and Path(entry.resolve()) == Path(src.resolve()):
        print(f"[OK] 入口 symlink 正常：~/.claude/CLAUDE.md → {src}")
    else:
        problems = 1
        print("[問題] ~/.claude/CLAUDE.md 不再指向制度庫（可能被安裝器覆蓋成普通檔案）")
        if entry.exists() and not entry.is_symlink():
            print("  ├─ 以下是安裝器寫入的內容與制度庫版本的差異（+ 開頭為安裝器新增）：")
            print_installer_diff(src, entry)
            print("  ├─ 修復步驟：")
            print(f"  │  1. 有價值的新增內容 → 搬到 {harness}/rules/ 新子檔，並在 {src} 路由表加一行")
            print(f"  │  2. 先備份安裝器版本：{copy_cmd(entry, harness / 'backup' / f'CLAUDE.md.installer.{TODAY}.md')}")
            print(f"  └─ 3. 還原入口：{relink_cmd(src, entry)}")
        else:
            print(f"  └─ 修復：{relink_cmd(src, entry)}")

    if gemini_entry.is_symlink() and Path(gemini_entry.resolve()) == Path(src.resolve()):
        print(f"[OK] Gemini 入口 symlink 正常：~/.gemini/GEMINI.md → {src}")
    else:
        problems = 1
        print("[問題] ~/.gemini/GEMINI.md 不再指向制度庫（可能被安裝器覆蓋成普通檔案）")
        if gemini_entry.exists() and not gemini_entry.is_symlink():
            print("  ├─ 以下是安裝器寫入的內容與制度庫版本的差異（+ 開頭為安裝器新增）：")
            print_installer_diff(src, gemini_entry)
            print("  ├─ 修復步驟：")
            print(f"  │  1. 有價值的新增內容 → 搬到 {harness}/rules/ 新子檔，並在 {src} 路由表加一行")
            print(f"  │  2. 先備份安裝器版本：{copy_cmd(gemini_entry, harness / 'backup' / f'GEMINI.md.installer.{TODAY}.md')}")
            print(f"  └─ 3. 還原入口：{relink_cmd(src, gemini_entry)}")
        else:
            print(f"  └─ 修復：{relink_cmd(src, gemini_entry)}")

    for copilot_entry in [copilot_entry1, copilot_entry2]:
        if copilot_entry.is_symlink() and Path(copilot_entry.resolve()) == Path(src.resolve()):
            print(f"[OK] Copilot 入口 symlink 正常：{copilot_entry} → {src}")
        else:
            problems = 1
            print(f"[問題] {copilot_entry} 不再指向制度庫（可能被安裝器覆蓋成普通檔案）")
            if copilot_entry.exists() and not copilot_entry.is_symlink():
                print("  ├─ 以下是安裝器寫入的內容與制度庫版本的差異（+ 開頭為安裝器新增）：")
                print_installer_diff(src, copilot_entry)
                print("  ├─ 修復步驟：")
                print(f"  │  1. 有價值的新增內容 → 搬到 {harness}/rules/ 新子檔，並在 {src} 路由表加一行")
                print(f"  │  2. 先備份安裝器版本：{copy_cmd(copilot_entry, harness / 'backup' / f'copilot-instructions.md.installer.{TODAY}.md')}")
                print(f"  └─ 3. 還原入口：{relink_cmd(src, copilot_entry)}")
            else:
                print(f"  └─ 修復：{relink_cmd(src, copilot_entry)}")

    lines = sum(1 for _ in open(src, encoding="utf-8")) if src.exists() else 0
    if lines <= 60:
        print(f"[OK] 制度庫 CLAUDE.md 為 {lines} 行（門檻 60）")
    else:
        problems = 1
        print(f"[問題] 制度庫 CLAUDE.md 已達 {lines} 行（>60），可能被安裝器 append 汙染或制度退化")
        print(f"  └─ 比對備份找出多出來的內容：diff {harness}/backup/CLAUDE.md.original.2026-07-03.md {src}")
        print(f"     （若有 git 歷史，改用 git -C {harness} diff CLAUDE.md）")

    known_rules = {"context7.md"}
    rules_dir = Path.home() / ".claude" / "rules"
    if rules_dir.exists():
        for f in rules_dir.glob("*.md"):
            base = f.name
            if base not in known_rules:
                problems = 1
                print(f"[注意] ~/.claude/rules/{base} 是新出現的自動載入檔（每個 session 都會吃 token）")
                print(f"  └─ 檢視內容後決定：留著（真的每次都需要）或搬到 {harness}/rules/ 改為按需讀取")

    required_files = [
        "CLAUDE.md", "README.md", "model-dispatch.md", "judgment-rubrics.md",
        "delegation-templates.md", "maintenance-protocol.md", "letter-to-future-sessions.md",
        "diagnosis.md", "rules/git.md", "rules/workflow-v2.md", "rules/dotnet.md", "rules/tools.md"
    ]
    missing = []
    for f in required_files:
        if not (harness / f).exists():
            problems = 1
            missing.append(f)
            print(f"[問題] 缺檔：{harness}/{f}（從 backup/ 或 git 歷史還原）")

    if not missing:
        print(f"[OK] 制度庫 {len(required_files)} 個關鍵檔齊全")

    print("========================")
    if problems == 0:
        print("結果：全部通過，機制生效中。")
    else:
        print("結果：發現問題，請依上方指示修復（修完再跑一次本腳本確認）。")
    sys.exit(problems)


if __name__ == "__main__":
    main()
