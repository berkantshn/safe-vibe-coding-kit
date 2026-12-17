#!/usr/bin/env python3
"""Secret scan with gitleaks: git history + staged files.

Usage:     python ~/.claude/scripts/secret_scan.py [project-folder]
Exit code: 0 = clean, 1 = findings, 2 = scan could not run.

Git hook:  python ~/.claude/scripts/secret_scan.py --install-hook [project-folder]
           python ~/.claude/scripts/secret_scan.py --check-hook [project-folder]
           --install-hook writes a git pre-commit hook that runs this scan before
           every commit; a finding or a failed scan stops the commit. It never
           replaces another pre-commit hook or a core.hooksPath setting (husky etc.).
           Exit code: 0 = hook in place, 1 = not installed (see message), 2 = error.

gitleaks is downloaded at a pinned version and verified against its official
checksum; a modified file is never run. Findings are masked, so secret values
are not printed. Reviewed false positives go in the project's .gitleaksignore.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import shlex
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

SURUM = "8.30.1"
# Değerler gitleaks'in resmi gitleaks_8.30.1_checksums.txt dosyasından alınmıştır.
# Anahtar: (platform.system(), platform.machine() küçük harfle)
PAKETLER = {
    ("Windows", "amd64"): ("windows_x64.zip", "d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e"),
    ("Windows", "arm64"): ("windows_arm64.zip", "b95f5e4f5c425cedca7ee203d9afd29597e692c4924a12ed42f970537c72cc0f"),
    ("Linux", "x86_64"): ("linux_x64.tar.gz", "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"),
    ("Linux", "aarch64"): ("linux_arm64.tar.gz", "e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080"),
    ("Linux", "armv7l"): ("linux_armv7.tar.gz", "8d39f0d94ba0d774b2282187656fb039a2d82893ec1fd6be7d7121aae759a57d"),
    # 64 bit ARM çekirdek + 32 bit sistem: 32 bit (armv7) paketi çalışır
    ("Linux", "armv8l"): ("linux_armv7.tar.gz", "8d39f0d94ba0d774b2282187656fb039a2d82893ec1fd6be7d7121aae759a57d"),
    ("Linux", "armv6l"): ("linux_armv6.tar.gz", "5c2a4ee657a27614e10352bed2b8f1018ef9b05fc6c037cf737776bbe1255766"),
    ("Darwin", "arm64"): ("darwin_arm64.tar.gz", "b40ab0ae55c505963e365f271a8d3846efbc170aa17f2607f13df610a9aeb6a5"),
    ("Darwin", "x86_64"): ("darwin_x64.tar.gz", "dfe101a4db2255fc85120ac7f3d25e4342c3c20cf749f2c20a18081af1952709"),
}
ARAC_KLASORU = Path.home() / ".claude" / "tools" / f"gitleaks-{SURUM}"

# Hook dosyasının bize ait olduğunu bu satırdan anlarız; başka birinin hook'una dokunmayız.
HOOK_ISARETI = "# safe-vibe-coding secret-scan hook"
BU_BETIK = Path(__file__).resolve()


def paket_sec(sistem: str, makine: str) -> tuple:
    """Bu bilgisayara uygun (paket eki, checksum) çiftini döndürür; yoksa hata verir."""
    anahtar = (sistem, makine.lower())
    if anahtar not in PAKETLER:
        raise RuntimeError(f"No gitleaks package defined for this platform: {anahtar}")
    return PAKETLER[anahtar]


def araci_hazirla() -> Path:
    """gitleaks kurulu değilse indirir, checksum tutmazsa durur."""
    exe = ARAC_KLASORU / ("gitleaks.exe" if platform.system() == "Windows" else "gitleaks")
    if exe.exists():
        return exe
    ek, beklenen = paket_sec(platform.system(), platform.machine())
    url = f"https://github.com/gitleaks/gitleaks/releases/download/v{SURUM}/gitleaks_{SURUM}_{ek}"
    with urllib.request.urlopen(url, timeout=120) as yanit:
        veri = yanit.read()
    if hashlib.sha256(veri).hexdigest() != beklenen:
        raise RuntimeError("Checksum mismatch, the downloaded file was not run.")
    ARAC_KLASORU.mkdir(parents=True, exist_ok=True)
    if ek.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(veri)) as arsiv:
            exe.write_bytes(arsiv.read(exe.name))
    else:
        with tarfile.open(fileobj=io.BytesIO(veri), mode="r:gz") as arsiv:
            exe.write_bytes(arsiv.extractfile(exe.name).read())
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    return exe


def tara(exe: Path, proje: Path, ek_argumanlar: list[str]) -> list[dict]:
    """Tek bir tarama çalıştırır, maskelenmiş bulguları döndürür."""
    with tempfile.TemporaryDirectory() as gecici:
        rapor = Path(gecici) / "rapor.json"
        sonuc = subprocess.run(
            [str(exe), "git", "--redact=100", "--no-banner", "--log-level=error",
             "--report-format=json", f"--report-path={rapor}",
             f"--gitleaks-ignore-path={proje}",
             *ek_argumanlar, str(proje)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        # gitleaks: 0 = temiz, 1 = bulgu var; başka bir kod aracın kendi hatasıdır.
        if sonuc.returncode not in (0, 1):
            raise RuntimeError(f"gitleaks failed: {sonuc.stderr.strip()[:300]}")
        return json.loads(rapor.read_text(encoding="utf-8")) if rapor.exists() else []


def hook_metni(betik: Path) -> str:
    """pre-commit hook'unun içeriği: Python'u bulur, taramayı çalıştırır, sonuç 0 değilse commit durur."""
    # Windows'taki Microsoft Store kısayolu gibi sahte python'lar sürüm kontrolünden geçemez, atlanır.
    return (
        "#!/bin/sh\n"
        f"{HOOK_ISARETI}\n"
        "# Installed by secret_scan.py --install-hook. Runs the gitleaks secret scan\n"
        "# before every commit; a finding or a failed scan stops the commit.\n"
        "for py in python3 python; do\n"
        "  if command -v \"$py\" >/dev/null 2>&1 && "
        "\"$py\" -c \"import sys; sys.exit(sys.version_info < (3, 9))\" >/dev/null 2>&1; then\n"
        f"    exec \"$py\" {shlex.quote(betik.as_posix())} .\n"
        "  fi\n"
        "done\n"
        "echo \"secret scan: Python 3.9+ not found, commit stopped.\" >&2\n"
        "exit 1\n"
    )


def _hook_yolu(proje: Path) -> Path:
    """Projenin pre-commit hook dosyasının yolu; worktree'de ana reponun hook klasörü."""
    sonuc = subprocess.run(["git", "-C", str(proje), "rev-parse", "--git-path", "hooks"],
                           capture_output=True, text=True)
    if sonuc.returncode:
        raise RuntimeError(f"not a git repository: {proje}")
    klasor = Path(sonuc.stdout.strip())
    return (klasor if klasor.is_absolute() else proje / klasor) / "pre-commit"


