# İlerleme Notları

### [2026-12-16 15:36 - DESKTOP-RONHK6V]
- **Yapılanlar & Kararlar:**
  - v1.2.1 hazırlandı (branch `fix/installer-deferred-issues`, PR ile main'e). Ertelenen üç küçük konu kapatıldı.
  - Eski Python düzeltmesi: Python bir dosyayı çalıştırmadan önce tamamını okuduğu için sürüm kontrolü aynı dosyada kalınca 3.6 ve öncesinde hiç çalışamıyordu. Karar: yükleyici ikiye ayrıldı. `install.py` Python 2.7'nin de okuyabileceği sade bir kapı dosyası (sadece sürüm kontrolü), asıl kod `kit_installer.py`. Neden: kullanıcının yazdığı komut (`python install.py`) ve `/kurulum` içindeki yollar değişmesin. Docker'da Python 2.7, 3.6, 3.8 ve 3.9 ile denendi.
  - `--check` modunda eski `/resume` ve `/ship` komutları artık "KALDIRILACAK" olarak görünüyor ("FARKLI" yanıltıcıydı).
  - Yükleyicinin `main()` akışı için 15 uçtan uca test eklendi (`tests/test_install_flow.py`): sahte bir `~/.claude` klasöründe çalışır, claude/npm/git taklit edilir, gerçek kuruluma dokunmaz. Toplam test 44.
  - Konuşmada netleşen bilgi: kit kararları ve notları sadece `/yukle` çalışınca PROGRESS.md'ye yazar; Claude'un kendisi hafıza tutmaz, `/devam` bu notları okuyarak kaldığın yeri çıkarır. Kararların gerekçesini zorunlu kılan bir şablon değişikliği istenmedi.
- **Son Commit:** f6fc9cd test: add end-to-end tests for the installer flow
- **Aktif Branch:** main
- **Sıradaki İlk İş (Next Action):** Belirli bir iş planlanmadı. GitHub Releases'ta v1.2.1 zip'inin `kit_installer.py` içerdiğini kontrol etmek iyi olur.
- **Bilinen Sorunlar / Dikkat Edilmesi Gerekenler:**
  - Yeni bir sürüm etiketlendikten sonra `test_every_released_claude_md_is_known` başarısız olursa, mesajdaki parmak izlerini `kit_installer.py` (artık `install.py` değil) içindeki `PREVIOUS_KIT_HASHES` listesine ekle. v1.2.1'de CLAUDE.md değişmedi, liste güncel.
  - `install.py` bilerek eski yazımla tutuluyor: içine f-string, tip ipucu vb. ekleme; `test_launcher_uses_only_old_syntax` bunu kontrol ediyor.
  - Hâlâ ertelenen küçük konular: birleştirmeden sonra CLAUDE.md tamamen başka bir dosyayla değiştirilirse fark edilmiyor; BOM/son satır farkı "incelenmeli" çıkarıyor; git programı olmayan bir ortamda 2 eski test atlanmak yerine hata veriyor.
  - Bu repo public: PROGRESS.md'ye secret veya kişisel bilgi yazma.

### [2026-11-30 10:22 - DESKTOP-RONHK6V]
- **Yapılanlar & Kararlar:**
  - Proje denetlendi: hassas bilgi yok (dosyalar, tüm git geçmişi, demo GIF, commit kimlikleri temiz), Dependabot uyarısı yok.
  - v1.2.0 yayınlandı (PR #5-#8): İngilizce komutlar `/continue` ve `/upload` oldu (Claude Code'un yerleşik `/resume` ve `/ship` komutlarıyla çakışıyordu); secret taraması Windows/Linux ARM ve Raspberry Pi'de çalışıyor; Python 3.9+ kontrolü eklendi.
  - Kullanıcının kendi CLAUDE.md'si artık değiştirilmiyor: `/kurulum` (`/setup`) adımında Claude karşılaştırıp çakışmaları açıklıyor, genelde kit'in kuralını, güvenlik konularında daha sıkı olanı öneriyor ve onayla birleştiriyor. Birleştirme tabanı `~/.claude/kit/merged-base.md` olarak saklanıyor.
  - Projeye ilk testler eklendi (`python -m unittest discover -s tests`, 29 test, zip'e girmiyor). Bağımsız kod incelemesinin önemli bulguları düzeltildi.
  - PR #9: v1.2.0'ın CLAUDE.md parmak izleri yükleyicideki listeye eklendi; yeni sürüm etiketlenip liste güncellenmezse test uyarıyor.
- **Son Commit:** 40f8800 Merge pull request #9 from berkantshn/chore/kit-hash-guard
- **Aktif Branch:** main
- **Sıradaki İlk İş (Next Action):** Belirli bir iş planlanmadı. Aday: aşağıdaki ertelenmiş küçük konulardan birini ele almak (en faydalısı yükleyicinin ana akışı için otomatik test).
- **Bilinen Sorunlar / Dikkat Edilmesi Gerekenler:**
  - Yeni bir sürüm (v1.3) etiketlendikten sonraki ilk PR'da `test_every_released_claude_md_is_known` başarısız olursa, mesajdaki parmak izlerini `install.py` içindeki `PREVIOUS_KIT_HASHES` listesine ekle (hata değil, hatırlatma).
  - Ertelenen küçük konular: `--check` eski komutu "FARKLI" diye gösteriyor ("kaldırılacak" demeli); birleştirmeden sonra CLAUDE.md tamamen başka bir dosyayla değiştirilirse fark edilmiyor; BOM/son satır farkı "incelenmeli" çıkarıyor; yükleyicinin `main()` akışı için otomatik test yok; Python 3.6 ve öncesinde anlaşılır mesaj yerine sözdizimi hatası çıkıyor.
  - Windows'ta Claude yükleyiciyi çalıştırırken CLAUDE.md sorusu ekrana düşebilir (güvenli seçenek uygulanır); `/kurulum` bu yüzden `--claude-md review` ile çalıştırıyor.
  - Bu repo public: PROGRESS.md'ye secret veya kişisel bilgi yazma.
