#!/usr/bin/env python3
"""entry_block.py：引用區塊的加入、更新、移除，以及 ~/.claude/harness 連結。"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import entry_block as eb  # noqa: E402


def _symlink(link: Path, target: Path, target_is_directory: bool = False) -> None:
    """建立 symlink；Windows 無 symlink 權限（WinError 1314）時略過測試。"""
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except OSError as err:
        if getattr(err, "winerror", None) == 1314:
            raise unittest.SkipTest("Windows 無建立 symlink 權限（需開發人員模式或系統管理員）") from err
        raise


class EntryBlockTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.harness = self.home / "repo" / "HARNESS"
        self.harness.mkdir(parents=True)
        self.src = self.harness / "CLAUDE.md"
        self.src.write_text("# 制度\n", encoding="utf-8")
        self.backup = self.harness / "backup"
        self.entry = self.home / ".claude" / "CLAUDE.md"
        self.entry.parent.mkdir()

    def add(self, entry: Path | None = None) -> str:
        with contextlib.redirect_stdout(io.StringIO()):
            return eb.add_block(entry or self.entry, self.src, self.backup)

    def test_keeps_user_content_and_is_idempotent(self) -> None:
        self.entry.write_text("# 我的規則\n", encoding="utf-8")
        self.assertEqual(self.add(), "added")
        once = self.entry.read_bytes()
        self.assertTrue(once.decode().startswith("# 我的規則\n\n" + eb.START))
        self.assertEqual(self.add(), "unchanged")
        self.assertEqual(self.entry.read_bytes(), once)
        self.assertEqual([p.read_text(encoding="utf-8") for p in self.backup.iterdir()], ["# 我的規則\n"])

    def test_remove_restores_user_content(self) -> None:
        self.entry.write_text("前\n", encoding="utf-8")
        self.add()
        with self.entry.open("a", encoding="utf-8") as f:
            f.write("\n後來別的工具加的\n")
        self.assertEqual(eb.remove_block(self.entry), "removed")
        text = self.entry.read_text(encoding="utf-8")
        self.assertIn("前", text)
        self.assertIn("後來別的工具加的", text)
        self.assertNotIn("harness", text)
        self.assertEqual(eb.remove_block(self.entry), "absent")

    def test_new_file_is_deleted_on_remove(self) -> None:
        self.add()
        self.assertEqual(self.entry.read_text(encoding="utf-8"), eb.block_for(self.entry) + "\n")
        self.assertEqual(eb.remove_block(self.entry), "deleted")
        self.assertFalse(self.entry.exists())

    def test_legacy_symlink_becomes_file_without_touching_repo(self) -> None:
        _symlink(self.entry, self.src)
        self.assertEqual(self.add(), "added")
        self.assertFalse(self.entry.is_symlink())
        self.assertEqual(self.src.read_text(encoding="utf-8"), "# 制度\n")

    def test_legacy_upgrade_restores_replaced_content(self) -> None:
        self.backup.mkdir()
        (self.backup / "CLAUDE.md.replaced.2026-01-01.md").write_text("舊的\n", encoding="utf-8")
        (self.backup / "CLAUDE.md.replaced.2026-02-01.md").write_text("我原本的\n", encoding="utf-8")
        _symlink(self.entry, self.src)
        self.add()
        self.assertEqual(self.entry.read_text(encoding="utf-8"), f"我原本的\n\n{eb.block_for(self.entry)}\n")
        self.assertEqual(len(list(self.backup.iterdir())), 2)

    def test_legacy_upgrade_skips_backup_that_copies_harness(self) -> None:
        self.src.write_text("# 制度\n\n## 核心規則\n", encoding="utf-8")
        self.backup.mkdir()
        (self.backup / "CLAUDE.md.replaced.2026-01-01.md").write_text("## 核心規則\n多的\n", encoding="utf-8")
        _symlink(self.entry, self.src)
        self.add()
        self.assertEqual(self.entry.read_text(encoding="utf-8"), eb.block_for(self.entry) + "\n")

    def test_legacy_full_copy_is_replaced(self) -> None:
        self.entry.write_text("# 制度\n", encoding="utf-8")
        self.add()
        self.assertEqual(self.entry.read_text(encoding="utf-8"), eb.block_for(self.entry) + "\n")

    def test_foreign_symlink_is_kept_and_written_through(self) -> None:
        dotfile = self.home / "dotfiles.md"
        dotfile.write_text("# dotfiles\n", encoding="utf-8")
        _symlink(self.entry, dotfile)
        self.add()
        self.assertTrue(self.entry.is_symlink())
        self.assertIn(eb.START, dotfile.read_text(encoding="utf-8"))

    def test_non_utf8_and_crlf_are_preserved(self) -> None:
        raw = b"\xa4\xa4\xa4\xe5\r\nline\r\n"
        self.entry.write_bytes(raw)
        self.add()
        self.assertTrue(self.entry.read_bytes().startswith(raw.rstrip()))

    def test_stale_block_is_updated_in_place(self) -> None:
        self.entry.write_text(f"a\n{eb.START}\n@/old/path\n{eb.END}\nb\n", encoding="utf-8")
        self.add()
        self.assertEqual(self.entry.read_text(encoding="utf-8"), f"a\n{eb.block_for(self.entry)}\nb\n")

    def test_gemini_uses_inline_syntax(self) -> None:
        gemini = self.home / ".gemini" / "GEMINI.md"
        self.add(gemini)
        self.assertIn("@[harness](~/.claude/harness/CLAUDE.md)", gemini.read_text(encoding="utf-8"))

    def test_pointer_moves_with_repo_and_keeps_real_folder(self) -> None:
        link = eb.link_pointer(self.harness, self.home)
        moved = self.home / "moved"
        self.harness.rename(moved)
        eb.link_pointer(moved, self.home)
        self.assertEqual(link.resolve(), moved)
        self.assertTrue(eb.unlink_pointer(moved, self.home))
        self.assertTrue(moved.exists())
        link.mkdir()
        (link / "mine.txt").write_text("x", encoding="utf-8")
        with self.assertRaises(OSError):
            eb.link_pointer(moved, self.home)
        self.assertTrue((link / "mine.txt").exists())

    def test_pointer_uses_relative_path_and_migrates_absolute(self) -> None:
        link = eb.pointer(self.home)
        link.parent.mkdir(parents=True, exist_ok=True)
        _symlink(link, self.harness, target_is_directory=True)
        self.assertTrue(link.readlink().is_absolute())

        eb.link_pointer(self.harness, self.home)
        self.assertFalse(link.readlink().is_absolute())
        self.assertEqual(link.readlink(), Path("../repo/HARNESS"))
        self.assertEqual(link.resolve(), self.harness)

    def test_rel_target_falls_back_to_absolute_across_drives(self) -> None:
        with mock.patch("entry_block.os.path.relpath", side_effect=ValueError("different drives")):
            self.assertEqual(eb.rel_target(eb.pointer(self.home), self.harness), self.harness)


if __name__ == "__main__":
    unittest.main()