def hook_durumu(proje: Path, betik: Path = BU_BETIK) -> str:
    """installed / outdated / missing / foreign / hookspath. Hiçbir şey yazmaz."""
    yol = _hook_yolu(proje)
    # husky gibi araçlar kendi hook klasörünü kullanır; o zaman .git/hooks hiç çalışmaz.
    if subprocess.run(["git", "-C", str(proje), "config", "--get", "core.hooksPath"],
                      capture_output=True, text=True).stdout.strip():
        return "hookspath"
    if not yol.exists():
        return "missing"
    icerik = yol.read_bytes()
    if icerik == hook_metni(betik).encode("utf-8"):
        return "installed"
    if HOOK_ISARETI.encode("utf-8") in icerik:
        return "outdated"
    return "foreign"


def hook_kur(proje: Path, betik: Path = BU_BETIK) -> str:
    """Hook'u kurar veya günceller: installed / updated / unchanged / foreign / hookspath."""
    durum = hook_durumu(proje, betik)
    if durum in ("foreign", "hookspath"):
        return durum
    if durum == "installed":
        return "unchanged"
    yol = _hook_yolu(proje)
    yol.parent.mkdir(parents=True, exist_ok=True)
    # Satır sonu LF olmalı: CRLF'li bir sh betiği macOS/Linux'ta çalışmaz.
    yol.write_bytes(hook_metni(betik).encode("utf-8"))
    yol.chmod(0o755)
    return "installed" if durum == "missing" else "updated"


