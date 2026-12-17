"""secret_scan.py için birim testleri: gitleaks paketinin seçilmesi ve pre-commit hook kurulumu."""
from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import secret_scan  # noqa: E402


class PaketSecimi(unittest.TestCase):
    def test_windows_amd64(self):
        self.assertEqual(
            secret_scan.paket_sec("Windows", "AMD64"),
            ("windows_x64.zip", "d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e"),
        )

    def test_windows_arm64(self):
        self.assertEqual(
            secret_scan.paket_sec("Windows", "ARM64"),
            ("windows_arm64.zip", "b95f5e4f5c425cedca7ee203d9afd29597e692c4924a12ed42f970537c72cc0f"),
        )

    def test_linux_aarch64(self):
        self.assertEqual(
            secret_scan.paket_sec("Linux", "aarch64"),
            ("linux_arm64.tar.gz", "e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080"),
        )

    def test_linux_armv7l(self):
        self.assertEqual(
            secret_scan.paket_sec("Linux", "armv7l"),
            ("linux_armv7.tar.gz", "8d39f0d94ba0d774b2282187656fb039a2d82893ec1fd6be7d7121aae759a57d"),
        )

    def test_linux_armv6l(self):
        self.assertEqual(
            secret_scan.paket_sec("Linux", "armv6l"),
            ("linux_armv6.tar.gz", "5c2a4ee657a27614e10352bed2b8f1018ef9b05fc6c037cf737776bbe1255766"),
        )

    def test_mac_apple_silicon(self):
        self.assertEqual(
            secret_scan.paket_sec("Darwin", "arm64"),
            ("darwin_arm64.tar.gz", "b40ab0ae55c505963e365f271a8d3846efbc170aa17f2607f13df610a9aeb6a5"),
        )

    def test_linux_armv8l_uses_armv7(self):
        # 64 bit ARM çekirdek üzerinde 32 bit sistem (bazı Raspberry Pi kurulumları)
        self.assertEqual(secret_scan.paket_sec("Linux", "armv8l"), secret_scan.paket_sec("Linux", "armv7l"))

    def test_annotations_are_not_evaluated(self):
        # Python 3.8'de list[str] gibi ifadeler çalışırken hata verir; ertelenmiş olmalılar
        self.assertIsInstance(secret_scan.tara.__annotations__["return"], str)

    def test_unknown_platform_raises(self):
        with self.assertRaises(RuntimeError):
            secret_scan.paket_sec("Linux", "riscv64")


# Testlerde global git kimliğine dayanmamak için her commit'e verilen ayarlar
KIMLIK = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]


def git(klasor: Path, *argumanlar: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(klasor), *KIMLIK, *argumanlar],
                          capture_output=True, text=True, env=env)


def komut(*argumanlar: str) -> int:
    """secret_scan.main'i çıktısını susturarak çalıştırır."""
    with contextlib.redirect_stdout(io.StringIO()):
        return secret_scan.main(list(argumanlar))


