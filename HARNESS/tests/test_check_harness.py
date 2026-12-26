#!/usr/bin/env python3
"""
HARNESS/check_harness.py 的隔離自動化測試。

涵蓋情境：
- 主 repo 正常 symlink -> [OK], exit code 0
- git worktree 執行時入口 symlink 指向主 worktree -> [OK], 顯示指向路徑, 不改動 symlink, exit code 0
- git worktree / 主 repo 下入口不存在或指向無關檔案 -> [問題], exit code 1
- 入口被普通檔案覆蓋 -> [問題], exit code 1
- 非 git 環境正常 symlink -> [OK], exit code 0
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS_SRC_DIR = REPO_ROOT / "HARNESS"

ENTRY_REL_PATHS = (
    Path(".claude/CLAUDE.md"),
    Path(".gemini/GEMINI.md"),
    Path(".github/copilot-instructions.md"),
    Path(".copilot/copilot-instructions.md"),
)


def _run_git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """在指定目錄執行 git 指令，失敗時直接拋出例外。"""
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _copy_harness_tree(dst_repo: Path) -> Path:
    """複製專案 HARNESS 目錄到暫存目錄，排除備份與測試快取。"""
    dst_harness = dst_repo / "HARNESS"
    shutil.copytree(
        HARNESS_SRC_DIR,
        dst_harness,
        ignore=shutil.ignore_patterns("backup", "__pycache__", "tests", "*.pyc"),
    )
    return dst_harness


def _point_all_entries(home_dir: Path, target_file: Path) -> None:
    """在隔離的 HOME 目錄下建立所有 AI 工具入口 symlink。"""
    for rel_path in ENTRY_REL_PATHS:
        entry_path = home_dir / rel_path
        entry_path.parent.mkdir(parents=True, exist_ok=True)
        if entry_path.exists() or entry_path.is_symlink():
            entry_path.unlink()
        entry_path.symlink_to(target_file)


class TestCheckHarnessWorktree(unittest.TestCase):
    """測試 check_harness.py 在主 repo、git worktree 與異常情境下的行為。"""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self._tmpdir.name).resolve()
        self.fake_home = self.root / "home"
        self.fake_home.mkdir(parents=True, exist_ok=True)

        self.main_repo = self.root / "main-repo"
        self.main_repo.mkdir(parents=True, exist_ok=True)
        _copy_harness_tree(self.main_repo)

        _run_git(self.main_repo, "init")
        _run_git(self.main_repo, "config", "user.name", "Test User")
        _run_git(self.main_repo, "config", "user.email", "test@example.com")
        _run_git(self.main_repo, "add", ".")
        _run_git(self.main_repo, "commit", "-m", "chore: init test repo")

        self.main_claude_md = (self.main_repo / "HARNESS" / "CLAUDE.md").resolve()
        _point_all_entries(self.fake_home, self.main_claude_md)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def _run_check(self, target_dir: Path) -> subprocess.CompletedProcess[str]:
        """以隔離 HOME 執行目標目錄內的 HARNESS/check_harness.py。"""
        env = os.environ.copy()
        env["HOME"] = str(self.fake_home)
        script_path = target_dir / "HARNESS" / "check_harness.py"
        return subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(target_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def _create_worktree(self, branch_name: str = "feat/wt-test") -> Path:
        """從暫存主 repo 建立 git worktree 並回傳解析後的路徑。"""
        wt_dir = self.root / "wt-feature"
        _run_git(self.main_repo, "worktree", "add", str(wt_dir), "-b", branch_name)
        return wt_dir.resolve()

    def test_main_repo_valid_symlinks_returns_ok(self) -> None:
        """在主 repo 執行時，所有入口 symlink 指向主 repo 應為 [OK] 且 exit code 0。"""
        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("[OK]", result.stdout)
        self.assertNotIn("[問題]", result.stdout)

    def test_worktree_symlinks_pointing_to_main_worktree_returns_ok(self) -> None:
        """在 git worktree 執行時，入口 symlink 指向主 worktree 應視為 [OK]、顯示指向路徑、不改動 symlink 且 exit code 0。"""
        wt_dir = self._create_worktree()
        before_targets = {
            rel: os.readlink(self.fake_home / rel) for rel in ENTRY_REL_PATHS
        }

        result = self._run_check(wt_dir)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("[OK]", result.stdout)
        self.assertNotIn("[問題]", result.stdout)
        self.assertIn(str(self.main_claude_md), result.stdout)

        for rel in ENTRY_REL_PATHS:
            entry_path = self.fake_home / rel
            self.assertTrue(entry_path.is_symlink(), f"{rel} 應維持為 symlink")
            self.assertEqual(os.readlink(entry_path), before_targets[rel])
            self.assertEqual(entry_path.resolve(), self.main_claude_md)

    def test_worktree_unrelated_symlink_returns_problem(self) -> None:
        """在 git worktree 執行時，入口 symlink 指向無關檔案應維持 [問題] 與 exit code 1。"""
        wt_dir = self._create_worktree()
        unrelated_file = self.root / "unrelated" / "CLAUDE.md"
        unrelated_file.parent.mkdir(parents=True, exist_ok=True)
        unrelated_file.write_text("# unrelated\n", encoding="utf-8")

        claude_entry = self.fake_home / ".claude" / "CLAUDE.md"
        claude_entry.unlink()
        claude_entry.symlink_to(unrelated_file)

        result = self._run_check(wt_dir)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("[問題]", result.stdout)

    def test_main_repo_missing_symlink_returns_problem(self) -> None:
        """入口檔案不存在時，應維持 [問題] 與 exit code 1。"""
        gemini_entry = self.fake_home / ".gemini" / "GEMINI.md"
        gemini_entry.unlink()

        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("[問題]", result.stdout)

    def test_main_repo_unrelated_symlink_returns_problem(self) -> None:
        """入口 symlink 指向無關檔案時，應維持 [問題] 與 exit code 1。"""
        unrelated_file = self.root / "other.md"
        unrelated_file.write_text("# other\n", encoding="utf-8")

        claude_entry = self.fake_home / ".claude" / "CLAUDE.md"
        claude_entry.unlink()
        claude_entry.symlink_to(unrelated_file)

        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("[問題]", result.stdout)

    def test_main_repo_regular_file_override_returns_problem(self) -> None:
        """入口被覆蓋為普通檔案時，應維持 [問題] 與 exit code 1。"""
        claude_entry = self.fake_home / ".claude" / "CLAUDE.md"
        claude_entry.unlink()
        claude_entry.write_text("# overridden by installer\n", encoding="utf-8")

        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("[問題]", result.stdout)

    def test_non_git_dir_valid_symlinks_returns_ok(self) -> None:
        """非 git 環境下入口 symlink 指向該目錄 HARNESS/CLAUDE.md 應維持 [OK] 與 exit code 0。"""
        non_git_dir = self.root / "non-git"
        non_git_dir.mkdir(parents=True, exist_ok=True)
        _copy_harness_tree(non_git_dir)
        non_git_claude = (non_git_dir / "HARNESS" / "CLAUDE.md").resolve()
        _point_all_entries(self.fake_home, non_git_claude)

        result = self._run_check(non_git_dir)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("[OK]", result.stdout)
        self.assertNotIn("[問題]", result.stdout)


if __name__ == "__main__":
    unittest.main()
