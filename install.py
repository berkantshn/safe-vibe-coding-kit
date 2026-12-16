#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Safe Vibe Coding Kit installer. Made By FALCREB.

Usage (from the extracted kit folder):
  python install.py                      # asks for language and optional parts
  python install.py --lang tr --lsp no   # no questions (used by Claude)
  python install.py --check              # report only, change nothing

The installer itself is in kit_installer.py; see its description for details.
"""
# Bu dosya bilerek çok sade yazıldı: Python 2.7 ve 3.0-3.8 de okuyabilsin diye
# f-string, tip ipucu gibi yeni yazım biçimleri burada KULLANILMAZ. Python bir
# dosyayı çalıştırmadan önce tamamını okur; asıl kod (kit_installer.py) eski
# Python'da okunamadığı için sürüm kontrolü ayrı ve sade bir dosyada yapılır.
import sys

MIN_PYTHON = (3, 9)


def python_ok(version):
    """Yükleyici Python 3.9 ve sonrasında çalışır."""
    return tuple(version[:2]) >= MIN_PYTHON


if __name__ == "__main__":
    if not python_ok(sys.version_info):
        sys.stdout.write(
            "Python 3.9 or newer is required, this is %d.%d / "
            "Python 3.9 veya daha yenisi gerekli, bu %d.%d: https://www.python.org/downloads/\n"
            "(macOS / Linux: python3 install.py)\n" % (sys.version_info[:2] * 2)
        )
        sys.exit(1)
    from kit_installer import main

    sys.exit(main())
