"""Yükleyicinin baştan sona akışı için testler. Çalıştırma: python -m unittest discover -s tests -v

Yükleyici geçici, sahte bir ~/.claude klasöründe çalıştırılır; gerçek ~/.claude'a
dokunulmaz. Dış programlar (claude, npm, git) taklit edilir: hiçbir şey internetten
indirilmez, gerçekten plugin kurulmaz.
"""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import kit_installer as install  # noqa: E402

KIT_MARK = b"<!-- Made By FALCREB -->"
USER_RULES = b"# My own rules\n- always use npm\n"
CONFIG = json.loads((REPO / "setup" / "plugins.json").read_text(encoding="utf-8"))
CORE_PLUGINS = [p["id"] for p in CONFIG["plugins"] if p.get("group", "core") == "core"]
LSP_PLUGINS = [p["id"] for p in CONFIG["plugins"] if p.get("group") == "lsp"]


class FakeTools:
    """claude / npm / git komutlarının taklidi; kurulan plugin'leri ve verilen komutları hatırlar."""

    def __init__(self):
        self.calls = []
        self.markets = []
        self.plugins = []

    def run(self, cmd, timeout=300):
        self.calls.append(list(cmd))
        if cmd[:4] == ["claude", "plugin", "marketplace", "list"]:
            return True, json.dumps([{"name": n} for n in self.markets])
        if cmd[:4] == ["claude", "plugin", "marketplace", "add"]:
            source = cmd[4]
            self.markets += [m["name"] for m in CONFIG["marketplaces"] if m["source"] == source]
            return True, ""
        if cmd[:3] == ["claude", "plugin", "list"]:
            return True, json.dumps([{"id": p, "version": "1.0.0", "enabled": True} for p in self.plugins])
        if cmd[:3] == ["claude", "plugin", "install"]:
            self.plugins.append(cmd[3])
            return True, ""
        if cmd[:3] == ["git", "config", "--global"]:
            return True, "Test User" if cmd[3] == "user.name" else "test@users.noreply.github.com"
        return True, ""

    def changing_calls(self):
        """Bir şeyi değiştiren komutlar (sadece okuyan list/view/config hariç)."""
        readonly = ("list", "view", "ls", "config")
        return [c for c in self.calls if not any(word in c for word in readonly)]


