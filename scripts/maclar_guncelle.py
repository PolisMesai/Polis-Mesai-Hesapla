# -*- coding: utf-8 -*-
"""KTFF fikstür sayfalarından maclar.json üretir.

Yalnızca Python standart kütüphanesi kullanılır.
- Ligler önce https://ktff.org/sezon-ligleri sayfasından bulunur;
  bulunamazsa aşağıdaki sabit liste kullanılır.
- Her ligin güncel hafta fikstürü çekilip ayrıştırılır.
- Bir lig çekilemezse maclar.json içindeki eski kaydı korunur.
- Hiçbir lig çekilemezse dosya değiştirilmeden çıkılır (hata verilmez).
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser

BASE = "https://ktff.org"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "maclar.json")
TR_TZ = timezone(timedelta(hours=3))

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Referer": "https://ktff.org/",
}

# Keşif çalışmazsa kullanılacak sabit lig listesi (ad, slug).
# Kupa/U21 adresleri KTFF'de değişirse keşif (sezon-ligleri) esas alınır;
# bu adresler 404 verirse eski kayıt korunur.
FALLBACK_LEAGUES = [
    ("AKSA Süper Lig", "aksa-super-lig-163"),
    ("AKSA 1.Lig", "aksa-1lig-164"),
    ("AKSA A2 Süper Lig", "aksa-a2-super-lig-165"),
    ("AKSA A2 1.Lig", "aksa-a2-1lig-166"),
    ("BTM 1.Lig Kırmızı Grup", "digiturk-kibris-btm-1lig-kirmizi-grup"),
    ("BTM 1.Lig Beyaz Grup", "digiturk-kibris-btm-1lig-beyaz-grup"),
    ("Digiturk Kıbrıs U17 Elit Lig", "u17-elit-lig-245"),
    ("Digiturk Kıbrıs U17 Bölgesel Lig 1.Grup", "u17-bolgesel-lig-1grup"),
    ("Digiturk Kıbrıs U17 Bölgesel Lig 2.Grup", "u17-bolgesel-lig-2grup"),
    ("Digiturk Kıbrıs U17 Bölgesel Lig 3.Grup", "u17-bolgesel-lig-3grup"),
    ("Digiturk Kıbrıs U17 Bölgesel Lig 4.Grup", "u17-bolgesel-lig-4grup"),
    ("Digiturk Kıbrıs U17 Bölgesel Lig 5.Grup", "digiturk-kibris-u17-bolgesel-lig-5grup"),
    ("Hitit Kıbrıs Kupası", "hitit-kibris-kupasi"),
    ("KTFF Süper Kupa", "ktff-super-kupa"),
    ("U21 Ligi", "u21-ligi"),
]

MONTHS = {"Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6,
          "Temmuz": 7, "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12}
DATE_RE = re.compile(r"(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(\d{4})")
TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
SCORE_RE = re.compile(r"^(\d{1,2})\s*-\s*(\d{1,2})$")
WEEK_RE = re.compile(r"(\d{1,2})\s*\.\s*Hafta")
ROUND_RE = re.compile(r"(\d{1,2}\s*\.\s*Tur|Çeyrek Final|Yarı Final|Final)", re.IGNORECASE)
MINUTE_RE = re.compile(r"^\d{1,3}('|\+)")


def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    return raw.decode("utf-8", errors="replace")


def fetch_retry(url):
    try:
        return fetch(url)
    except urllib.error.HTTPError as e:
        if e.code in (403, 429, 503):
            time.sleep(6)
            return fetch(url)
        raise


class TextCollector(HTMLParser):
    """Sayfadaki görünür metin parçalarını ve kulüp logolarını sırayla toplar."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.chunks = []
        self.chunk_href = []
        self.logos = []
        self.links = []          # (href, metin, son_baslik)
        self._skip = 0
        self._heading = ""
        self._in_heading = False
        self._heading_buf = []
        self._link = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        if tag in ("h1", "h2", "h3"):
            self._in_heading = True
            self._heading_buf = []
        if tag == "img":
            src = a.get("src") or ""
            if "/clubs/" in src:
                self.logos.append(src if src.startswith("http") else BASE + src)
        if tag == "a" and a.get("href"):
            self._link = [a["href"], []]

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        if tag in ("h1", "h2", "h3") and self._in_heading:
            self._in_heading = False
            text = " ".join(self._heading_buf).strip()
            if text:
                self._heading = text
        if tag == "a" and self._link:
            href, buf = self._link
            self.links.append((href, " ".join(buf).strip(), self._heading))
            self._link = None

    def handle_data(self, data):
        if self._skip:
            return
        text = " ".join(data.split())
        if not text:
            return
        self.chunks.append(text)
        self.chunk_href.append(self._link[0] if self._link else None)
        if self._in_heading:
            self._heading_buf.append(text)
        if self._link is not None:
            self._link[1].append(text)


