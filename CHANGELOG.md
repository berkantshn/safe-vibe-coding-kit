# Changelog

Bu proje [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/) formatını takip eder.

## [Unreleased]

### Değişenler
- Yükleyici, hiç değiştirilmemiş v1.2.0 `CLAUDE.md` dosyalarını da tanıyor; sonraki sürümde bu kullanıcılara gereksiz "farkları inceleyelim" sorusu çıkmayacak. Yeni bir sürüm yayınlanıp bu liste güncellenmezse testler uyarıyor.
- Geliştirme sürecini bilgisayarlar arasında takip etmek için `PROGRESS.md` ilerleme notu eklendi (indirilen zip'e girmez).

## [1.2.0] - 2026-11-30

### Eklenenler
- Kullanıcının kendi `CLAUDE.md` dosyası artık sessizce değiştirilmiyor: yükleyici sorar, `/kurulum` (`/setup`) adımında Claude iki dosyayı karşılaştırır, her çakışmayı açıklayıp öneri sunar ve onay alınca birleştirir. Kit'in değiştirilmemiş eski sürümleri sorusuz güncellenir.

### Düzeltilenler
- İngilizce `/resume` ve `/ship` komutları Claude Code'un kendi yerleşik komutlarıyla çakışıyordu; adları `/continue` ve `/upload` oldu. Yükleyici eski kopyaları yedekleyip kaldırıyor, kullanıcının kendi yazdığı aynı adlı dosyalara dokunmuyor.
- Secret taraması ARM işlemcili bilgisayarlarda (Windows ARM, Linux ARM, Raspberry Pi) çalışmadığı için commit'leri kilitliyordu; artık bu bilgisayarlar için de doğrulanmış gitleaks paketi indiriliyor. Yükleyici Python 3.9'dan eski sürümlerde anlaşılır bir mesajla duruyor.

## [1.1.1] - 2026-11-14

### Düzeltilenler
- Claude Code sadece VS Code eklentisi olarak kuruluysa yükleyici "claude komutu yok" diyerek duruyordu; artık eklentinin içindeki programı bulup kullanıyor.

## [1.1.0] - 2026-11-13

### Eklenenler
- Tek komutluk yükleyici (`install.py`): mevcut dosyaları otomatik yedekler, kit'i kopyalar, plugin'leri kurar ve sonucu raporlar. Kurulum sırasında büyük "MADE BY FALCREB" yazısı gösterir.
- Seçilmiş plugin'ler: superpowers, context7, playwright, frontend-design, security-guidance; isteğe bağlı TypeScript/PHP dil sunucuları (sürümleri sabit, yeni sürüm çıkınca bilgi verilir).
- Plugin'leri sonradan Claude Code içinden eşitlemek için `/setup` (Türkçe: `/kurulum`) komutu.

## [1.0.0] - 2026-11-02

### Eklenenler
- Her commit öncesi çalışan gitleaks secret taraması (`scripts/secret_scan.py`).
- İndirilebilir zip paketi: GitHub Releases, kurulum artık `git clone` gerektirmiyor.
- README için gerçek terminal çıktısından üretilmiş demo.
