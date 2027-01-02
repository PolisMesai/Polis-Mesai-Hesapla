#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gemi seyir bilgilerini VesselFinder'dan çekip gemiler.json yazar.

Düzen (Caner: "Engellenmeyelim"):
- Saatte bir GitHub iş akışıyla çalışır; 7 gemi tek tek,
  aralarında 1,2 sn bekleyerek çekilir.
- Engel (403/429/CAPTCHA) çıkarsa çekim durur; ısrar
  edilmez, IP değiştirilmez, aşmaya çalışılmaz.
- Başarısız çalışmada eski gemiler.json ezilmez
  (bayat kopya koruması): engelde ya da hiç gemi
  alınamazsa dosyaya dokunulmaz.
- Ayrıştırma, Cloudflare Worker'daki vesselFinderAyristir
  ile aynı alanları üretir; uygulama iki kaynağı da
  aynı biçimde okur.

Cloudflare Worker, VesselFinder'a ulaşamadığı için
(zaman aşımı) esas kaynak bu betiktir; Worker /gemi
uygulamada yalnızca yedek olarak kalır.

MarineTraffic yedeği (Worker'daki mantık): VesselFinder
konumu 24 saatten bayat ve mtId'si bilinen gemide, bir
çalışmada en çok 2 gemi için MarineTraffic'e bakılır.
Limanda bağlı (bagli) gemiye bakılmaz (Caner: "gemi
herhangi bir limanda bekliyorsa hareket etmezse ona
bakmayız"); yalnızca seyirde görünen ya da durumu
bilinmeyen bayat gemiye bakılır.
Sayfada bağlı (moored) ve liman bulunursa durum bağlı
sayılır; engel çıkarsa durulur, aşılmaya çalışılmaz,
eski kayıt korunur. (Erk Akdeniz ve Via Mare VesselFinder'da
bayat "seyirde" görünürken MarineTraffic'te Taşucu'nda
bağlıydı; Caner'in düzeltmesiyle eklendi.)

Elle doğrulanmış durum (Caner, 2027-01-01): Erk Akdeniz
ve Via Mare VesselFinder'da güncel değil "seyirde"
görünürken gerçekte Taşucu'nda bağlıydı (MarineTraffic'ten
elle doğrulandı). VesselFinder konumu doğrulamadan eskiyse
bağlı/Taşucu gösterilir; daha yeni konum gelirse normal
akış geçerlidir (gemi hareket ederse kendiliğinden
güncellenir). Genel kural: konumu 24 saatten eski ve varış
saati geçmiş gemi "seyirde" gösterilmez; durumu
bilinmiyor, son bilinen durum işaretlenir.
"""
import html as html_mod
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

GEMILER = [
    {"ad": "DEEP KARPAZ", "imo": "8302791", "mmsi": "271055001"},
    {"ad": "ERK AKDENIZ", "imo": "9007879", "mmsi": "271054648", "mtId": "374179"},
    {"ad": "SAMPIYON MELEKLER", "imo": "8401145", "mmsi": "271055044"},
    {"ad": "KIBRIS YILDIZI III", "imo": "", "mmsi": "271055033"},
    {"ad": "MARIN", "imo": "8912376", "mmsi": "271055037"},
    {"ad": "VIA MARE", "imo": "7411258", "mmsi": "271055018", "mtId": "764307"},
    {"ad": "VIA FAMA", "imo": "7802756", "mmsi": "613517801"},
    {"ad": "MERT L", "imo": "8818300", "mmsi": "613992601"},
]

BASLIKLAR = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

AYLAR_EN = {"Jan": 0, "Feb": 1, "Mar": 2, "Apr": 3, "May": 4, "Jun": 5,
            "Jul": 6, "Aug": 7, "Sep": 8, "Oct": 9, "Nov": 10, "Dec": 11}

# Elle doğrulanmış bağlı durumu: mmsi -> (liman, doğrulama ms UTC)
# 2027-01-01 07:15 UTC (09:15 KKTC) MarineTraffic'ten elle bakıldı.
ELLE_DOGRULANAN = {
    "271054648": ("Tasucu", 1798787700000),  # ERK AKDENIZ
    "271055018": ("Tasucu", 1798787700000),  # VIA MARE
}

ZAMAN_ASIMI_SN = 15
ARALIK_SN = 1.2


def metin_temizle(sayfa):
    s = re.sub(r"<script[\s\S]*?</script>", " ", sayfa or "", flags=re.I)
    s = re.sub(r"<style[\s\S]*?</style>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html_mod.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def tarih_coz(metin, simdi_ms):
    """'Dec 31, 13:04' (UTC) -> ms; yıl, bugüne en yakın yıl."""
    m = re.search(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{1,2}):(\d{2})", metin or "")
    if not m or m.group(1) not in AYLAR_EN:
        return None
    ay, gun, saat, dakika = AYLAR_EN[m.group(1)], int(m.group(2)), int(m.group(3)), int(m.group(4))
    yil = datetime.fromtimestamp(simdi_ms / 1000, timezone.utc).year

    def kur(y):
        return int(datetime(y, ay + 1, gun, saat, dakika,
                            tzinfo=timezone.utc).timestamp() * 1000)

    t = kur(yil)
    if t - simdi_ms > 180 * 86400000:
        t = kur(yil - 1)
    if simdi_ms - t > 300 * 86400000:
        t = kur(yil + 1)
    return t


def tablo_degeri(sayfa, etiket):
    desen = (r'<td class="n3">' + re.escape(etiket) +
             r'</td>\s*<td class="v3[^"]*"[^>]*>([\s\S]*?)</td>')
    m = re.search(desen, sayfa or "")
    return metin_temizle(m.group(1)) if m else ""


def vessel_finder_ayristir(sayfa, gemi, simdi_ms):
    sonuc = {"ad": gemi["ad"], "imo": gemi["imo"], "mmsi": gemi["mmsi"],
             "durum": "bilinmiyor", "kaynak": "VesselFinder"}
    if not sayfa or len(sayfa) < 5000:
        sonuc["hata"] = "sayfa boş"
        return sonuc
    if re.search(r"captcha|are you a robot|verify you are human", sayfa, re.I):
        sonuc["hata"] = "engel"
        return sonuc
    metin = metin_temizle(sayfa)
    # Hedef + ATA/ETA
    m = re.search(r"Destination\s+(.+?)\s+(ATA|ETA):\s*"
                  r"([A-Z][a-z]{2} \d{1,2}, \d{1,2}:\d{2})", metin)
    if m:
        sonuc["hedef"] = m.group(1).strip()
        sonuc["ata" if m.group(2) == "ATA" else "eta"] = tarih_coz(m.group(3), simdi_ms)
    elif "Destination not available" in metin:
        sonuc["hedef"] = ""
    m = re.search(r"Last Port\s+(.+?)\s+ATD:\s*"
                  r"([A-Z][a-z]{2} \d{1,2}, \d{1,2}:\d{2})", metin)
    if m:
        sonuc["sonLiman"] = m.group(1).strip()
        sonuc["atd"] = tarih_coz(m.group(2), simdi_ms)
    else:
        m = re.search(r"Last Port\s+(.+?)\s+ATA:\s*"
                      r"([A-Z][a-z]{2} \d{1,2}, \d{1,2}:\d{2})", metin)
        if m:
            sonuc["sonLiman"] = m.group(1).strip()
            if not sonuc.get("ata"):
                sonuc["ata"] = tarih_coz(m.group(2), simdi_ms)
    # Konum zamanı (data-title içinde tam tarih UTC)
    m = re.search(r'data-title="([A-Z][a-z]{2} \d{1,2}, \d{4} \d{1,2}:\d{2} UTC)"', sayfa)
    if m:
        p = re.search(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4}) (\d{1,2}):(\d{2})", m.group(1))
        if p:
            sonuc["konumZaman"] = int(datetime(
                int(p.group(3)), AYLAR_EN[p.group(1)] + 1, int(p.group(2)),
                int(p.group(4)), int(p.group(5)),
                tzinfo=timezone.utc).timestamp() * 1000)
    # Gömülü djson: hız, rota, yaklaşık konum
    m = re.search(r"id=\"djson\" data-json='([^']*)'", sayfa)
    if m:
        try:
            d = json.loads(m.group(1))
            for anahtar, alan in (("ship_sog", "hiz"), ("ship_cog", "rota"),
                                  ("ship_lat", "lat"), ("ship_lon", "lon")):
                if isinstance(d.get(anahtar), (int, float)):
                    sonuc[alan] = d[anahtar]
        except (ValueError, TypeError):
            pass
    nav = tablo_degeri(sayfa, "Navigation Status")
    su = re.search(r"([\d.]+)\s*m", tablo_degeri(sayfa, "Current draught"))
    if su:
        sonuc["suCekimi"] = float(su.group(1))
    for etiket, alan in (("Callsign", "cagri"), ("AIS Type", "tip"),
                         ("AIS Flag", "bayrak"), ("Length / Beam", "boyEn")):
        deger = tablo_degeri(sayfa, etiket)
        if deger:
            sonuc[alan] = deger
    m = re.search(r"Ship Type\s+(.+?)\s+Flag\s", metin)
    if m and len(m.group(1)) < 60:
        sonuc["tip"] = m.group(1).strip()
    m = re.search(r"Year of Build\s+(\d{4})", metin)
    if m:
        sonuc["yapimYili"] = m.group(1)
    m = re.search(r"Gross Tonnage\s+([\d,]+)", metin)
    if m:
        sonuc["grosTonaj"] = m.group(1)
    # Durum
    if re.search(r"moored", nav, re.I) or sonuc.get("ata"):
        sonuc["durum"] = "bagli"
        sonuc["liman"] = sonuc.get("hedef") or sonuc.get("sonLiman") or ""
        if not isinstance(sonuc.get("hiz"), (int, float)):
            sonuc["hiz"] = 0
    elif (re.search(r"under way|underway", nav, re.I)
          or (isinstance(sonuc.get("hiz"), (int, float)) and sonuc["hiz"] > 0.5)
          or sonuc.get("eta")):
        sonuc["durum"] = "seyirde"
    # None değerleri yazma (Worker'daki JSON ile aynı)
    return {k: v for k, v in sonuc.items() if v is not None}


def sayfa_cek(adres):
    istek = urllib.request.Request(adres, headers=BASLIKLAR)
    with urllib.request.urlopen(istek, timeout=ZAMAN_ASIMI_SN) as yanit:
        return yanit.status, yanit.read().decode("utf-8", "replace")


def kibrisa_seyirde(g):
    """Hedefi Kıbrıs limanı olan ve seyirde görünen gemi."""
    hedef = (g.get("hedef") or "").lower()
    return (g.get("durum") == "seyirde"
            and re.search(r"famagusta|gazima|cymfg|cyfmg|kyrenia|girne",
                          hedef) is not None)


def marine_traffic_yedegi(gemiler, simdi_ms):
    """Bayat konumda MarineTraffic yedeği (Worker'daki mantık).

    Yalnızca konumu 24 saatten bayat ve mtId'si bilinen
    gemide, bir çalışmada en çok 2 gemi, aralıklı bakılır.
    Limanda bağlı (bagli) gemiye bakılmaz (Caner: "gemi
    herhangi bir limanda bekliyorsa hareket etmezse ona
    bakmayız"); yalnızca seyirde görünen ya da durumu
    bilinmeyen bayat gemiye bakılır.
    Kıbrıs'a seyirde görünen bayat gemiler önce denenir
    (Caner: "Kıbrısa seyir halinde olanlara öncelik ver");
    sonra diğer bayat gemiler. Bağlı (moored) ve liman
    bulunursa durum bağlı yapılır. Engel çıkarsa durulur;
    kayıt olduğu gibi korunur.
    """
    sirali = sorted(gemiler,
                    key=lambda g: 0 if kibrisa_seyirde(g) else 1)
    denenen = 0
    for g in sirali:
        if denenen >= 2:
            break
        tanim = next((x for x in GEMILER if x["mmsi"] == g["mmsi"]), None)
        bayat = (not g.get("konumZaman")
                 or simdi_ms - g["konumZaman"] > 24 * 3600000)
        if not tanim or not tanim.get("mtId") or not bayat:
            continue
        if g.get("durum") == "bagli":
            continue  # limanda bekleyen gemiye bakılmaz (Caner)
        denenen += 1
        time.sleep(2)  # tek tek, aralıklı
        adres = ("https://www.marinetraffic.com/en/ais/details/ships/shipid:"
                 + tanim["mtId"] + "/mmsi:" + tanim["mmsi"]
                 + "/imo:" + tanim["imo"])
        try:
            durum_kodu, sayfa = sayfa_cek(adres)
        except urllib.error.HTTPError as e:
            durum_kodu, sayfa = e.code, ""
        except Exception:
            g["mtDurum"] = "MarineTraffic'e ulaşılamadı"
            continue
        if durum_kodu in (403, 429):
            g["mtDurum"] = "MarineTraffic engel verdi; aşılmaya çalışılmadı"
            break  # engelde dur: ısrar yok, kayıt korunur
        metin = metin_temizle(sayfa)
        if re.search(r"moored", metin, re.I):
            liman = re.search(r"(Tasucu|Mersin|Famagusta|Kyrenia)",
                              metin, re.I)
            if liman:
                g["durum"] = "bagli"
                g["kaynak"] = "MarineTraffic"
                g["liman"] = liman.group(1)
                g["hedef"] = liman.group(1)
                g["hiz"] = 0
                g["konumZaman"] = simdi_ms
                g.pop("eta", None)


def durum_duzeltmeleri(gemiler, simdi_ms):
    """Elle doğrulanmış durum + eski seyir kuralı (Caner)."""
    for g in gemiler:
        if g.get("hata"):
            continue
        dogrulama = ELLE_DOGRULANAN.get(g.get("mmsi"))
        if dogrulama and g.get("konumZaman") and g["konumZaman"] < dogrulama[1]:
            g["durum"] = "bagli"
            g["liman"] = dogrulama[0]
            g["hedef"] = dogrulama[0]
            g["hiz"] = 0
            g["kaynak"] = "MarineTraffic (elle doğrulandı)"
            g["konumZaman"] = dogrulama[1]
            g.pop("eta", None)
        # Genel kural: konumu 24 saatten eski ve varış saati
        # geçmiş gemi "seyirde" gösterilmez.
        if (g.get("durum") == "seyirde" and g.get("konumZaman")
                and simdi_ms - g["konumZaman"] > 24 * 3600000
                and g.get("eta") and g["eta"] < simdi_ms):
            g["sonBilinenDurum"] = "seyirde"
            g["durum"] = "bilinmiyor"
            g.pop("hiz", None)


def gemileri_cek(simdi_ms):
    gemiler = []
    engel = False
    for i, gemi in enumerate(GEMILER):
        if i > 0:
            time.sleep(ARALIK_SN)  # tek tek, aralıklı
        adres = ("https://www.vesselfinder.com/vessels/details/"
                 + (gemi["imo"] or gemi["mmsi"]))
        try:
            durum_kodu, sayfa = sayfa_cek(adres)
        except urllib.error.HTTPError as e:
            durum_kodu, sayfa = e.code, ""
        except Exception:
            gemiler.append({"ad": gemi["ad"], "imo": gemi["imo"],
                            "mmsi": gemi["mmsi"], "durum": "bilinmiyor",
                            "kaynak": "VesselFinder", "hata": "ulaşılamadı"})
            continue
        if durum_kodu in (403, 429):
            engel = True
            gemiler.append({"ad": gemi["ad"], "imo": gemi["imo"],
                            "mmsi": gemi["mmsi"], "durum": "bilinmiyor",
                            "kaynak": "VesselFinder",
                            "hata": "engel %d" % durum_kodu})
            break  # engelde dur: kalan gemiler için ısrar yok
        ayristirilan = vessel_finder_ayristir(sayfa, gemi, simdi_ms)
        gemiler.append(ayristirilan)
        if ayristirilan.get("hata") == "engel":
            engel = True
            break
    durum_duzeltmeleri(gemiler, simdi_ms)
    if not engel:
        marine_traffic_yedegi(gemiler, simdi_ms)
        durum_duzeltmeleri(gemiler, simdi_ms)
    return gemiler, engel


def eski_veri_oku(yol):
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
        if isinstance(veri, dict) and isinstance(veri.get("gemiler"), list):
            return veri
    except Exception:
        pass
    return None


def main():
    kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cikti = os.environ.get("GEMILER_CIKTI") or os.path.join(kok, "gemiler.json")
    if len(sys.argv) > 1:
        cikti = sys.argv[1]
    simdi_ms = int(time.time() * 1000)
    gemiler, engel = gemileri_cek(simdi_ms)
    basarili = [g for g in gemiler if not g.get("hata")]
    print("Çekilen: %d/%d başarılı, engel: %s"
          % (len(basarili), len(GEMILER), "evet" if engel else "hayır"))
    for g in gemiler:
        print(" - %s: %s %s %s" % (
            g["ad"], g.get("durum", "?"),
            g.get("liman") or g.get("hedef") or "",
            ("hata=" + g["hata"]) if g.get("hata") else ""))

    # Bayat kopya koruması: engelde ya da hiç gemi
    # alınamazsa eski gemiler.json ezilmez.
    if engel or not basarili:
        print("Eski gemiler.json korundu (engel/başarısız); dosya yazılmadı.")
        return 0

    # Kısmi başarıda alınamayan geminin eski kaydı korunur.
    eski = eski_veri_oku(cikti)
    durum_notu = ""
    if len(basarili) < len(GEMILER):
        eski_harita = {g.get("mmsi"): g for g in (eski or {}).get("gemiler", [])}
        birlesik = []
        for tanim in GEMILER:
            yeni = next((g for g in gemiler if g["mmsi"] == tanim["mmsi"]), None)
            if yeni and not yeni.get("hata"):
                birlesik.append(yeni)
            elif tanim["mmsi"] in eski_harita:
                birlesik.append(eski_harita[tanim["mmsi"]])
            elif yeni:
                birlesik.append(yeni)
        gemiler = birlesik
        durum_duzeltmeleri(gemiler, simdi_ms)
        durum_notu = ("Bazı gemilerin güncel bilgisi alınamadı; "
                      "son bilinen bilgi gösteriliyor.")

    veri = {"guncelleme": simdi_ms, "gemiler": gemiler,
            "durumNotu": durum_notu, "hata": ""}
    gecici = cikti + ".tmp"
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    os.replace(gecici, cikti)
    print("Yazıldı: %s (%d bayt)" % (cikti, os.path.getsize(cikti)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