def discover_leagues():
    html = fetch_retry(BASE + "/sezon-ligleri")
    parser = TextCollector()
    parser.feed(html)
    leagues = []
    seen = set()
    for href, text, heading in parser.links:
        m = re.search(r"/ligler/([^/]+)/fikstur", href)
        if not m:
            continue
        slug = m.group(1)
        if slug in seen:
            continue
        seen.add(slug)
        name = heading or slug
        leagues.append((name, slug))
    return leagues


def parse_fixture(html):
    parser = TextCollector()
    parser.feed(html)
    chunks = parser.chunks
    week = None
    wm = WEEK_RE.search(" ".join(chunks[:40]))
    if wm:
        week = int(wm.group(1))
    matches = []
    current_date = ""
    current_round = ""
    i = 0
    n = len(chunks)
    while i < n:
        c = chunks[i]
        dm = DATE_RE.search(c)
        if dm and len(c) < 40:
            current_date = "%04d-%02d-%02d" % (int(dm.group(3)), MONTHS[dm.group(2)], int(dm.group(1)))
            i += 1
            continue
        rm = ROUND_RE.search(c)
        if rm and len(c) < 40 and not TIME_RE.match(c):
            current_round = rm.group(1)
        tm = TIME_RE.match(c)
        if tm and i >= 1:
            # Ev sahibi: saatten önceki parça (yinelenmişse tek sayılır)
            home = chunks[i - 1]
            if DATE_RE.search(home) or home.lower() in ("vs",) or SCORE_RE.match(home):
                i += 1
                continue
            j = i + 1
            score_ev = score_dep = None
            live = False
            note = current_round
            if j < n and chunks[j].lower() == "vs":
                j += 1
            elif j < n and SCORE_RE.match(chunks[j]):
                sm = SCORE_RE.match(chunks[j])
                score_ev, score_dep = int(sm.group(1)), int(sm.group(2))
                j += 1
            else:
                i += 1
                continue
            if j >= n:
                break
            away = chunks[j]
            j += 1
            if j < n and chunks[j] == away:
                j += 1
            venue = ""
            if j < n:
                nxt = chunks[j]
                if not TIME_RE.match(nxt) and not DATE_RE.search(nxt) and "bay geçen" not in nxt.lower():
                    venue = nxt
                    j += 1
            # Canlı/sonuç işaretleri maç çevresinde aranır
            window = " ".join(chunks[max(0, i - 2):j + 2])
            if "CANLI" in window or any(MINUTE_RE.match(x) for x in chunks[i:j + 2]):
                live = True
            if "HÜKMEN" in window:
                note = (note + " · Hükmen").strip(" ·")
            if score_ev is not None and not live:
                durum = "oynandi"
            elif live:
                durum = "canli"
            else:
                durum = "oynanacak"
            href = parser.chunk_href[i] if i < len(parser.chunk_href) else None
            match = {
                "tarih": current_date,
                "saat": "%02d:%02d" % (int(tm.group(1)), int(tm.group(2))),
                "ev": home,
                "dep": away,
                "saha": venue,
                "skorEv": score_ev,
                "skorDep": score_dep,
                "durum": durum,
                "_href": href if href and "/maclar/" in href else None,
            }
            if note:
                match["not"] = note
            matches.append(match)
            i = j
            continue
        i += 1
    # Logolar: maç sayısının iki katıysa sırayla eşleştir
    logos = parser.logos
    if matches and len(logos) >= 2 * len(matches):
        for k, match in enumerate(matches):
            match["evLogo"] = logos[2 * k]
            match["depLogo"] = logos[2 * k + 1]
    return week, matches


