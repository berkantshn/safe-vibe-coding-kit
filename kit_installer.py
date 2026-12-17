"""Safe Vibe Coding Kit installer. Made By FALCREB.

Bu dosya yükleyicinin asıl kodudur; doğrudan değil, install.py üzerinden çalışır.
install.py önce Python sürümünü kontrol eder, sonra buradaki main()'i çağırır.

Usage (from the extracted kit folder):
  python install.py                      # asks for language and optional parts
  python install.py --lang tr --lsp no   # no questions (used by Claude)
  python install.py --check              # report only, change nothing
  python install.py --claude-md review   # keep your own CLAUDE.md for review in /setup
  python install.py --mark-merged        # record a finished CLAUDE.md merge (used by /setup)

What it does:
  1. Copies the slash commands and the scripts into ~/.claude, and the kit's
     rules to ~/.claude/kit/CLAUDE.md. Existing files that differ are backed
     up first to ~/.claude/kit-backups/<date-time>/. ~/.claude/CLAUDE.md is
     installed only if it is missing or an unmodified kit version; a user's
     own CLAUDE.md is kept and merged with Claude's help in /setup.
  2. Adds the plugin catalogs and installs the plugins in setup/plugins.json.
  3. Optionally installs language servers (TypeScript/PHP code intelligence).
  4. Reports what was already there, what was installed and what failed.

It is safe to run again: anything already in place is left alone. A copy is
kept at ~/.claude/scripts/install.py (with kit_installer.py next to it), so
/setup (or /kurulum) can re-sync the plugins later without the kit folder.

Exit code: 0 = everything in place, 1 = something is missing, failed or needs review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except AttributeError:
    pass

KIT_DIR = Path(__file__).resolve().parent
CLAUDE_DIR = Path.home() / ".claude"
SCRIPTS_DIR = CLAUDE_DIR / "scripts"
SETTINGS_FILE = SCRIPTS_DIR / "kit_settings.json"
# Kit'in kurallarının referans kopyası: kullanıcının CLAUDE.md'siyle karşılaştırmak için
KIT_CLAUDE_COPY = CLAUDE_DIR / "kit" / "CLAUDE.md"
# Son birleştirmede kullanılan kit kuralları: sonraki birleştirmede hangi kuralın eski
# kit'ten, hangisinin kullanıcıdan geldiğini ayırt etmek için
KIT_MERGE_BASE = CLAUDE_DIR / "kit" / "merged-base.md"

# Kit'in daha önce yayınlanmış CLAUDE.md sürümlerinin parmak izleri (en ve tr).
# Kullanıcının dosyası bunlardan biriyse hiç değiştirilmemiştir, sorusuz güncellenir.
# Yeni bir sürüm etiketlenince tests/test_install.py eksik olanı söyler; buraya ekle.
PREVIOUS_KIT_HASHES = frozenset({
    "43bba1d802e48e271bc78d67a3182a0c31311799d9f3cc4fe7a07852d15228ac",  # en, v1.0.0 öncesi
    "318a5b2ee097294df420ac10834b2a3de1be6442a75767822ebad37709da422b",  # en, v1.0.0 - v1.1.1
    "63cab9e9acff7b9454d6d8b3375c055c00cb101cf4d1c874aebe78ce44dcfa0e",  # tr, v1.0.0 öncesi
    "c945356d02e4ec09625d426d5744df0984451394e0ddeb1a866536fcd73a1c2f",  # tr, v1.0.0 - v1.1.1
    "ce786c0f5aaba835f50945ff3499a5413c32be465d75e5136b29ccc60441841f",  # en, v1.2.0
    "b17ad3fc4c61f25751d867c0b2190955772aeca4ff5354d5dddf0eed6981e10e",  # tr, v1.2.0
    "8cb1694895444414735b1d5286dfcee914289147e8058ebf5a96477882437873",  # en, v1.3.0
    "dd1a650d5410c2346d299d23e1cce0f6d63f19620439eaf8f1f3f07af532fdac",  # tr, v1.3.0
})
# Kit klasöründen çalışınca setup/plugins.json, kurulu kopyadan çalışınca kit_plugins.json
PLUGINS_FILE = next(
    (p for p in (KIT_DIR / "setup" / "plugins.json", KIT_DIR / "kit_plugins.json") if p.exists()),
    None,
)
FULL_INSTALL = (KIT_DIR / "en" / "CLAUDE.md").exists()

BANNER = r"""
███╗   ███╗ █████╗ ██████╗ ███████╗    ██████╗ ██╗   ██╗
████╗ ████║██╔══██╗██╔══██╗██╔════╝    ██╔══██╗╚██╗ ██╔╝
██╔████╔██║███████║██║  ██║█████╗      ██████╔╝ ╚████╔╝
██║╚██╔╝██║██╔══██║██║  ██║██╔══╝      ██╔══██╗  ╚██╔╝
██║ ╚═╝ ██║██║  ██║██████╔╝███████╗    ██████╔╝   ██║
╚═╝     ╚═╝╚═╝  ╚═╝╚═════╝ ╚══════╝    ╚═════╝    ╚═╝

