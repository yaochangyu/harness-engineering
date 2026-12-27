#!/usr/bin/env python3
"""入口檔的引用區塊：在使用者自己的 CLAUDE.md / GEMINI.md 加一行引用，不取代原有內容。

引用與路由都經過固定連結 ~/.claude/harness → 制度庫目錄，搬家後只要重建這個連結。
只用於支援引用家目錄檔案的 agent；Copilot、OpenCode 不支援，仍用 symlink。
"""
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

START = "<!-- harness:start -->"
END = "<!-- harness:end -->"
TARGET = "~/.claude/harness/CLAUDE.md"
# 兩個 agent 的引用語法不同
IMPORTS = {"CLAUDE.md": f"@{TARGET}", "GEMINI.md": f"@[harness]({TARGET})"}
_BLOCK = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)


def _read(path: Path) -> str:
    # surrogateescape：非 UTF-8 的位元組與換行字元都原樣保留
    return path.read_bytes().decode("utf-8", "surrogateescape") if path.is_file() else ""


def _write(path: Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8", "surrogateescape"))


def block_for(entry: Path) -> str:
    return f"{START}\n{IMPORTS[entry.name]}\n{END}"


def has_block(entry: Path) -> bool:
    return block_for(entry) in _read(entry).replace("\r\n", "\n")


def is_legacy_link(entry: Path) -> bool:
    """舊版安裝留下、直接指向制度庫 CLAUDE.md 的 symlink（含已斷掉的）。"""
    return entry.is_symlink() and entry.resolve().parts[-2:] == ("HARNESS", "CLAUDE.md")


def pointer(home: Path) -> Path:
    return home / ".claude" / "harness"


def rel_target(link: Path, target: Path) -> Path:
    """回傳 target 相對於 link 所在目錄的路徑；跨磁碟機時退回絕對路徑。"""
    try:
        return Path(os.path.relpath(target, link.parent))
    except ValueError:
        return target


def link_pointer(harness: Path, home: Path) -> Path:
    """建立或更新 ~/.claude/harness；同名的一般資料夾若有內容會丟出 OSError，不覆蓋。"""
    link = pointer(home)
    link.parent.mkdir(parents=True, exist_ok=True)
    target = rel_target(link, harness)
    if link.exists() and os.path.samefile(link, harness):
        if not link.is_symlink() or link.readlink() == target:
            return link
    if link.is_symlink():
        link.unlink()
    elif os.path.lexists(link):
        os.rmdir(link)  # Windows junction 或空資料夾
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        if sys.platform != "win32":
            raise
        # junction 不需要系統管理員權限，且必須使用絕對路徑
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(harness)], check=True, capture_output=True)
    return link


def unlink_pointer(harness: Path, home: Path) -> bool:
    link = pointer(home)
    if not link.exists() or not os.path.samefile(link, harness):
        return False
    link.unlink() if link.is_symlink() else os.rmdir(link)
    return True


def _replaced_content(entry: Path, src: Path, backup_dir: Path) -> str:
    """舊版安裝改用 symlink 前備份的使用者原內容；備份若是制度庫的副本就不放回，避免重複載入。"""
    backups = sorted(backup_dir.glob(f"{entry.name}.replaced.*.md"), reverse=True)
    if not backups:
        return ""
    text = _read(backups[0])
    heading = next((line for line in _read(src).splitlines() if line.startswith("## ")), None)
    if heading and heading in text:
        print(f"[提示] {backups[0]} 含制度庫內容，未放回 {entry}，需要的部分請手動搬回")
        return ""
    print(f"[還原] {backups[0]} → {entry}")
    return text


def add_block(entry: Path, src: Path, backup_dir: Path) -> str:
    """加入或更新引用區塊，回傳 unchanged / added；原有內容保留並先備份。

    舊版 symlink 升級時，放回當初被取代掉的內容。
    """
    legacy = is_legacy_link(entry)
    old = _replaced_content(entry, src, backup_dir) if legacy else _read(entry)
    if old and old == _read(src):
        old = ""  # 舊版在不能建 symlink 時留下的整份副本
    elif has_block(entry) and not legacy:
        return "unchanged"

    block = block_for(entry)
    if _BLOCK.search(old):
        new = _BLOCK.sub(lambda _: block, old, count=1)
    else:
        new = f"{old.rstrip()}\n\n{block}\n" if old.strip() else f"{block}\n"

    if old and not legacy:  # legacy 的內容本來就在 backup/
        backup = backup_dir / f"{entry.name}.replaced.{datetime.now():%Y-%m-%d}.md"
        if not backup.exists():
            backup_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(entry, backup)
            print(f"[備份] 原本的 {entry} → {backup}")
    entry.parent.mkdir(parents=True, exist_ok=True)
    if legacy:
        entry.unlink()
    _write(entry, new)
    return "added"


def remove_block(entry: Path) -> str:
    """移除引用區塊，回傳 removed / deleted（檔案已無其他內容）/ absent。"""
    if is_legacy_link(entry):
        entry.unlink()
        return "deleted"
    old = _read(entry)
    if not _BLOCK.search(old):
        return "absent"
    new = _BLOCK.sub("", old).strip()
    if new:
        _write(entry, new + "\n")
        return "removed"
    entry.unlink()
    return "deleted"