MIN_RE = re.compile(r"^(\d{1,3})(\+\d{1,2})?'$")
PEN_RE = re.compile(r"^\d+\.\s*P$")
SCORE_SUFFIX_RE = re.compile(r"\s*\(\d+-\d+\)\s*$")


def tr_title(name):
    out = []
    for w in name.split(" "):
        if not w:
            continue
        if any(ch in w for ch in "ÇĞİÖŞÜçğışöü"):
            first = w[0].replace("I", "ı").replace("İ", "i").lower()
            first = {"i": "İ", "ı": "I"}.get(first, first.upper())
            rest = w[1:].replace("I", "ı").replace("İ", "i").lower()
            out.append(first + rest)
        else:
            out.append(w[:1].upper() + w[1:].lower())
    return " ".join(out)


def parse_events(html):
    """Maç detay sayfasından olay akışını çıkarır:
    gol (dakika + oyuncu), sarı/kırmızı kart, oyuncu değişikliği,
    penaltı atışları."""
    parser = TextCollector()
    parser.feed(html)
    chunks = parser.chunks
    events = []
    last_min = None
    prev_text = ""
    i = 0
    while i < len(chunks):
        c = chunks[i]
        m = MIN_RE.match(c)
        if m:
            last_min = m.group(1) + (m.group(2) or "")
            i += 1
            continue
        is_pen = bool(PEN_RE.match(c))
        if is_pen:
            last_min = "Penaltı"
            i += 1
            continue
        if c.startswith("/ ") and prev_text:
            # <a>AD</a> / Takım yapısı: ad önceki parçada
            oyuncu, takim = prev_text, c[2:]
        elif " / " in c and 5 <= len(c) <= 120:
            oyuncu, takim = c.split(" / ", 1)
        else:
            if not MIN_RE.match(c) and c not in ("Sarı kart", "Kırmızı kart",
                                                 "Oyuncu değişikliği", "Penaltı", "Kaçırdı"):
                prev_text = c
            i += 1
            continue
        has_score = bool(SCORE_SUFFIX_RE.search(takim))
        takim = SCORE_SUFFIX_RE.sub("", takim).strip()
        oyuncu = oyuncu.strip()
        if not oyuncu or not takim or len(takim) > 60:
            i += 1
            continue
        # sonraki parçalarda ikinci oyuncu / tür anahtarları
        tur = None
        ikinci = None
        kacti = False
        pen_kw = False
        j = i + 1
        consumed = i + 1
        while j < min(i + 6, len(chunks)):
            n = chunks[j]
            if MIN_RE.match(n) or PEN_RE.match(n):
                break
            if "Kırmızı kart" in n:
                tur = "kirmizi"
                consumed = j + 1
                break
            elif "Sarı kart" in n:
                tur = "sari"
                consumed = j + 1
                break
            elif "Oyuncu değişikliği" in n:
                tur = "degisiklik"
                consumed = j + 1
                break
            elif "Kaçırdı" in n:
                kacti = True
                consumed = j + 1
            elif n == "Penaltı":
                pen_kw = True
                consumed = j + 1
            elif n.startswith("/ ") and ikinci is None and tur is None and j > i + 1:
                ikinci = chunks[j - 1].strip()
                if SCORE_SUFFIX_RE.search(n):
                    has_score = True
                consumed = j + 1
            elif " / " in n and ikinci is None and tur is None:
                ikinci = n.split(" / ", 1)[0].strip()
                if SCORE_SUFFIX_RE.search(n):
                    has_score = True
                consumed = j + 1
            j += 1
        if tur is None and ikinci:
            tur = "degisiklik"
        dk = last_min
        if dk is None:
            # dakika olaydan sonra geliyorsa ileriye bak
            for k in range(i + 1, min(i + 4, len(chunks))):
                mm = MIN_RE.match(chunks[k])
                if mm:
                    dk = mm.group(1) + (mm.group(2) or "")
                    break
        if dk == "Penaltı" or is_pen:
            tur = "penalti"
            oyuncu = tr_title(oyuncu) + (" (Kaçırdı)" if kacti else " (Gol)")
        elif tur is None:
            if has_score:
                tur = "gol"
                oyuncu = tr_title(oyuncu) + (" (Penaltı)" if pen_kw else "")
            else:
                i += 1
                continue
        elif tur == "degisiklik":
            oyuncu = tr_title(oyuncu) + (" → " + tr_title(ikinci) if ikinci else "")
        else:
            oyuncu = tr_title(oyuncu)
        if dk is None:
            dk = ""
        events.append({"dk": dk, "tur": tur, "oyuncu": oyuncu, "takim": takim})
        i = consumed

    def dk_num(e):
        if e["dk"] == "Penaltı":
            return 999
        m2 = re.match(r"(\d+)(?:\+(\d+))?", e["dk"] or "")
        if not m2:
            return 500
        return int(m2.group(1)) * 10 + int(m2.group(2) or 0)

    events.sort(key=dk_num)
    return events[:80]