class HookKurulumu(unittest.TestCase):
    """Hook'un kurulması, durumunun okunması ve commit'i gerçekten durdurması."""

    def setUp(self):
        self._gecici = tempfile.TemporaryDirectory()
        self.kok = Path(self._gecici.name)
        self.repo = self.kok / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        # Gerçek tarama yerine: sonuc.txt'deki sayıyla çıkan sahte tarama betiği
        self.betik = self.sahte_betik(self.kok / "tarayici")

    def tearDown(self):
        self._gecici.cleanup()

    def sahte_betik(self, klasor: Path, cikis: int = 0) -> Path:
        klasor.mkdir(parents=True, exist_ok=True)
        (klasor / "sonuc.txt").write_text(str(cikis))
        betik = klasor / "tarama.py"
        betik.write_text(
            "import sys, pathlib\n"
            "sys.exit(int((pathlib.Path(__file__).parent / 'sonuc.txt').read_text()))\n"
        )
        return betik

    def hook_dosyasi(self, repo: Path | None = None) -> Path:
        return (repo or self.repo) / ".git" / "hooks" / "pre-commit"

    def commit_dene(self, repo: Path | None = None, env: dict | None = None) -> int:
        repo = repo or self.repo
        dosya = repo / f"dosya{len(list(repo.iterdir()))}.txt"
        dosya.write_text("merhaba\n")
        git(repo, "add", dosya.name)
        return git(repo, "commit", "-q", "-m", "x", env=env).returncode

    def test_bos_repoya_kurar(self):
        self.assertEqual(secret_scan.hook_kur(self.repo, self.betik), "installed")
        self.assertTrue(self.hook_dosyasi().exists())
        self.assertNotIn(b"\r\n", self.hook_dosyasi().read_bytes())
        self.assertEqual(secret_scan.hook_durumu(self.repo, self.betik), "installed")

    def test_kurulmamis_repo_missing_doner(self):
        self.assertEqual(secret_scan.hook_durumu(self.repo, self.betik), "missing")

    def test_tekrar_kurulum_degistirmez(self):
        secret_scan.hook_kur(self.repo, self.betik)
        self.assertEqual(secret_scan.hook_kur(self.repo, self.betik), "unchanged")

    def test_eski_surumu_gunceller(self):
        self.hook_dosyasi().write_text("#!/bin/sh\n" + secret_scan.HOOK_ISARETI + "\necho eski\n")
        self.assertEqual(secret_scan.hook_durumu(self.repo, self.betik), "outdated")
        self.assertEqual(secret_scan.hook_kur(self.repo, self.betik), "updated")
        self.assertEqual(secret_scan.hook_durumu(self.repo, self.betik), "installed")

    def test_baska_hook_varsa_dokunmaz(self):
        self.hook_dosyasi().write_text("#!/bin/sh\necho benim\n")
        self.assertEqual(secret_scan.hook_durumu(self.repo, self.betik), "foreign")
        self.assertEqual(secret_scan.hook_kur(self.repo, self.betik), "foreign")
        self.assertEqual(self.hook_dosyasi().read_text(), "#!/bin/sh\necho benim\n")

    def test_hookspath_varsa_kurmaz(self):
        git(self.repo, "config", "core.hooksPath", ".husky")
        self.assertEqual(secret_scan.hook_kur(self.repo, self.betik), "hookspath")
        self.assertFalse(self.hook_dosyasi().exists())
        self.assertFalse((self.repo / ".husky").exists())

    def test_git_reposu_degilse_hata(self):
        bos = self.kok / "bos"
        bos.mkdir()
        with self.assertRaises(RuntimeError):
            secret_scan.hook_durumu(bos, self.betik)

    def test_worktree_ortak_hook_klasorunu_kullanir(self):
        self.assertEqual(self.commit_dene(), 0)
        wt = self.kok / "wt"
        git(self.repo, "worktree", "add", "-q", str(wt))
        self.assertEqual(secret_scan.hook_kur(wt, self.betik), "installed")
        self.assertTrue(self.hook_dosyasi().exists())

    def test_bulgu_varsa_commit_durur(self):
        self.betik = self.sahte_betik(self.kok / "tarayici", cikis=1)
        secret_scan.hook_kur(self.repo, self.betik)
        self.assertNotEqual(self.commit_dene(), 0)

    def test_tarama_yapilamazsa_commit_durur(self):
        self.betik = self.sahte_betik(self.kok / "tarayici", cikis=2)
        secret_scan.hook_kur(self.repo, self.betik)
        self.assertNotEqual(self.commit_dene(), 0)

    def test_temizse_commit_gecer(self):
        secret_scan.hook_kur(self.repo, self.betik)
        self.assertEqual(self.commit_dene(), 0)

    def test_bosluklu_yolda_hook_calisir(self):
        self.betik = self.sahte_betik(self.kok / "Claude Code" / "scripts", cikis=0)
        secret_scan.hook_kur(self.repo, self.betik)
        self.assertEqual(self.commit_dene(), 0)
        self.sahte_betik(self.kok / "Claude Code" / "scripts", cikis=1)
        self.assertNotEqual(self.commit_dene(), 0)

    def test_komut_kurulumda_0_doner(self):
        self.assertEqual(komut("--install-hook", str(self.repo)), 0)
        self.assertEqual(komut("--install-hook", str(self.repo)), 0)
        self.assertEqual(komut("--check-hook", str(self.repo)), 0)

    def test_komut_kontrolde_kurulu_degilse_1_doner(self):
        self.assertEqual(komut("--check-hook", str(self.repo)), 1)
        self.assertFalse(self.hook_dosyasi().exists())

    def test_komut_baska_hook_varsa_1_doner(self):
        self.hook_dosyasi().write_text("#!/bin/sh\necho benim\n")
        self.assertEqual(komut("--install-hook", str(self.repo)), 1)

    def test_komut_git_reposu_degilse_2_doner(self):
        bos = self.kok / "bos"
        bos.mkdir()
        self.assertEqual(komut("--check-hook", str(bos)), 2)

    def test_python_bulunamazsa_commit_durur(self):
        secret_scan.hook_kur(self.repo, self.betik)
        # PATH'te git ve sh kalır ama python kalmaz: hook çalışmalı, python'u bulamamalı ve durdurmalı.
        # Windows'ta sh, Git'in usr/bin klasöründedir (orada python yoktur). macOS/Linux'ta git'in
        # klasöründe (/usr/bin) python3 de olduğu için yalnızca git'e bağlantı içeren geçici bir
        # klasör kullanılır; git hook'u /bin/sh ile çalıştırır.
        git_yolu = Path(shutil.which("git"))
        if os.name == "nt":
            # git.exe cmd\ veya mingw64\bin altında olabilir; Git kök klasörü üst klasörlerde aranır.
            kok = next(p for p in git_yolu.parents if (p / "usr" / "bin" / "sh.exe").exists())
            klasor = os.pathsep.join([str(git_yolu.parent), str(kok / "usr" / "bin")])
        else:
            bin_klasoru = self.kok / "bin"
            bin_klasoru.mkdir()
            (bin_klasoru / "git").symlink_to(git_yolu)
            klasor = str(bin_klasoru)
        dosya = self.repo / "p.txt"
        dosya.write_text("x\n")
        git(self.repo, "add", dosya.name)
        sonuc = git(self.repo, "commit", "-q", "-m", "x", env=dict(os.environ, PATH=klasor))
        self.assertNotEqual(sonuc.returncode, 0)
        self.assertIn("Python 3.9+ not found", sonuc.stderr)