███████╗ █████╗ ██╗      ██████╗██████╗ ███████╗██████╗
██╔════╝██╔══██╗██║     ██╔════╝██╔══██╗██╔════╝██╔══██╗
█████╗  ███████║██║     ██║     ██████╔╝█████╗  ██████╔╝
██╔══╝  ██╔══██║██║     ██║     ██╔══██╗██╔══╝  ██╔══██╗
██║     ██║  ██║███████╗╚██████╗██║  ██║███████╗██████╔╝
╚═╝     ╚═╝  ╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚═════╝
"""

PREREQUISITES = {
    "claude": "https://code.claude.com/docs/en/quickstart",
    "git": "https://git-scm.com/downloads",
    "gh": "https://cli.github.com  (gh auth login)",
    "node": "https://nodejs.org  (LTS)",
    "npm": "Node.js",
}

# Kit'in dosyalarında bulunan imza: kullanıcının kendi dosyalarını kit'inkilerden ayırır
KIT_MARKER = b"Made By FALCREB"

# Eski sürümlerdeki İngilizce komutlar; Claude Code'un yerleşik /resume ve /ship
# komutlarıyla çakıştıkları için adları değişti, eski kopyalar kaldırılır
OLD_COMMANDS = ["resume.md", "ship.md"]

# Claude Code sadece editör eklentisi olarak kuruluysa terminalde `claude` komutu
# olmaz; eklenti kendi claude programını bu editörlerin eklenti klasöründe taşır
EDITOR_DIRS = [".vscode", ".vscode-insiders", ".cursor"]

# Ekrana yazılan metinler: kullanıcının seçtiği dilde gösterilir
TEXT = {
    "title": {"en": "Safe Vibe Coding Kit setup", "tr": "Safe Vibe Coding Kit kurulumu"},
    "mode_check": {"en": "Check mode: nothing will be changed.", "tr": "Kontrol modu: hiçbir şey değiştirilmeyecek."},
    "mode_sync": {
        "en": "Kit folder not found next to this script: syncing plugins only.",
        "tr": "Bu script'in yanında kit klasörü yok: sadece plugin'ler eşitleniyor.",
    },
    "ask_lsp": {
        "en": "Do you write TypeScript/JavaScript or PHP? Install code intelligence for them? [y/N]: ",
        "tr": "TypeScript/JavaScript veya PHP ile kod yazıyor musun? Onlar için kod zekâsı kurulsun mu? [e/H]: ",
    },
    "sec_prereq": {"en": "Required programs", "tr": "Gerekli programlar"},
    "sec_files": {"en": "Rules, commands and scripts", "tr": "Kurallar, komutlar ve script'ler"},
    "sec_market": {"en": "Plugin catalogs (marketplaces)", "tr": "Plugin katalogları (marketplace)"},
    "sec_plugins": {"en": "Plugins", "tr": "Plugin'ler"},
    "sec_npm": {"en": "Language servers (npm, global)", "tr": "Dil sunucuları (npm, global)"},
    "sec_git": {"en": "Git identity", "tr": "Git kimliği"},
    "sec_summary": {"en": "Summary", "tr": "Özet"},
    "no_claude": {
        "en": "Without the claude command, plugins cannot be installed. Install Claude Code first.",
        "tr": "claude komutu olmadan plugin kurulamaz. Önce Claude Code'u kur.",
    },
    "claude_from_editor": {"en": "claude (from the editor extension: {})", "tr": "claude (editör eklentisinden: {})"},
    "no_plugins_file": {"en": "plugins.json not found", "tr": "plugins.json bulunamadı"},
    "backup_at": {"en": "Backups of changed files", "tr": "Değişen dosyaların yedeği"},
    "lsp_skipped": {"en": "optional, not selected", "tr": "isteğe bağlı, seçilmedi"},
    "auto_update": {
        "en": "(Claude Code updates these plugins by itself; when it says so, type /reload-plugins.)",
        "tr": "(Bu plugin'leri Claude Code kendisi günceller; haber verdiğinde /reload-plugins yaz.)",
    },
    "not_via_npm": {
        "en": "command exists but not installed with npm; version not verified",
        "tr": "komut var ama npm ile kurulmamış; sürüm doğrulanamadı",
    },
    "git_missing": {
        "en": "not set. Set your own name and GitHub email: git config --global user.name \"Your Name\" / user.email \"...@users.noreply.github.com\"",
        "tr": "tanımlı değil. Kendi adını ve GitHub e-postanı ayarla: git config --global user.name \"Adın\" / user.email \"...@users.noreply.github.com\"",
    },
    "newer_info": {
        "en": "Newer versions on npm (not upgraded automatically):",
        "tr": "npm'de daha yeni sürümler var (kendiliğinden yükseltilmedi):",
    },
    "major": {"en": "MAJOR VERSION CHANGE, check compatibility", "tr": "ANA SÜRÜM DEĞİŞİYOR, uyumluluğu kontrol et"},
    "claude_md_own": {
        "en": "You already have your own CLAUDE.md (your rules for Claude). What should happen to it?\n"
              "  [1] Install the kit's rules (yours is backed up)\n"
              "  [2] Keep yours and review the differences with Claude in /setup (recommended)\n"
              "Choice [1/2] (Enter = 2): ",
        "tr": "Zaten kendi CLAUDE.md dosyan (Claude için kuralların) var. Ne yapılsın?\n"
              "  [1] Kit'in kurallarını kur (seninki yedeklenir)\n"
              "  [2] Seninkini koru, farkları /kurulum'da Claude ile birlikte inceleyelim (önerilen)\n"
              "Seçim [1/2] (Enter = 2): ",
    },
    "claude_md_merged": {"en": "your merged version", "tr": "birleştirdiğin sürüm"},
    "pending": {
        "en": "To do: your CLAUDE.md has your own rules. Run /setup in Claude Code; Claude will compare it with the kit's rules and ask you about each difference.",
        "tr": "Yapılacak: CLAUDE.md'de kendi kuralların var. Claude Code'da /kurulum çalıştır; Claude kit'in kurallarıyla karşılaştırıp her fark için sana soracak.",
    },
    "marked": {
        "en": "Recorded: your CLAUDE.md is merged with this kit version. You will not be asked again until the kit's rules change.",
        "tr": "Kaydedildi: CLAUDE.md bu kit sürümüyle birleştirildi. Kit'in kuralları değişmedikçe bir daha sorulmayacak.",
    },
    "no_kit_copy": {
        "en": "~/.claude/kit/CLAUDE.md not found. Run install.py from the kit folder first.",
        "tr": "~/.claude/kit/CLAUDE.md bulunamadı. Önce install.py'yi kit klasöründen çalıştır.",
    },
    "problems": {"en": "Some steps are missing or failed:", "tr": "Eksik veya başarısız adımlar var:"},
    "all_ok": {"en": "Everything is in place.", "tr": "Her şey yerinde."},
    "restart": {
        "en": "Restart Claude Code (VS Code: Ctrl+Shift+P > Reload Window) so the changes take effect.",
        "tr": "Değişikliklerin devreye girmesi için Claude Code'u yeniden başlat (VS Code: Ctrl+Shift+P > Reload Window).",
    },
    "next": {
        "en": "Later, run /setup in Claude Code to re-sync the plugins.",
        "tr": "Daha sonra plugin'leri eşitlemek için Claude Code'da /kurulum çalıştır.",
    },
}

# Durum etiketleri
TAG = {
    "ok": {"en": "OK", "tr": "TAMAM"},
    "missing": {"en": "MISSING", "tr": "EKSİK"},
    "added": {"en": "ADDED", "tr": "EKLENDİ"},
    "installed": {"en": "INSTALLED", "tr": "KURULDU"},
    "enabled": {"en": "ENABLED", "tr": "AÇILDI"},
    "disabled": {"en": "DISABLED", "tr": "KAPALI"},
    "copied": {"en": "COPIED", "tr": "KOPYALANDI"},
    "updated": {"en": "UPDATED", "tr": "GÜNCELLENDİ"},
    "differs": {"en": "DIFFERENT", "tr": "FARKLI"},
    "synced": {"en": "SYNCED", "tr": "EŞİTLENDİ"},
    "removed": {"en": "REMOVED", "tr": "KALDIRILDI"},
    "to_remove": {"en": "WILL BE REMOVED", "tr": "KALDIRILACAK"},
    "review": {"en": "NEEDS REVIEW", "tr": "İNCELENMELİ"},
    "newer": {"en": "NEWER VERSION", "tr": "YENİ SÜRÜM VAR"},
    "skipped": {"en": "SKIPPED", "tr": "ATLANDI"},
    "warning": {"en": "WARNING", "tr": "UYARI"},
    "error": {"en": "ERROR", "tr": "HATA"},
}
CHANGE_TAGS = {"added", "installed", "enabled", "copied", "updated", "synced", "removed"}


def show_banner() -> None:
    """Büyük 'MADE BY FALCREB' yazısı; renk destekleyen terminalde renkli."""
    renkli = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
    if renkli and os.name == "nt":
        os.system("")  # Windows konsolunda ANSI renk kodlarını açar
    try:
        if renkli:
            print("\033[1;36m" + BANNER + "\033[0m")
        else:
            print(BANNER)
    except UnicodeEncodeError:
        print("\n  *** MADE BY FALCREB ***\n")
    print("  falcreb.com\n", flush=True)


def run(cmd: list[str], timeout: int = 300) -> tuple[bool, str]:
    path = shutil.which(cmd[0])
    if not path:
        return False, f"{cmd[0]} not found"
    try:
        result = subprocess.run(
            [path, *cmd[1:]], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False, f"timeout ({timeout}s)"
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def run_json(cmd: list[str]):
    ok, out = run(cmd)
    if not ok:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return None


def npm_global_versions() -> dict[str, str]:
    path = shutil.which("npm")
    if not path:
        return {}
    try:
        # npm ls bazı uyarılarda hata koduyla çıkar ama JSON'u yine basar
        result = subprocess.run(
            [path, "ls", "-g", "--depth=0", "--json"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=120,
        )
        deps = json.loads(result.stdout or "{}").get("dependencies", {})
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return {}
    return {name: info.get("version", "") for name, info in deps.items()}


def parse_version(v: str) -> tuple[int, ...] | None:
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return None


def editor_claude() -> Path | None:
    """Editör eklentisinin içindeki en yeni claude programını bulur, yoksa None."""
    exe = "claude.exe" if sys.platform == "win32" else "claude"
    candidates = []
    for editor in EDITOR_DIRS:
        for folder in (Path.home() / editor / "extensions").glob("anthropic.claude-code-*"):
            # Klasör adı örneği: anthropic.claude-code-2.1.325-win32-x64
            version = parse_version(folder.name.removeprefix("anthropic.claude-code-").split("-")[0])
            path = folder / "resources" / "native-binary" / exe
            if version and path.exists():
                candidates.append((version, path))
    return max(candidates)[1] if candidates else None


def is_kit_file(data: bytes) -> bool:
    """Dosya kit'in imzasını taşıyorsa True (kullanıcının kendi dosyası değildir)."""
    return KIT_MARKER in data


