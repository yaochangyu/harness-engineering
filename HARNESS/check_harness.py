#!/usr/bin/env python3
import difflib
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
import entry_block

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


def get_valid_targets(harness: Path, src: Path) -> set[Path]:
    """回傳允許的制度庫 CLAUDE.md 目標路徑（含同一 git repo 所有有效 worktree）。"""
    targets = {src.resolve()}
    try:
        top = subprocess.run(
            ["git", "-C", str(harness), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, check=True, encoding="utf-8",
        ).stdout.strip()
        rel_src = src.resolve().relative_to(Path(top).resolve())
        wt_out = subprocess.run(
            ["git", "-C", str(harness), "worktree", "list", "--porcelain"],
            capture_output=True, text=True, check=True, encoding="utf-8",
        ).stdout
    except (OSError, subprocess.SubprocessError, ValueError):
        return targets

    for block in wt_out.strip().split("\n\n"):
        block_lines = block.splitlines()
        if not block_lines or not block_lines[0].startswith("worktree "):
            continue
        if any(line == "bare" or line.startswith("prunable") for line in block_lines[1:]):
            continue
        candidate = Path(block_lines[0].removeprefix("worktree ")) / rel_src
        if candidate.is_file():
            targets.add(candidate.resolve())
    return targets


def main():
    harness = Path(__file__).parent.resolve()
    home = Path.home()
    src = harness / "CLAUDE.md"
    valid_targets = get_valid_targets(harness, src)
    problems = 0

    print("=== harness 健康檢查 ===")

    copilot_entry1 = home / ".github" / "copilot-instructions.md"
    copilot_entry2 = home / ".copilot" / "copilot-instructions.md"
    link = entry_block.pointer(home)
    link_target = (link / "CLAUDE.md").resolve()
    link_ok = link_target in valid_targets
    install_cmd = f"uv run {harness / 'install.py'}"
    if not link_ok:
        problems = 1
        print(f"[問題] {link} 不存在或沒有指向制度庫，引用與路由都會失效")
        print(f"  └─ 修復：{install_cmd}")
    for entry_path, name, label in (
        (home / ".claude" / "CLAUDE.md", "入口", "~/.claude/CLAUDE.md"),
        (home / ".gemini" / "GEMINI.md", "Gemini 入口", "~/.gemini/GEMINI.md"),
    ):
        if link_ok and entry_block.has_block(entry_path) and not entry_block.is_legacy_link(entry_path):
            print(f"[OK] {name}引用正常：{label} → {link_target}")
            continue
        problems = 1
        reason = "仍是舊版 symlink" if entry_block.is_legacy_link(entry_path) else "沒有載入制度庫（引用不存在或已失效）"
        print(f"[問題] {label} {reason}")
        print(f"  └─ 修復（保留檔案原有內容）：{install_cmd}")

    entries = [
        (copilot_entry1, "Copilot 入口 symlink 正常", str(copilot_entry1), f"copilot-instructions.md.installer.{TODAY}.md"),
        (copilot_entry2, "Copilot 入口 symlink 正常", str(copilot_entry2), f"copilot-instructions.md.installer.{TODAY}.md"),
    ]

    for entry_path, ok_prefix, label, backup_name in entries:
        target = entry_path.resolve() if entry_path.is_symlink() and entry_path.exists() else None
        if target is not None and target in valid_targets:
            print(f"[OK] {ok_prefix}：{label} → {target}")
        elif entry_path.is_file() and not entry_path.is_symlink() and any(
            entry_path.read_bytes() == t.read_bytes() for t in valid_targets
        ):
            print(f"[OK] {ok_prefix}（複製模式）：{label}（制度庫更新後請重跑 install.py 同步）")
        else:
            problems = 1
            print(f"[問題] {label} 不再指向制度庫（可能被安裝器覆蓋成普通檔案）")
            if entry_path.exists() and not entry_path.is_symlink():
                print("  ├─ 以下是安裝器寫入的內容與制度庫版本的差異（+ 開頭為安裝器新增）：")
                print_installer_diff(src, entry_path)
                print("  ├─ 修復步驟：")
                print(f"  │  1. 有價值的新增內容 → 搬到 {harness}/rules/ 新子檔，並在 {src} 路由表加一行")
                print(f"  │  2. 先備份安裝器版本：{copy_cmd(entry_path, harness / 'backup' / backup_name)}")
                print(f"  └─ 3. 還原入口：{relink_cmd(src, entry_path)}")
            else:
                print(f"  └─ 修復：{relink_cmd(src, entry_path)}")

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
        "CLAUDE.md", "README.md", "judgment-rubrics.md",
        "delegation-templates.md", "maintenance-protocol.md",
        "diagnosis.md", "entry_block.py", "rules/git.md", "rules/workflow-v2.md", "rules/model-routing.md", "rules/dotnet.md", "rules/tools.md"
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