class BulguRaporu(unittest.TestCase):
    GECMIS = {"RuleID": "github-pat", "File": "a.py", "StartLine": 1,
              "Commit": "abcdef1234567890", "Fingerprint": "abcdef1234567890:a.py:github-pat:1"}
    STAGED = {"RuleID": "github-pat", "File": "b.py", "StartLine": 2,
              "Commit": "", "Fingerprint": "b.py:github-pat:2"}

    def test_gecmisteki_bulgu_icin_cikis_yolunu_soyler(self):
        rapor = secret_scan.bulgu_raporu([self.GECMIS])
        self.assertIn("abcdef12", rapor)
        self.assertIn(".gitleaksignore", rapor)
        self.assertIn("rotate", rapor)

    def test_yalnizca_staged_bulguda_gecmis_notu_yok(self):
        rapor = secret_scan.bulgu_raporu([self.STAGED])
        self.assertIn("(staged)", rapor)
        self.assertNotIn(".gitleaksignore", rapor)

    def test_rapor_degeri_icermez(self):
        bulgu = dict(self.STAGED, Secret="ghp_GERCEKOLMAYANDEGER", Match="token = ghp_GERCEKOLMAYANDEGER")
        self.assertNotIn("GERCEKOLMAYAN", secret_scan.bulgu_raporu([bulgu]))


if __name__ == "__main__":
    unittest.main()