def normalized_hash(data: bytes) -> str:
    """Satır sonu farkını (Windows CRLF / LF) yok sayan SHA-256 parmak izi."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def claude_md_action(target: bytes | None, kit: bytes, settings: dict) -> str:
    """Kullanıcının CLAUDE.md'si için ne yapılacağına karar verir.

    install: dosya yok | same: kit'inkiyle aynı | update: kit'in değiştirilmemiş eski sürümü |
    merged: kullanıcı bu kit sürümüyle zaten birleştirdi | review: kullanıcının kendi dosyası
    """
    if target is None:
        return "install"
    current = normalized_hash(target)
    if current == normalized_hash(kit):
        return "same"
    if current in PREVIOUS_KIT_HASHES or current == settings.get("claude_md_installed"):
        return "update"
    if settings.get("claude_md_merged_kit") == normalized_hash(kit):
        return "merged"
    return "review"


def claude_md_choice(flag: str | None, interactive: bool, ask) -> str:
    """Kullanıcının kendi CLAUDE.md'si varken 'replace' mi 'review' mı yapılacağını seçer.

    Soru sorulamıyorsa (Claude çalıştırıyorsa) kullanıcının dosyasına asla dokunulmaz.
    """
    if flag:
        return flag
    if not interactive:
        return "review"
    return "replace" if ask().strip() == "1" else "review"


def record_merge() -> bool:
    """Birleştirmeyi kaydeder: kit kurallarının parmak izi + sonraki birleştirme için taban kopya."""
    if not KIT_CLAUDE_COPY.exists():
        return False
    kit_rules = KIT_CLAUDE_COPY.read_bytes()
    KIT_MERGE_BASE.parent.mkdir(parents=True, exist_ok=True)
    KIT_MERGE_BASE.write_bytes(kit_rules)
    save_settings({"claude_md_merged_kit": normalized_hash(kit_rules)})
    return True


def load_settings() -> dict:
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_settings(updates: dict) -> None:
    """Ayar dosyasına yazar; dosyadaki diğer kayıtları korur."""
    settings = load_settings()
    settings.update(updates)
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")


def ask_text(question: str) -> str:
    try:
        return input(question)
    except EOFError:
        return ""


def ask_yes_no(question: str) -> bool:
    try:
        answer = input(question).strip().lower()
    except EOFError:
        return False
    return answer in ("y", "yes", "e", "evet")


def choose_language(arg: str | None, saved: dict) -> str:
    if arg:
        return arg
    if not sys.stdin.isatty():
        return saved.get("lang", "en")
    default = saved.get("lang", "en")
    try:
        answer = input(f"Language / Dil  [1] English  [2] Türkçe  (Enter = {default}): ").strip()
    except EOFError:
        answer = ""
    return {"1": "en", "2": "tr", "en": "en", "tr": "tr"}.get(answer.lower(), default)


def main() -> int:
    # Python sürüm kontrolü install.py'de yapılır: bu dosya eski Python'da okunamaz bile
    parser = argparse.ArgumentParser(description="Safe Vibe Coding Kit installer. Made By FALCREB.")
    parser.add_argument("--lang", choices=["en", "tr"], help="language of the rules and commands")
    parser.add_argument("--lsp", choices=["yes", "no"], help="install TypeScript/PHP language servers")
    parser.add_argument("--check", action="store_true", help="report only, change nothing")
    parser.add_argument(
        "--claude-md", choices=["replace", "review"],
        help="when you have your own CLAUDE.md: replace it (backed up) or keep it for review in /setup",
    )
    parser.add_argument(
        "--mark-merged", action="store_true",
        help="record that your CLAUDE.md is merged with the kit's rules (used by /setup)",
    )
    args = parser.parse_args()
    saved = load_settings()

    # Birleştirme bittikten sonra /kurulum bunu çalıştırır: sadece kayıt düşer, başka bir şey yapmaz
    if args.mark_merged:
        lang = args.lang or saved.get("lang", "en")
        if not record_merge():
            print(TEXT["no_kit_copy"][lang])
            return 1
        print(TEXT["marked"][lang])
        return 0

    show_banner()
    lang = choose_language(args.lang, saved)

    def t(key: str) -> str:
        return TEXT[key][lang]

    if args.lsp:
        want_lsp = args.lsp == "yes"
    elif "lsp" in saved:
        want_lsp = bool(saved["lsp"])
    elif sys.stdin.isatty() and not args.check:
        want_lsp = ask_yes_no(t("ask_lsp"))
    else:
        want_lsp = False

    print(f"== {t('title')}  ({lang}, LSP: {'yes' if want_lsp else 'no'})")
    if args.check:
        print(t("mode_check"))
    if not FULL_INSTALL:
        print(t("mode_sync"))

    problems: list[str] = []
    changes: list[str] = []
    newer: list[str] = []
    pending: list[str] = []
    backup_dir = CLAUDE_DIR / "kit-backups" / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backups: list[Path] = []

    def report(tag: str, message: str) -> None:
        if tag in CHANGE_TAGS:
            changes.append(message)
        print(f"  [{TAG[tag][lang]}] {message}", flush=True)

    def section(key: str) -> None:
        print(f"\n== {t(key)}")

    def back_up(path: Path) -> None:
        """Üzerine yazmadan veya silmeden önce dosyanın yedeğini alır."""
        target = backup_dir / path.relative_to(CLAUDE_DIR)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        backups.append(target)

    def put_file(src: Path, dst: Path) -> bool:
        """src'yi dst'ye kopyalar (varsa önce yedekler) ve sonucu raporlar."""
        name = dst.relative_to(CLAUDE_DIR).as_posix()
        try:
            existed = dst.exists()
            if existed:
                back_up(dst)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            report("updated" if existed else "copied", name)
            return True
        except OSError as exc:
            report("error", f"{name}: {exc}")
            problems.append(name)
            return False

    # 1) Gerekli programlar
    section("sec_prereq")
    claude_ext = None
    if not shutil.which("claude"):
        claude_ext = editor_claude()
        if claude_ext:
            # Bu çalıştırma boyunca claude komutu eklentideki programı kullansın
            os.environ["PATH"] = f"{claude_ext.parent}{os.pathsep}{os.environ.get('PATH', '')}"
    missing_programs = set()
    for program, where in PREREQUISITES.items():
        if program == "claude" and claude_ext:
            report("ok", t("claude_from_editor").format(claude_ext))
        elif shutil.which(program):
            report("ok", program)
        else:
            missing_programs.add(program)
            report("missing", f"{program} -> {where}")
            problems.append(f"{program}")

    # 2) Dosyalar (sadece kit klasöründen çalışınca). CLAUDE.md aşağıda ayrıca ele alınır.
    if FULL_INSTALL:
        section("sec_files")
        pairs = [(KIT_DIR / lang / "CLAUDE.md", KIT_CLAUDE_COPY)]
        pairs += [(f, CLAUDE_DIR / "commands" / f.name) for f in sorted((KIT_DIR / lang / "commands").glob("*.md"))]
        pairs += [
            (KIT_DIR / "scripts" / "secret_scan.py", SCRIPTS_DIR / "secret_scan.py"),
            # Önce asıl kod, sonra onu çağıran install.py: yarıda kalırsa install.py boşa düşmesin
            (KIT_DIR / "kit_installer.py", SCRIPTS_DIR / "kit_installer.py"),
            (KIT_DIR / "install.py", SCRIPTS_DIR / "install.py"),
        ]
        if PLUGINS_FILE:
            pairs.append((PLUGINS_FILE, SCRIPTS_DIR / "kit_plugins.json"))
        for src, dst in pairs:
            name = dst.relative_to(CLAUDE_DIR).as_posix()
            if dst.exists() and dst.read_bytes() == src.read_bytes():
                report("ok", name)
            elif args.check:
                report("differs" if dst.exists() else "missing", name)
                problems.append(name)
            else:
                put_file(src, dst)
        # Eski adlı komutlar: sadece kit'in imzasını taşıyanlar yedeklenip kaldırılır
        for old_name in OLD_COMMANDS:
            old = CLAUDE_DIR / "commands" / old_name
            if not old.exists() or not is_kit_file(old.read_bytes()):
                continue
            name = old.relative_to(CLAUDE_DIR).as_posix()
            if args.check:
                # Kontrol modu gerçek kurulumda ne olacağını söyler: bu dosya silinecek
                report("to_remove", name)
                problems.append(name)
                continue
            try:
                back_up(old)
                old.unlink()
                report("removed", name)
            except OSError as exc:
                report("error", f"{name}: {exc}")
                problems.append(name)

    # 2b) CLAUDE.md: kullanıcının kendi kuralları varsa üzerine yazılmaz, Claude ile birleştirilir
    claude_src = KIT_DIR / lang / "CLAUDE.md" if FULL_INSTALL else KIT_CLAUDE_COPY
    if claude_src.exists():
        if not FULL_INSTALL:
            section("sec_files")
        claude_dst = CLAUDE_DIR / "CLAUDE.md"
        kit_rules = claude_src.read_bytes()
        action = claude_md_action(claude_dst.read_bytes() if claude_dst.exists() else None, kit_rules, saved)
        if action == "review" and not args.check:
            choice = claude_md_choice(args.claude_md, sys.stdin.isatty(), lambda: ask_text(t("claude_md_own")))
            if choice == "replace":
                action = "update"
        if action == "same":
            report("ok", "CLAUDE.md")
            if not args.check:
                save_settings({"claude_md_installed": normalized_hash(kit_rules)})
        elif action == "merged":
            report("ok", f"CLAUDE.md ({t('claude_md_merged')})")
        elif action == "review":
            report("review", "CLAUDE.md")
            pending.append(t("pending"))
        elif args.check:
            report("missing" if action == "install" else "differs", "CLAUDE.md")
            problems.append("CLAUDE.md")
        elif put_file(claude_src, claude_dst):
            save_settings({"claude_md_installed": normalized_hash(kit_rules)})

    if backups:
        print(f"  {t('backup_at')}: {backup_dir}")

    if not args.check:
        save_settings({"lang": lang, "lsp": want_lsp})

    if not PLUGINS_FILE:
        report("error", t("no_plugins_file"))
        problems.append("plugins.json")
        return finish(t, problems, changes, newer, pending)
    if "claude" in missing_programs:
        print("\n" + t("no_claude"))
        return finish(t, problems, changes, newer, pending)

    config = json.loads(PLUGINS_FILE.read_text(encoding="utf-8"))

    def selected(item: dict) -> bool:
        return item.get("group", "core") == "core" or (item.get("group") == "lsp" and want_lsp)

    # 3) Marketplace'ler
    section("sec_market")
    existing = {m.get("name") for m in (run_json(["claude", "plugin", "marketplace", "list", "--json"]) or [])}
    for market in config["marketplaces"]:
        if market["name"] in existing:
            report("ok", market["name"])
        elif args.check:
            report("missing", market["name"])
            problems.append(market["name"])
        else:
            ok, out = run(["claude", "plugin", "marketplace", "add", market["source"]])
            report("added" if ok else "error", market["name"] if ok else f"{market['name']}: {out[-300:]}")
            if not ok:
                problems.append(market["name"])
    if not args.check:
        run(["claude", "plugin", "marketplace", "update"])

    # 4) Plugin'ler
    section("sec_plugins")
    installed = run_json(["claude", "plugin", "list", "--json"]) or []
    state = {p.get("id"): p for p in installed}
    for plugin in config["plugins"]:
        pid = plugin["id"]
        info = state.get(pid)
        if not selected(plugin):
            if not info:
                report("skipped", f"{pid} ({t('lsp_skipped')})")
            else:
                report("ok", f"{pid} ({info.get('version', '?')})")
            continue
        if info and info.get("enabled", True):
            report("ok", f"{pid} ({info.get('version', '?')})")
        elif info:
            if args.check:
                report("disabled", pid)
                problems.append(pid)
            else:
                ok, out = run(["claude", "plugin", "enable", pid])
                report("enabled" if ok else "error", pid if ok else f"{pid}: {out[-300:]}")
                if not ok:
                    problems.append(pid)
        elif args.check:
            report("missing", pid)
            problems.append(pid)
        else:
            ok, out = run(["claude", "plugin", "install", pid])
            report("installed" if ok else "error", pid if ok else f"{pid}: {out[-300:]}")
            if not ok:
                problems.append(pid)
    print(f"  {t('auto_update')}")

    # 5) npm araçları: sürümler sabit; farklıysa listedeki kurulur, yenisi varsa sadece bilgi verilir
    tools = [tool for tool in config["npm_tools"] if selected(tool)]
    if tools:
        section("sec_npm")
        npm_versions = npm_global_versions()
        for tool in tools:
            package, target = tool["package"], tool["version"]
            label = f"{package}@{target}"
            current = npm_versions.get(package)
            if "npm" in missing_programs:
                report("skipped", f"{label} (npm)")
                problems.append(label)
                continue
            if current == target:
                report("ok", label)
            elif current is None and shutil.which(tool["command"]):
                report("warning", f"{package}: {t('not_via_npm')} ({target})")
            elif args.check:
                report("differs" if current else "missing", f"{package}: {current or '-'} -> {target}")
                problems.append(label)
            else:
                ok, out = run(["npm", "install", "-g", label], timeout=600)
                if ok:
                    report("synced" if current else "installed", f"{package}: {current} -> {target}" if current else label)
                else:
                    report("error", f"{label}: {out[-300:]}")
                    problems.append(label)
            ok, out = run(["npm", "view", package, "version"], timeout=60)
            lines = out.strip().splitlines() if ok else []
            latest = lines[0].strip() if lines else ""
            have, avail = parse_version(target), parse_version(latest)
            if have and avail and avail > have:
                major = f" ({t('major')})" if avail[0] != have[0] else ""
                report("newer", f"{package}: {target} -> {latest}{major}")
                newer.append(f"{package} {target} -> {latest}{major}")

    # 6) Git kimliği: sadece rapor edilir, script hiçbir zaman değiştirmez
    section("sec_git")
    _, name = run(["git", "config", "--global", "user.name"])
    _, email = run(["git", "config", "--global", "user.email"])
    if name and email and "@" in email:
        report("ok", f"{name} <{email}>")
    else:
        report("missing", t("git_missing"))
        problems.append("git identity")

    return finish(t, problems, changes, newer, pending)


def finish(t, problems: list[str], changes: list[str], newer: list[str], pending: list[str]) -> int:
    print(f"\n== {t('sec_summary')}")
    if newer:
        print(f"  {t('newer_info')}")
        for line in newer:
            print(f"    * {line}")
    if problems:
        print(f"  {t('problems')}")
        for p in problems:
            print(f"    - {p}")
    elif not pending:
        print(f"  {t('all_ok')}")
    # Kullanıcının yapması gereken işler (örn. CLAUDE.md farklarını incelemek)
    for line in pending:
        print(f"  {line}")
    if changes:
        print(f"  {t('restart')}")
    print(f"  {t('next')}")
    print("\n  Made By FALCREB · falcreb.com")
    return 1 if problems or pending else 0