HOOK_MESAJLARI = {
    "installed": "Hook installed: the secret scan runs before every commit in this project.",
    "updated": "Hook updated to the current version: the secret scan runs before every commit.",
    "unchanged": "Hook already installed: the secret scan runs before every commit.",
    "missing": "Hook not installed. Install it with: secret_scan.py --install-hook .",
    "outdated": "Hook installed but outdated. Update it with: secret_scan.py --install-hook .",
    "foreign": "Another pre-commit hook already exists ({yol}); it was not changed. "
               "Run the scan manually before each commit.",
    "hookspath": "This project uses its own hook folder (core.hooksPath, e.g. husky); nothing was installed. "
                 "Run the scan manually before each commit.",
}


def hook_komutu(proje: Path, kur: bool) -> int:
    try:
        durum = hook_kur(proje) if kur else hook_durumu(proje)
        print(HOOK_MESAJLARI[durum].format(yol=_hook_yolu(proje)))
    except (RuntimeError, OSError) as hata:
        print(f"ERROR: {hata}")
        return 2
    basarili = ("installed", "updated", "unchanged") if kur else ("installed",)
    return 0 if durum in basarili else 1


def main(argv: list[str] | None = None) -> int:
    # Windows konsolunda Türkçe karakterler bozulmasın (çıktı yönlendirilmişse atlanır).
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ayristirici = argparse.ArgumentParser(description="Secret scan with gitleaks.")
    secenek = ayristirici.add_mutually_exclusive_group()
    secenek.add_argument("--install-hook", action="store_true",
                         help="install the git pre-commit hook that runs this scan before every commit")
    secenek.add_argument("--check-hook", action="store_true",
                         help="report whether the hook is installed; changes nothing")
    ayristirici.add_argument("path", nargs="?", default=".", help="project folder (default: .)")
    argumanlar = ayristirici.parse_args(argv)
    proje = Path(argumanlar.path).resolve()
    if argumanlar.install_hook or argumanlar.check_hook:
        return hook_komutu(proje, kur=argumanlar.install_hook)
    if subprocess.run(["git", "-C", str(proje), "rev-parse", "--git-dir"], capture_output=True).returncode:
        print(f"ERROR: not a git repository: {proje}")
        return 2
    try:
        exe = araci_hazirla()
        bulgular = tara(exe, proje, ["--staged"])
        # İlk yüklemede henüz commit yoktur, geçmiş taraması atlanır.
        commit_var = not subprocess.run(
            ["git", "-C", str(proje), "rev-parse", "--verify", "-q", "HEAD"], capture_output=True
        ).returncode
        if commit_var:
            bulgular += tara(exe, proje, ["--log-opts=--all"])
    except (RuntimeError, OSError) as hata:
        print(f"ERROR: scan could not run: {hata}")
        return 2

    if not bulgular:
        print("Clean: no secrets found.")
        return 0
    print(bulgu_raporu(bulgular))
    return 1


def bulgu_raporu(bulgular: list[dict]) -> str:
    """Maskelenmiş bulgu listesi; secret değerinin kendisi asla yazılmaz."""
    satirlar = [f"{len(bulgular)} possible secret(s) found (values hidden):"]
    for b in bulgular:
        konum = b.get("Commit", "")[:8] or "staged"
        satirlar.append(f"  {b['RuleID']}  {b['File']}:{b['StartLine']}  ({konum})  id: {b.get('Fingerprint', '')}")
    # Geçmişteki bir bulgu, düzeltilene kadar her commit'i durdurur; kullanıcıya çıkış yolunu söyle.
    if any(b.get("Commit") for b in bulgular):
        satirlar.append(
            "Findings with a commit hash are already in git history. Stopping this commit does not remove "
            "them, and every commit stays blocked until they are handled: rotate the key first, then either "
            "clean the history (ask before any force push) or, if it is a false positive, add its id to the "
            "project's .gitleaksignore file."
        )
    return "\n".join(satirlar)


if __name__ == "__main__":
    sys.exit(main())
