"""Yükleyicinin (install.py + kit_installer.py) parçaları için birim testleri. Çalıştırma: python -m unittest discover -s tests -v"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import install as launcher  # noqa: E402
import kit_installer as install  # noqa: E402


class KitDosyasiTespiti(unittest.TestCase):
    def test_kit_file_is_detected(self):
        self.assertTrue(install.is_kit_file(b"x\n<!-- Made By FALCREB -->\n"))

    def test_user_file_is_not_kit_file(self):
        self.assertFalse(install.is_kit_file(b"# my resume command\n"))


class PythonSurumu(unittest.TestCase):
    def test_python_38_is_rejected(self):
        self.assertFalse(launcher.python_ok((3, 8, 18)))

    def test_python_39_is_accepted(self):
        self.assertTrue(launcher.python_ok((3, 9, 0)))


REPO = Path(__file__).resolve().parent.parent
KIT = b"# Kit\n<!-- Made By FALCREB -->\n- rule\n"
MINE = b"# My rules\n- always use npm\n"


class ClaudeMdKarari(unittest.TestCase):
    def test_missing_target_installs(self):
        self.assertEqual(install.claude_md_action(None, KIT, {}), "install")

    def test_identical_is_same(self):
        self.assertEqual(install.claude_md_action(KIT, KIT, {}), "same")

    def test_crlf_kit_file_is_unmodified(self):
        self.assertEqual(install.claude_md_action(b"a\r\nb\r\n", b"a\nb\n", {}), "same")

    def test_previous_release_is_updated(self):
        for lang in ("en", "tr"):
            old = subprocess.run(["git", "-C", str(REPO), "show", f"6fcf5cd:{lang}/CLAUDE.md"], capture_output=True)
            if old.returncode:
                self.skipTest("git history not available")
            current = (REPO / lang / "CLAUDE.md").read_bytes()
            self.assertEqual(install.claude_md_action(old.stdout, current, {}), "update")

    def test_last_installed_is_updated(self):
        settings = {"claude_md_installed": install.normalized_hash(b"# older kit\n")}
        self.assertEqual(install.claude_md_action(b"# older kit\n", KIT, settings), "update")

    def test_user_file_needs_review(self):
        self.assertEqual(install.claude_md_action(MINE, KIT, {}), "review")

    def test_merged_same_kit_is_left_alone(self):
        settings = {"claude_md_merged_kit": install.normalized_hash(KIT)}
        self.assertEqual(install.claude_md_action(MINE, KIT, settings), "merged")

    def test_merged_older_kit_needs_review(self):
        settings = {"claude_md_merged_kit": install.normalized_hash(b"# older kit\n")}
        self.assertEqual(install.claude_md_action(MINE, KIT, settings), "review")


class ClaudeMdSecimi(unittest.TestCase):
    def test_review_is_default_without_tty(self):
        self.assertEqual(install.claude_md_choice(None, False, lambda: "1"), "review")

    def test_flag_wins(self):
        self.assertEqual(install.claude_md_choice("replace", True, lambda: "2"), "replace")

    def test_interactive_choice_1_replaces(self):
        self.assertEqual(install.claude_md_choice(None, True, lambda: "1"), "replace")

    def test_interactive_enter_keeps_users_file(self):
        self.assertEqual(install.claude_md_choice(None, True, lambda: ""), "review")


class BirlestirmeKaydi(unittest.TestCase):
    def _paths(self, d):
        kit = Path(d) / "kit" / "CLAUDE.md"
        return kit, Path(d) / "kit" / "merged-base.md", Path(d) / "scripts" / "kit_settings.json"

    def test_record_merge_keeps_base_and_hash(self):
        with tempfile.TemporaryDirectory() as d:
            kit, base, settings = self._paths(d)
            kit.parent.mkdir()
            kit.write_bytes(KIT)
            with mock.patch.multiple(install, KIT_CLAUDE_COPY=kit, KIT_MERGE_BASE=base, SETTINGS_FILE=settings):
                self.assertTrue(install.record_merge())
            self.assertEqual(base.read_bytes(), KIT)
            self.assertEqual(json.loads(settings.read_text(encoding="utf-8"))["claude_md_merged_kit"],
                             install.normalized_hash(KIT))

    def test_record_merge_without_kit_copy_fails(self):
        with tempfile.TemporaryDirectory() as d:
            kit, base, settings = self._paths(d)
            with mock.patch.multiple(install, KIT_CLAUDE_COPY=kit, KIT_MERGE_BASE=base, SETTINGS_FILE=settings):
                self.assertFalse(install.record_merge())
            self.assertFalse(base.exists())


class YayinlanmisSurumler(unittest.TestCase):
    def test_every_released_claude_md_is_known(self):
        # Her yayınlanmış sürümün (git tag) CLAUDE.md'si "değiştirilmemiş kit dosyası" olarak
        # tanınmalı; yoksa o sürümü hiç değiştirmemiş kullanıcıya gereksiz yere soru sorulur.
        # Yeni bir sürüm etiketlendikten sonra bu test hata verirse, mesajdaki parmak izini
        # kit_installer.py'deki PREVIOUS_KIT_HASHES listesine ekle.
        tags = subprocess.run(["git", "-C", str(REPO), "tag", "-l", "v*"], capture_output=True, text=True)
        if tags.returncode or not tags.stdout.split():
            self.skipTest("git tags not available")
        missing = []
        for tag in tags.stdout.split():
            for lang in ("en", "tr"):
                old = subprocess.run(["git", "-C", str(REPO), "show", f"{tag}:{lang}/CLAUDE.md"], capture_output=True)
                if old.returncode:
                    continue
                digest = install.normalized_hash(old.stdout)
                if digest not in install.PREVIOUS_KIT_HASHES:
                    missing.append(f"{tag} {lang}/CLAUDE.md: {digest}")
        self.assertEqual(missing, [], "add these to PREVIOUS_KIT_HASHES in kit_installer.py")


class Ayarlar(unittest.TestCase):
    def test_save_settings_keeps_other_keys(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "scripts" / "kit_settings.json"
            path.parent.mkdir()
            path.write_text(json.dumps({"claude_md_merged_kit": "abc", "lsp": True}), encoding="utf-8")
            with mock.patch.object(install, "SETTINGS_FILE", path):
                install.save_settings({"lang": "tr", "lsp": False})
            self.assertEqual(
                json.loads(path.read_text(encoding="utf-8")),
                {"claude_md_merged_kit": "abc", "lsp": False, "lang": "tr"},
            )


if __name__ == "__main__":
    unittest.main()
