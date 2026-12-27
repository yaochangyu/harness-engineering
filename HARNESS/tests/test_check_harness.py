#!/usr/bin/env python3
"""
HARNESS/check_harness.py 的隔離自動化測試。

涵蓋情境：
- 主 repo 正常 symlink -> [OK], exit code 0
- git worktree 執行時入口 symlink 指向主 worktree -> [OK], 顯示指向路徑, 不改動 symlink, exit code 0
- git worktree 執行時入口 symlink 指向同一 repo 另一非主 worktree -> [OK], 顯示指向路徑, 不改動 symlink, exit code 0
- git worktree 下指向另一獨立 git repo 的 HARNESS/CLAUDE.md -> [問題], exit code 1
- 斷掉的 symlink（目標 worktree 已移除或檔案不存在）-> [問題], exit code 1
- git worktree / 主 repo 下入口不存在或指向無關檔案 -> [問題], exit code 1
- 入口被普通檔案覆蓋 -> [問題] 且含差異與修復提示, exit code 1
- 非 git 環境正常 symlink -> [OK], exit code 0；指向無關檔案 -> [問題], exit code 1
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

IMPORT_REL_PATHS = ENTRY_REL_PATHS[:2]
SYMLINK_REL_PATHS = ENTRY_REL_PATHS[2:]

sys.path.insert(0, str(HARNESS_SRC_DIR))
import entry_block  # noqa: E402

FIXTURE_CLAUDE_MD = "# Test Harness CLAUDE\n\nMinimal test fixture.\n"


def _copy_harness_tree(dst_repo: Path) -> Path:
    """複製專案 HARNESS 目錄到暫存目錄，排除備份與測試快取並固定 CLAUDE.md 行數。"""
    dst_harness = dst_repo / "HARNESS"
    shutil.copytree(
        HARNESS_SRC_DIR,
        dst_harness,
        ignore=shutil.ignore_patterns("backup", "__pycache__", "tests", "*.pyc"),
    )
    (dst_harness / "CLAUDE.md").write_text(FIXTURE_CLAUDE_MD, encoding="utf-8")
    return dst_harness


def _symlink(link: Path, target: Path, target_is_directory: bool = False) -> None:
    """建立 symlink；Windows 無 symlink 權限（WinError 1314）時略過測試。"""
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except OSError as err:
        if getattr(err, "winerror", None) == 1314:
            raise unittest.SkipTest("Windows 無建立 symlink 權限（需開發人員模式或系統管理員）") from err
        raise


def _point_all_entries(home_dir: Path, target_file: Path) -> None:
    """在隔離的 HOME 目錄下建立所有 AI 工具入口（引用或 symlink）。"""
    link = entry_block.pointer(home_dir)
    link.parent.mkdir(parents=True, exist_ok=True)
    link.unlink(missing_ok=True)
    _symlink(link, target_file.parent, target_is_directory=True)
    for rel_path in IMPORT_REL_PATHS:
        entry_path = home_dir / rel_path
        entry_path.parent.mkdir(parents=True, exist_ok=True)
        entry_path.write_text("# 使用者自己的內容\n\n" + entry_block.block_for(entry_path) + "\n", encoding="utf-8")
    for rel_path in SYMLINK_REL_PATHS:
        entry_path = home_dir / rel_path
        entry_path.parent.mkdir(parents=True, exist_ok=True)
        if entry_path.exists() or entry_path.is_symlink():
            entry_path.unlink()
        _symlink(entry_path, target_file)


class TestCheckHarnessWorktree(unittest.TestCase):
    """測試 check_harness.py 在主 repo、git worktree 與異常情境下的行為。"""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self._tmpdir.name).resolve()
        self.fake_home = self.root / "home"
        self.fake_home.mkdir(parents=True, exist_ok=True)

        self.main_repo = self._init_git_repo(self.root / "main-repo")
        self.main_claude_md = (self.main_repo / "HARNESS" / "CLAUDE.md").resolve()
        _point_all_entries(self.fake_home, self.main_claude_md)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def _isolated_env(self) -> dict[str, str]:
        """建立隔離本機 HOME / USERPROFILE 與 git 設定的環境變數。"""
        env = os.environ.copy()
        env["HOME"] = str(self.fake_home)
        env["USERPROFILE"] = str(self.fake_home)
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["XDG_CONFIG_HOME"] = str(self.fake_home / ".config")
        env.pop("HOMEDRIVE", None)
        env.pop("HOMEPATH", None)
        return env

    def _run_git(self, cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
        """在隔離環境中於指定目錄執行 git 指令。"""
        return subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            env=self._isolated_env(),
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def _init_git_repo(self, repo_dir: Path) -> Path:
        """建立含 HARNESS fixture 的暫存 git repo 並完成初始 commit。"""
        repo_dir.mkdir(parents=True, exist_ok=True)
        _copy_harness_tree(repo_dir)
        self._run_git(repo_dir, "init")
        self._run_git(repo_dir, "config", "user.name", "Test User")
        self._run_git(repo_dir, "config", "user.email", "test@example.com")
        self._run_git(repo_dir, "add", ".")
        self._run_git(repo_dir, "commit", "-m", "chore: init test repo")
        return repo_dir.resolve()

    def _run_check(self, target_dir: Path) -> subprocess.CompletedProcess[str]:
        """以隔離 HOME 執行目標目錄內的 HARNESS/check_harness.py。"""
        script_path = target_dir / "HARNESS" / "check_harness.py"
        return subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(target_dir),
            env=self._isolated_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def _create_worktree(self, name: str = "wt-feature", branch_name: str = "feat/wt-test") -> Path:
        """從暫存主 repo 建立 git worktree 並回傳解析後的路徑。"""
        wt_dir = self.root / name
        self._run_git(self.main_repo, "worktree", "add", str(wt_dir), "-b", branch_name)
        return wt_dir.resolve()

    def _entry_display_labels(self) -> dict[Path, str]:
        """回傳 check_harness.py 輸出中各入口對應的顯示名稱。"""
        return {
            Path(".claude/CLAUDE.md"): "~/.claude/CLAUDE.md",
            Path(".gemini/GEMINI.md"): "~/.gemini/GEMINI.md",
            Path(".github/copilot-instructions.md"): str(
                self.fake_home / ".github" / "copilot-instructions.md"
            ),
            Path(".copilot/copilot-instructions.md"): str(
                self.fake_home / ".copilot" / "copilot-instructions.md"
            ),
        }

    def _assert_all_entries_ok(self, stdout: str, expected_target: Path) -> None:
        """確認 4 個入口各自皆輸出 [OK] 行且包含實際指向的目標路徑。"""
        lines = stdout.splitlines()
        for rel_path, label in self._entry_display_labels().items():
            matched = [
                line for line in lines
                if line.startswith("[OK]") and label in line and str(expected_target) in line
            ]
            self.assertEqual(
                len(matched),
                1,
                f"預期入口 {rel_path} ({label}) 應有 1 行包含 {expected_target} 的 [OK] 輸出，實際輸出：\n{stdout}",
            )

    def _assert_entry_problem(
        self, stdout: str, broken_rel: Path, expected_ok_target: Path
    ) -> None:
        """確認受測入口回報 [問題]，且其餘 3 個正常入口各自維持 [OK]。"""
        lines = stdout.splitlines()
        labels = self._entry_display_labels()
        broken_label = labels[broken_rel]

        problem_lines = [
            line for line in lines if line.startswith("[問題]") and broken_label in line
        ]
        self.assertEqual(
            len(problem_lines),
            1,
            f"預期入口 {broken_rel} ({broken_label}) 應回報 [問題]，實際輸出：\n{stdout}",
        )

        for rel_path, label in labels.items():
            if rel_path == broken_rel:
                continue
            ok_lines = [
                line for line in lines
                if line.startswith("[OK]") and label in line and str(expected_ok_target) in line
            ]
            self.assertEqual(
                len(ok_lines),
                1,
                f"預期正常入口 {rel_path} ({label}) 應維持 [OK]，實際輸出：\n{stdout}",
            )

    def test_main_repo_valid_symlinks_returns_ok(self) -> None:
        """在主 repo 執行時，所有入口 symlink 指向主 repo 應為 [OK] 且 exit code 0。"""
        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("[問題]", result.stdout)
        self._assert_all_entries_ok(result.stdout, self.main_claude_md)

    def test_worktree_symlinks_pointing_to_main_worktree_returns_ok(self) -> None:
        """在 git worktree 執行時，入口 symlink 指向主 worktree 應視為 [OK]、顯示指向路徑、不改動 symlink 且 exit code 0。"""
        wt_dir = self._create_worktree()
        before_targets = {
            rel: os.readlink(self.fake_home / rel) for rel in SYMLINK_REL_PATHS
        }

        result = self._run_check(wt_dir)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("[問題]", result.stdout)
        self._assert_all_entries_ok(result.stdout, self.main_claude_md)

        for rel in SYMLINK_REL_PATHS:
            entry_path = self.fake_home / rel
            self.assertTrue(entry_path.is_symlink(), f"{rel} 應維持為 symlink")
            self.assertEqual(os.readlink(entry_path), before_targets[rel])
            self.assertEqual(entry_path.resolve(), self.main_claude_md)

    def test_worktree_symlinks_pointing_to_other_worktree_returns_ok(self) -> None:
        """在 git worktree 執行時，入口 symlink 指向同一 repo 另一有效 worktree 應視為 [OK] 且不改動 symlink。"""
        wt_a = self._create_worktree("wt-a", "feat/wt-a")
        wt_b = self._create_worktree("wt-b", "feat/wt-b")
        wt_b_claude_md = (wt_b / "HARNESS" / "CLAUDE.md").resolve()
        _point_all_entries(self.fake_home, wt_b_claude_md)
        before_targets = {
            rel: os.readlink(self.fake_home / rel) for rel in SYMLINK_REL_PATHS
        }

        result = self._run_check(wt_a)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("[問題]", result.stdout)
        self._assert_all_entries_ok(result.stdout, wt_b_claude_md)

        for rel in SYMLINK_REL_PATHS:
            entry_path = self.fake_home / rel
            self.assertTrue(entry_path.is_symlink(), f"{rel} 應維持為 symlink")
            self.assertEqual(os.readlink(entry_path), before_targets[rel])
            self.assertEqual(entry_path.resolve(), wt_b_claude_md)

    def test_worktree_symlink_to_other_git_repo_returns_problem(self) -> None:
        """在 git worktree 執行時，入口 symlink 指向另一獨立 git repo 的 HARNESS/CLAUDE.md 應為 [問題] 且 exit code 1。"""
        wt_dir = self._create_worktree()
        other_repo = self._init_git_repo(self.root / "other-repo")
        other_claude_md = (other_repo / "HARNESS" / "CLAUDE.md").resolve()

        broken_rel = Path(".copilot/copilot-instructions.md")
        claude_entry = self.fake_home / broken_rel
        claude_entry.unlink()
        _symlink(claude_entry, other_claude_md)

        result = self._run_check(wt_dir)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self._assert_entry_problem(result.stdout, broken_rel, self.main_claude_md)

    def test_broken_symlink_returns_problem(self) -> None:
        """入口 symlink 指向已移除的 worktree（斷掉的 symlink）應為 [問題] 且 exit code 1。"""
        wt_removed = self._create_worktree("wt-removed", "feat/wt-removed")
        removed_claude_md = wt_removed / "HARNESS" / "CLAUDE.md"

        broken_rel = Path(".copilot/copilot-instructions.md")
        claude_entry = self.fake_home / broken_rel
        claude_entry.unlink()
        _symlink(claude_entry, removed_claude_md)

        self._run_git(self.main_repo, "worktree", "remove", "--force", str(wt_removed))

        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self._assert_entry_problem(result.stdout, broken_rel, self.main_claude_md)

    def test_prunable_worktree_recreated_dir_returns_problem(self) -> None:
        """prunable worktree 原路徑被重建為普通目錄含 HARNESS/CLAUDE.md 時，應視為 [問題] 且 exit code 1。"""
        wt_prunable = self._create_worktree("wt-prunable", "feat/wt-prunable")
        shutil.rmtree(wt_prunable)

        recreated_claude = wt_prunable / "HARNESS" / "CLAUDE.md"
        recreated_claude.parent.mkdir(parents=True, exist_ok=True)
        recreated_claude.write_text(FIXTURE_CLAUDE_MD, encoding="utf-8")

        broken_rel = Path(".copilot/copilot-instructions.md")
        claude_entry = self.fake_home / broken_rel
        claude_entry.unlink()
        _symlink(claude_entry, recreated_claude)

        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self._assert_entry_problem(result.stdout, broken_rel, self.main_claude_md)

    def test_worktree_unrelated_symlink_returns_problem(self) -> None:
        """在 git worktree 執行時，入口 symlink 指向無關檔案應維持 [問題] 與 exit code 1。"""
        wt_dir = self._create_worktree()
        unrelated_file = self.root / "unrelated" / "CLAUDE.md"
        unrelated_file.parent.mkdir(parents=True, exist_ok=True)
        unrelated_file.write_text("# unrelated\n", encoding="utf-8")

        broken_rel = Path(".copilot/copilot-instructions.md")
        claude_entry = self.fake_home / broken_rel
        claude_entry.unlink()
        _symlink(claude_entry, unrelated_file)

        result = self._run_check(wt_dir)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self._assert_entry_problem(result.stdout, broken_rel, self.main_claude_md)

    def test_main_repo_missing_symlink_returns_problem(self) -> None:
        """入口檔案不存在時，應維持 [問題] 與 exit code 1。"""
        broken_rel = Path(".gemini/GEMINI.md")
        (self.fake_home / broken_rel).unlink()

        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self._assert_entry_problem(result.stdout, broken_rel, self.main_claude_md)

    def test_main_repo_unrelated_symlink_returns_problem(self) -> None:
        """入口 symlink 指向無關檔案時，應維持 [問題] 與 exit code 1。"""
        unrelated_file = self.root / "other.md"
        unrelated_file.write_text("# other\n", encoding="utf-8")

        broken_rel = Path(".copilot/copilot-instructions.md")
        claude_entry = self.fake_home / broken_rel
        claude_entry.unlink()
        _symlink(claude_entry, unrelated_file)

        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self._assert_entry_problem(result.stdout, broken_rel, self.main_claude_md)

    def test_main_repo_regular_file_override_returns_problem(self) -> None:
        """入口被覆蓋為普通檔案時，應維持 [問題]、顯示差異與修復提示且 exit code 1。"""
        broken_rel = Path(".copilot/copilot-instructions.md")
        claude_entry = self.fake_home / broken_rel
        claude_entry.unlink()
        claude_entry.write_text("# overridden by installer\n", encoding="utf-8")

        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self._assert_entry_problem(result.stdout, broken_rel, self.main_claude_md)
        self.assertIn("安裝器寫入的內容", result.stdout)
        self.assertIn("修復步驟", result.stdout)

    def test_regular_file_identical_copy_returns_ok(self) -> None:
        """Windows 無 symlink 權限退回複製時，若內容與制度庫一致應視為 [OK]。"""
        copied_rel = Path(".copilot/copilot-instructions.md")
        copied_entry = self.fake_home / copied_rel
        copied_entry.unlink()
        copied_entry.write_bytes(self.main_claude_md.read_bytes())

        result = self._run_check(self.main_repo)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("複製模式", result.stdout)

    def test_non_git_dir_valid_symlinks_returns_ok(self) -> None:
        """非 git 環境下入口 symlink 指向該目錄 HARNESS/CLAUDE.md 應維持 [OK] 與 exit code 0。"""
        non_git_dir = self.root / "non-git"
        non_git_dir.mkdir(parents=True, exist_ok=True)
        _copy_harness_tree(non_git_dir)
        non_git_claude = (non_git_dir / "HARNESS" / "CLAUDE.md").resolve()
        _point_all_entries(self.fake_home, non_git_claude)

        result = self._run_check(non_git_dir)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("[問題]", result.stdout)
        self._assert_all_entries_ok(result.stdout, non_git_claude)

    def test_non_git_dir_unrelated_symlink_returns_problem(self) -> None:
        """非 git 環境下入口 symlink 指向無關檔案應維持 [問題] 與 exit code 1。"""
        non_git_dir = self.root / "non-git-problem"
        non_git_dir.mkdir(parents=True, exist_ok=True)
        _copy_harness_tree(non_git_dir)
        non_git_claude = (non_git_dir / "HARNESS" / "CLAUDE.md").resolve()
        _point_all_entries(self.fake_home, non_git_claude)

        unrelated_file = self.root / "non-git-unrelated.md"
        unrelated_file.write_text("# unrelated\n", encoding="utf-8")
        broken_rel = Path(".copilot/copilot-instructions.md")
        claude_entry = self.fake_home / broken_rel
        claude_entry.unlink()
        _symlink(claude_entry, unrelated_file)

        result = self._run_check(non_git_dir)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self._assert_entry_problem(result.stdout, broken_rel, non_git_claude)

    def test_import_entry_without_block_returns_problem(self) -> None:
        """Claude / Gemini 入口沒有引用區塊時應回報 [問題]。"""
        for broken_rel in IMPORT_REL_PATHS:
            with self.subTest(entry=str(broken_rel)):
                _point_all_entries(self.fake_home, self.main_claude_md)
                (self.fake_home / broken_rel).write_text("# overridden by installer\n", encoding="utf-8")
                result = self._run_check(self.main_repo)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self._assert_entry_problem(result.stdout, broken_rel, self.main_claude_md)

    def test_legacy_symlink_entry_asks_for_reinstall(self) -> None:
        """Claude 入口仍是舊版 symlink 時應提示重跑安裝。"""
        broken_rel = Path(".claude/CLAUDE.md")
        (self.fake_home / broken_rel).unlink()
        _symlink((self.fake_home / broken_rel), self.main_claude_md)
        result = self._run_check(self.main_repo)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self._assert_entry_problem(result.stdout, broken_rel, self.main_claude_md)
        self.assertIn("舊版 symlink", result.stdout)

    def test_pointer_missing_or_elsewhere_returns_problem(self) -> None:
        """~/.claude/harness 不存在或指向別處時，引用失效，應回報 [問題]。"""
        link = entry_block.pointer(self.fake_home)
        other = self._init_git_repo(self.root / "pointer-other") / "HARNESS"
        for target in (None, other):
            with self.subTest(target=target):
                link.unlink(missing_ok=True)
                if target:
                    _symlink(link, target)
                result = self._run_check(self.main_repo)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(f"[問題] {link}", result.stdout)


if __name__ == "__main__":
    unittest.main()
