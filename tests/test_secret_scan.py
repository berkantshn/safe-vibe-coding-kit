"""secret_scan.py için birim testleri: her platformda doğru gitleaks paketinin seçilmesi."""
import sys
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


if __name__ == "__main__":
    unittest.main()