class YukleyiciAkisi(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.claude = Path(self._tmp.name) / ".claude"
        self.tools = FakeTools()

    def put(self, relative, data):
        path = self.claude / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def backups(self):
        folder = self.claude / "kit-backups"
        return [p for p in folder.rglob("*") if p.is_file()] if folder.exists() else []

    def install_run(self, *args):
        """Yükleyiciyi sahte ortamda çalıştırır; (çıkış kodu, ekran çıktısı) döndürür."""
        claude = self.claude
        patches = [
            mock.patch.multiple(
                install,
                CLAUDE_DIR=claude,
                SCRIPTS_DIR=claude / "scripts",
                SETTINGS_FILE=claude / "scripts" / "kit_settings.json",
                KIT_CLAUDE_COPY=claude / "kit" / "CLAUDE.md",
                KIT_MERGE_BASE=claude / "kit" / "merged-base.md",
                run=self.tools.run,
                npm_global_versions=lambda: {},
            ),
            # Gerekli programlar kurulu görünsün, dil sunucuları (npm araçları) görünmesin
            mock.patch.object(install.shutil, "which",
                              lambda name: f"/usr/bin/{name}" if name in install.PREREQUISITES else None),
            mock.patch.object(sys, "argv", ["install.py", *args]),
            # Klavyeden cevap beklenmesin (Claude'un çalıştırdığı durum)
            mock.patch.object(sys, "stdin", io.StringIO("")),
        ]
        out = io.StringIO()
        with contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            stack.enter_context(contextlib.redirect_stdout(out))
            code = install.main()
        return code, out.getvalue()

    # --- İlk kurulum ---------------------------------------------------------

    def test_fresh_install_copies_everything(self):
        code, out = self.install_run("--lang", "tr", "--lsp", "no")
        self.assertEqual(code, 0, out)
        for name in ("devam.md", "yukle.md", "kurulum.md"):
            self.assertEqual((self.claude / "commands" / name).read_bytes(),
                             (REPO / "tr" / "commands" / name).read_bytes())
        for name in ("secret_scan.py", "install.py", "kit_installer.py", "kit_plugins.json"):
            self.assertTrue((self.claude / "scripts" / name).exists(), name)
        kit_rules = (REPO / "tr" / "CLAUDE.md").read_bytes()
        self.assertEqual((self.claude / "CLAUDE.md").read_bytes(), kit_rules)
        self.assertEqual((self.claude / "kit" / "CLAUDE.md").read_bytes(), kit_rules)
        settings = json.loads((self.claude / "scripts" / "kit_settings.json").read_text(encoding="utf-8"))
        self.assertEqual((settings["lang"], settings["lsp"]), ("tr", False))
        self.assertEqual(self.backups(), [], "nothing existed, so nothing should be backed up")
        self.assertIn("Her şey yerinde", out)

    def test_fresh_install_installs_core_plugins_only(self):
        self.install_run("--lang", "en", "--lsp", "no")
        self.assertEqual(sorted(self.tools.plugins), sorted(CORE_PLUGINS))
        for pid in LSP_PLUGINS:
            self.assertNotIn(pid, self.tools.plugins)
        self.assertFalse(any(c[:3] == ["npm", "install", "-g"] for c in self.tools.calls))

    def test_lsp_yes_installs_language_servers(self):
        self.install_run("--lang", "en", "--lsp", "yes")
        self.assertEqual(sorted(self.tools.plugins), sorted(CORE_PLUGINS + LSP_PLUGINS))
        npm_installs = [c[3] for c in self.tools.calls if c[:3] == ["npm", "install", "-g"]]
        self.assertEqual(sorted(npm_installs), sorted(f"{t['package']}@{t['version']}" for t in CONFIG["npm_tools"]))

    def test_second_run_changes_nothing(self):
        self.install_run("--lang", "tr", "--lsp", "no")
        self.tools.calls.clear()
        code, out = self.install_run("--lang", "tr", "--lsp", "no")
        self.assertEqual(code, 0, out)
        for tag in ("KOPYALANDI", "GÜNCELLENDİ", "KURULDU", "EKLENDİ"):
            self.assertNotIn(f"[{tag}]", out)
        self.assertEqual(self.backups(), [])
        self.assertFalse(any(c[:3] == ["claude", "plugin", "install"] for c in self.tools.calls))

    # --- Kullanıcının kendi dosyaları ---------------------------------------

    def test_users_own_claude_md_is_kept_for_review(self):
        self.put("CLAUDE.md", USER_RULES)
        code, out = self.install_run("--lang", "tr", "--lsp", "no", "--claude-md", "review")
        self.assertEqual((self.claude / "CLAUDE.md").read_bytes(), USER_RULES)
        self.assertIn("[İNCELENMELİ] CLAUDE.md", out)
        self.assertIn("/kurulum", out)
        self.assertEqual(code, 1, "a pending review must be reported as not finished")

    def test_users_own_claude_md_is_kept_without_flag(self):
        # Claude çalıştırırken soru sorulamaz: kullanıcının dosyasına dokunulmamalı
        self.put("CLAUDE.md", USER_RULES)
        self.install_run("--lang", "tr", "--lsp", "no")
        self.assertEqual((self.claude / "CLAUDE.md").read_bytes(), USER_RULES)

    def test_replace_backs_up_users_claude_md(self):
        self.put("CLAUDE.md", USER_RULES)
        self.install_run("--lang", "en", "--lsp", "no", "--claude-md", "replace")
        self.assertEqual((self.claude / "CLAUDE.md").read_bytes(), (REPO / "en" / "CLAUDE.md").read_bytes())
        self.assertIn(USER_RULES, [p.read_bytes() for p in self.backups()])

    def test_changed_command_is_backed_up_before_update(self):
        mine = b"# my edited command\n"
        self.put("commands/devam.md", mine)
        code, out = self.install_run("--lang", "tr", "--lsp", "no")
        self.assertIn("[GÜNCELLENDİ] commands/devam.md", out)
        self.assertEqual([p.read_bytes() for p in self.backups()], [mine])

    # --- Eski adlı komutlar (v1.2.0 öncesi /resume ve /ship) -----------------

    def test_old_kit_commands_are_removed_with_backup(self):
        old = b"# resume\n" + KIT_MARK + b"\n"
        self.put("commands/resume.md", old)
        self.put("commands/ship.md", b"# ship\n" + KIT_MARK + b"\n")
        code, out = self.install_run("--lang", "en", "--lsp", "no")
        self.assertFalse((self.claude / "commands" / "resume.md").exists())
        self.assertFalse((self.claude / "commands" / "ship.md").exists())
        self.assertIn("[REMOVED] commands/resume.md", out)
        self.assertIn(old, [p.read_bytes() for p in self.backups()])

    def test_users_own_resume_command_is_not_touched(self):
        mine = b"# my own resume command\n"
        self.put("commands/resume.md", mine)
        self.install_run("--lang", "en", "--lsp", "no")
        self.assertEqual((self.claude / "commands" / "resume.md").read_bytes(), mine)

    # --- Kontrol modu (--check) ----------------------------------------------

    def test_check_changes_nothing(self):
        self.put("commands/resume.md", b"# resume\n" + KIT_MARK + b"\n")
        self.put("CLAUDE.md", USER_RULES)
        before = sorted(p.relative_to(self.claude) for p in self.claude.rglob("*"))
        code, out = self.install_run("--lang", "en", "--check")
        after = sorted(p.relative_to(self.claude) for p in self.claude.rglob("*"))
        self.assertEqual(before, after)
        self.assertEqual((self.claude / "CLAUDE.md").read_bytes(), USER_RULES)
        self.assertEqual(self.tools.changing_calls(), [])
        self.assertEqual(code, 1)

    def test_check_says_old_command_will_be_removed(self):
        self.put("commands/ship.md", b"# ship\n" + KIT_MARK + b"\n")
        _, out = self.install_run("--lang", "tr", "--check")
        self.assertIn("[KALDIRILACAK] commands/ship.md", out)
        self.assertNotIn("[FARKLI] commands/ship.md", out)
        _, out = self.install_run("--lang", "en", "--check")
        self.assertIn("[WILL BE REMOVED] commands/ship.md", out)


class EskiPython(unittest.TestCase):
    """install.py eski Python'da asıl koda geçmeden anlaşılır bir mesajla durmalı."""

    def run_launcher_as(self, version):
        # Python sürümü taklit edilir; install.py ayrı bir süreçte, gerçekteki gibi çalışır
        code = (
            "import runpy, sys\n"
            f"sys.version_info = {version!r}\n"
            f"sys.argv = ['install.py', '--check']\n"
            f"runpy.run_path({str(REPO / 'install.py')!r}, run_name='__main__')\n"
        )
        return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60)

    def test_old_python_gets_clear_message(self):
        result = self.run_launcher_as((3, 6, 15, "final", 0))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Python 3.9", result.stdout)
        self.assertIn("3.6", result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_current_python_reaches_the_installer(self):
        # --help sadece yardım metnini basar, hiçbir şeyi değiştirmez
        result = subprocess.run([sys.executable, str(REPO / "install.py"), "--help"], capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--check", result.stdout)

    def test_launcher_uses_only_old_syntax(self):
        # install.py Python 2.7 / 3.0+ tarafından okunabilmeli: yeni yazım biçimleri yasak
        source = (REPO / "install.py").read_text(encoding="utf-8")
        code_lines = [line for line in source.splitlines() if not line.lstrip().startswith("#")]
        code = "\n".join(code_lines)
        for forbidden in ('f"', "f'", "->", "from __future__", ":=", "print("):
            self.assertNotIn(forbidden, code, f"install.py must stay readable by old Python: {forbidden}")


if __name__ == "__main__":
    unittest.main()
