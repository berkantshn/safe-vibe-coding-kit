Safe Vibe Coding Kit plugin'lerini bu bilgisayara kur veya eşitle.

<!-- Made By FALCREB -->

1. Cevabına bu banner'ı olduğu gibi, bir kod bloğu içinde göstererek başla:

```text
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
```

2. `~/.claude/scripts/kit_settings.json` yoksa veya içinde `lsp` değeri
   yoksa, TypeScript/JavaScript veya PHP ile kod yazıp yazmadığımı sor (dil
   sunucularının kurulup kurulmayacağını bu belirler). Varsa kayıtlı seçimi
   kullan.
3. Önce hiçbir şeyi değiştirmeden durumu gör (macOS/Linux'ta `python` yerine `python3`):
   `python ~/.claude/scripts/install.py --check --lang tr`
4. Eksik varsa kısaca listele ve kurulumu çalıştır:
   `python ~/.claude/scripts/install.py --lang tr --lsp <yes|no> --claude-md review`
   - "Gerekli programlar"da EKSİK çıkan bir program (node, gh vb.) varsa
     kendin kurma; nereden kurulacağını söyle.
   - Git kimliği EKSİK çıkarsa kendi adım ve GitHub e-postamla nasıl
     ayarlanacağını söyle; değer uydurma.
   - Bir npm aracı için YENİ SÜRÜM VAR çıkarsa sadece bilgi ver, yükseltme.
   - Kit'in kurallarının benimkilerin yerine geçmesini açıkça istemedikçe
     `--claude-md replace` kullanma.
5. `CLAUDE.md` İNCELENMELİ çıkarsa kendi kurallarım var demektir. Benimle
   birlikte karşılaştırıp birleştir; onayım olmadan dosyamın üzerine yazma:
   - `~/.claude/CLAUDE.md` (benimki) ve `~/.claude/kit/CLAUDE.md` (kit'inki)
     dosyalarını oku. Kelimelere veya başlıklara göre değil, anlamına göre
     karşılaştır.
   - `~/.claude/kit/merged-base.md` varsa daha önce birleştirme yapmışım
     demektir; o dosya o birleştirmedeki kit kurallarını tutar. Benim
     dosyamda onunla eşleşen bir kural benden değil eski kit'ten gelir:
     yeni kit'in ifadesiyle güncelle (yeni kit kaldırdıysa çıkar) ve kit
     değişiklikleri altında listele. O konudaki kit kuralı değişmediyse
     önceki seçimlerimi koru. Bu dosya yoksa, sadece kit'in kendi
     güncellemesi olan farkları (komut adı değişikliği, eklenen notlar)
     çakışma değil kit değişikliği say.
   - Her farkı üç gruptan birine koy:
     - **Sadece kit'te olanlar:** yeni kurallar. Kısaca listele; eklenecekler.
     - **Sadece bende olanlar:** kendi kurallarım (örn. bir yedekleme
       düzeni). Kit'in bir kuralıyla çakışmıyorsa korunur ve sondaki
       `## Kendi Kurallarım` bölümüne taşınır.
     - **Çakışanlar:** aynı konuda farklı talimat. Numaralandır. Her biri
       için iki kuralı birer satırda göster, farkın pratikte ne anlama
       geldiğini tek sade cümleyle açıkla ve önerini söyle. Varsayılan
       olarak kit'in kuralını öner. Güvenlik, git güvenliği ve onay
       kurallarında ikisinden daha sıkı olanı öner (genelde kit'inkidir);
       benim daha sıkı bir kuralımın yerine daha gevşeğini asla önerme.
       Hiçbir korumayı zayıflatmayan kişisel bir tercihse (dil, paket
       yöneticisi, adlandırma) benimkini öner ve nedenini söyle.
   - Tüm çakışmaları tek seferde sor: "hepsi tamam" diyebilir ya da
     istisnaları söyleyebilirim ("3'te benimki kalsın").
   - Son halin değişiklik özetini (eklenen / korunan / değişen) göster ve
     onayımı bekle. Ertelemek istersem hiçbir şeyi değiştirme.
   - Onaydan sonra: mevcut `~/.claude/CLAUDE.md` dosyamı
     `~/.claude/kit-backups/<YYYY-MM-DD_HH-MM-SS>/CLAUDE.md` olarak yedekle,
     sonra birleştirilmiş dosyayı yaz: temel kit'in dosyası olsun
     (`Made By FALCREB` satırını koru), seçilen değişiklikler uygulansın ve
     `## Kendi Kurallarım` bölümü sona eklensin.
   - Kit'in kuralları değişmedikçe bir daha sorulmasın diye
     `python ~/.claude/scripts/install.py --mark-merged --lang tr` çalıştır.
6. Bir şey kurulduysa veya birleştirildiyse Claude Code'u yeniden
   başlatmamı hatırlat.

Sonunda kısa bir özet ver: neler zaten vardı, neler kuruldu, CLAUDE.md'me
ne oldu, neler başarısız oldu / benim yapmam gerekiyor. Uzun log dökme.
