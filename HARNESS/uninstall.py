#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
import entry_block


def _latest_backup(backup_dir: Path, *patterns: str) -> Path | None:
    if not backup_dir.exists():
        return None
    for pattern in patterns:
        matches = sorted(backup_dir.glob(pattern), reverse=True)
        if matches:
            return matches[0]
    return None


def main():
    harness = Path(__file__).parent.resolve()
    home = Path.home()
    entry = home / ".claude" / "CLAUDE.md"
    gemini_entry = home / ".gemini" / "GEMINI.md"
    copilot_entry1 = home / ".github" / "copilot-instructions.md"
    copilot_entry2 = home / ".copilot" / "copilot-instructions.md"
    opencode_entry = home / ".config" / "opencode" / "AGENTS.md"
    src = harness / "CLAUDE.md"
    backup_dir = harness / "backup"

    # Claude Code 與 Antigravity：只移除引用區塊，使用者自己的內容保留
    messages = {
        "removed": "[OK] 已移除引用，其餘內容保留",
        "deleted": "[OK] 已移除（檔案沒有其他內容）",
        "absent": "[跳過] 沒有本 harness 的引用，不動它",
    }
    legacy_entries: set[Path] = set()
    for path in (entry, gemini_entry):
        if entry_block.is_legacy_link(path):
            legacy_entries.add(path)
        print(f"{messages[entry_block.remove_block(path)]}：{path}")
    if entry_block.unlink_pointer(harness, home):
        print(f"[OK] 已移除連結：{entry_block.pointer(home)}")

    # 處理 Copilot 與 OpenCode symlink
    removed_symlinks: set[Path] = set()
    for link in (copilot_entry1, copilot_entry2, opencode_entry):
        if link.is_symlink():
            if Path(link.resolve()) == Path(src.resolve()):
                link.unlink()
                removed_symlinks.add(link)
                print(f"[OK] 已移除 symlink：{link}")
            else:
                print(f"[跳過] {link} 是 symlink，但指向別處（{link.readlink()}），不動它")
        elif link.exists():
            print(f"[跳過] {link} 是一般檔案，不是本 harness 安裝的 symlink，不動它")
        else:
            print(f"[OK] {link} 不存在，無需移除")

    # 僅當移除的是「整個檔案被 symlink 取代」的入口時，才從 backup/ 還原
    restore_specs = [
        (entry, entry in legacy_entries, ("CLAUDE.md.replaced.*.md", "CLAUDE.md.original.*.md")),
        (gemini_entry, gemini_entry in legacy_entries, ("GEMINI.md.replaced.*.md",)),
        (copilot_entry1, copilot_entry1 in removed_symlinks, ("copilot-instructions.md.replaced.*.md",)),
        (copilot_entry2, copilot_entry2 in removed_symlinks, ("copilot-instructions.md.replaced.*.md",)),
        (opencode_entry, opencode_entry in removed_symlinks, ("AGENTS.md.replaced.*.md",)),
    ]
    for path, should_restore, patterns in restore_specs:
        if not should_restore or path.exists():
            continue
        backup = _latest_backup(backup_dir, *patterns)
        if backup:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(backup.read_bytes())
            print(f"[還原] {backup} → {path}")
        else:
            print(f"[提示] backup/ 沒有可還原的備份，{path} 維持不存在")

    print("")
    print(f"解除安裝完成。repo 與 backup/ 皆未刪除，重新安裝請執行：uv run {harness}/install.py")


if __name__ == "__main__":
    main()