def load_old():
    try:
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)
        return {l.get("slug"): l for l in data.get("ligler", [])}
    except Exception:
        return {}


def main():
    old = load_old()
    try:
        leagues = discover_leagues()
        if len(leagues) < 4:
            raise ValueError("keşif yetersiz")
        print("Keşfedilen lig:", len(leagues))
    except Exception as e:
        print("Lig keşfi başarısız (%s); sabit liste kullanılıyor." % e)
        leagues = list(FALLBACK_LEAGUES)
    # Sabit listedeki ek ligler (kupalar/U21) keşifte yoksa denensin
    known = {slug for _, slug in leagues}
    for name, slug in FALLBACK_LEAGUES:
        if slug not in known:
            leagues.append((name, slug))

    result = []
    fetched = 0
    for name, slug in leagues:
        url = "%s/ligler/%s/fikstur" % (BASE, slug)
        try:
            html = fetch_retry(url)
            week, matches = parse_fixture(html)
        except Exception as e:
            print("Çekilemedi: %s (%s)" % (name, e))
            matches = []
            week = None
        if matches:
            fetched += 1
            # Oynanmış/devam eden maçların detayından olayları çek
            old_events = {}
            if slug in old:
                for om in old[slug].get("maclar", []):
                    if om.get("olaylar"):
                        old_events[(om.get("tarih"), om.get("ev"), om.get("dep"))] = om["olaylar"]
            detail_count = 0
            for match in matches:
                href = match.pop("_href", None)
                played = match.get("skorEv") is not None or match.get("durum") == "canli"
                if played and href and detail_count < 40:
                    try:
                        durl = href if href.startswith("http") else BASE + href
                        dhtml = fetch_retry(durl)
                        evs = parse_events(dhtml)
                        if evs:
                            match["olaylar"] = evs
                        detail_count += 1
                        time.sleep(1)
                    except Exception as e:
                        print("Detay çekilemedi: %s - %s (%s)" % (match.get("ev"), match.get("dep"), e))
                if "olaylar" not in match:
                    key = (match.get("tarih"), match.get("ev"), match.get("dep"))
                    if key in old_events:
                        match["olaylar"] = old_events[key]
            result.append({"ad": name, "slug": slug, "hafta": week, "maclar": matches})
            print("OK: %s — %d maç" % (name, len(matches)))
        elif slug in old:
            result.append(old[slug])
            print("Eski kayıt korundu: %s" % name)
        time.sleep(2)

    if fetched == 0:
        print("Hiçbir lig çekilemedi; maclar.json değiştirilmedi.")
        return 0
    data = {
        "guncelleme": datetime.now(TR_TZ).isoformat(timespec="seconds"),
        "kaynak": "KTFF (ktff.org)",
        "ligler": result,
    }
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    total = sum(len(l["maclar"]) for l in result)
    print("maclar.json güncellendi: %d lig, %d maç" % (len(result), total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
