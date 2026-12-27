# -*- coding: utf-8 -*-
"""KTFF fikstür sayfalarından maclar.json üretir.

Radyo Futbol ikinci kaynak (v43 skor, v44 dakika):
KTFF birincil kaynaktır; Radyo Futbol
(radyofutbol.net/canli-skor) yalnızca KTFF'de eksik
olanı doldurur: skor yoksa RF skoru yazılır, KTFF
durumu canlı/skorsuz ama RF "bitti" ise maç oynandı
olur. Skor çelişirse KTFF kazanır ve çelişki günlüğe
yazılır. Gol/kart dakikaları da aynı kuralla dolar
(v44): KTFF olayları yoksa ya da gol sayısı skoru
karşılamıyorsa ve RF olayları karşılıyorsa RF
olayları alınır; iki kaynak da doluysa KTFF kalır,
çelişki günlüğe yazılır. RF gol sayısı skoru aşıyorsa
RF olayları alınmaz. RF'den alınan olaylar "_rf"
işareti taşır; böylece sonraki çalışmalarda KTFF
detayı yine çekilir ve KTFF dakikaları gelince RF
olaylarının yerini alır. RF çekimi başarısız olursa
çalışma düşmez, KTFF verisiyle devam edilir.

KTFF fikstürü/puanı alınamazsa Radyo Futbol yedeği
devreye girer (Caner, 2026-12-27): fikstür sayfasının
veri ucundan güncel sezonun lig/kupa maçları, haftalık
hakem/maç programı haberlerinden saha bilgisi, puan
tablosu sayfasından eksik lig tabloları ve gol
krallığı sayfasından Süper Lig/1.Lig sıralaması alınır.
KTFF'den bu çalışmada gelen kayıt her zaman birincildir;
RF yalnızca eksik maçı/alanı doldurur, KTFF saatini,
sahasını, skorunu veya puan tablosunu ezmez.

Haber siteleri de birlikte çalışır (Caner, 2026-12-27:
"Hepsini birden yapalım"): Tribün Kıbrıs + Nmedya Kıbrıs
program/saha/toplu sonuç/puan durumu, CYSPORT + Ada
Sporu golcü/gol dakikası doldurur. Her kaynak ayrı
çalışır; biri engellenirse diğerleri devam eder. Haber
golleri taraf taraf skoru birebir karşılamazsa alınmaz.

Bitmiş maç durumu (v42): KTFF kartında bitmiş maç
"saat + skor" biçiminde durur, canlı maçta saatin yerinde
dakika/durum yazısı olur. Son durum finalize_status ile
belirlenir: canlı işaretli maç 210 dakikaya kadar canlı,
canlı işaretsiz skorlu maç 100 dakikadan sonra oynandı,
skorsuz başlamış maç 150 dakikadan sonra oynandı sayılır.
Eski kural bitmiş kartı da 150 dakika dolana kadar canlı
gösteriyordu (14.30 U17 maçları 17.00 güncellemesinde
skorlu ama canlı görünüyordu).

Takım armaları depoya indirilir (v41): KTFF resim
adresleri telefonda doğrudan açılmadığı (403) için her
takımın arması armalar/ klasörüne indirilir ve
maclar.json yerel yolu taşır. Takım->arma eşlemesi tüm
liglerden ve puan tablolarından doldurulur; U17 gibi
arma adresi çekilemeyen liglerdeki takımlar, büyükler
liglerindeki maçlarından eşlenir.

Puan durumları da çekilir (v40): her ligin puan durumu
sayfası ayrıştırılır ve maclar.json'a "puanlar" alanıyla
yazılır; çekilemeyen ligin eski tablosu korunur. Puan
sayfası da 403 verebildiği için fikstürdeki nazik yol
yetmezse detaylardaki kanal zinciri kullanılır.
Fikstür çekimi Python standart kütüphanesiyle yapılır;
detay (dakika) çekiminde kanal zinciri kullanılır (v37):
urllib, curl_cffi (Chrome parmak izi + gezinme başlıkları),
aktarım (Caner'in Cloudflare Worker'ı, ayarlıysa),
r.jina.ai okuyucu, allorigins, codetabs,
corsproxy.io ve son çare Playwright tarayıcı. KTFF detay
sayfaları GitHub ortamından doğrudan isteğe 403 verebildiği
için aracı kanallar denenir; ilk olay veren ve gol
dakikaları skoru karşılayan kanalda durulur.
- Ligler önce https://ktff.org/sezon-ligleri sayfasından bulunur;
  bulunamazsa aşağıdaki sabit liste kullanılır.
- Her ligin güncel hafta fikstürü çekilip ayrıştırılır.
Erteleme maçları (v217): güncel hafta ±1 taraması, eski
haftaya ait olup tarihi ileri alınmış maçları kaçırıyordu
(örn. 12. hafta maçı 15. hafta aralığında oynanırsa listede
yoktu). Bu yüzden her çalışmada ayrıca eski haftalar
taranır: bir önceki haftanın bir öncesi (hafta-2) her zaman,
daha eski haftalardan ikisi dönüşümlü (5 dakikalık çalışma
dilimlerine göre döner; bütün eski haftalar en geç yaklaşık
bir saat içinde taranmış olur). Eski hafta sayfasında tarihi
bugün/ileri (son 2 gün dahil) olan maç erteleme sayılır,
"erteleme": true işaretiyle listeye eklenir; oynanmış eski
maçlar eklenmez. Bir kez bulunan erteleme maçı, tarihi
geçene kadar eski maclar.json kaydından taşınır; dönüşüm
sırası o hafta gelmese bile maç listeden düşmez. Ayrıca
KTFF haber listesindeki son 21 günün "erteleme" başlıklı
maç programı haberleri okunur; program satırları
(lig - tarih - saat başlığı + "Saha: Ev - Deplasman")
ayrıştırılabilirse maç fikstür güncellenmeden de listeye
girer. Haber biçimi değişirse ayrıştırma sessizce atlanır,
eski hafta taraması yine de maçı yakalar. Sebep KTFF
haberinde yazmıyorsa haber sitelerine de bakılır (v220:
Radyo Futbol, Tribün Kıbrıs, Nmedya Kıbrıs; herkese açık
arama ucu, hesap/anahtar yok, çalışmada en fazla 3 maç).
- Bir lig çekilemezse maclar.json içindeki eski kaydı korunur.
- Hiçbir lig çekilemezse dosya değiştirilmeden çıkılır (hata verilmez).

KTFF hazırda durur ve birincildir (Caner, 2026-12-27):
günde bir kez sınırı konulmadı ("Yapma"); her çalışmada
önce KTFF denenir, engel kalkarsa kendiliğinden birincil
kaynak olarak kullanılır. KTFF'den gelmeyen lig/maç/alan
Radyo Futbol yedeğinden ve eski kayıttan doldurulur.
Hızlı iş (rf_hizli.py) yalnızca Radyo Futbol'a gider.
"""
import copy
import gzip
import html as html_lib
import http.cookiejar
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover - eski Python yedeği
    ZoneInfo = None

BASE = "https://ktff.org"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "maclar.json")
# Takım armalarının indirildiği klasör (depo kökünde armalar/).
ARMA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "armalar")
# KTFF maç saatleri KKTC yerel saatidir; bütün "şimdi" ve durum
# hesapları Asia/Famagusta saat dilimiyle yapılır (yaz saati
# geçişlerini zoneinfo doğru ele alır; Caner, 2026-12-19).
KKTC_TZ = ZoneInfo("Asia/Famagusta") if ZoneInfo is not None else timezone(timedelta(hours=2))

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip",
    "Referer": "https://ktff.org/",
    "sec-ch-ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "same-origin",
    "sec-fetch-user": "?1",
    "Upgrade-Insecure-Requests": "1",
}

# Oturum: fikstür isteklerinden gelen çerezler saklanır ve
# detay isteklerinde aynen gönderilir; KTFF/Cloudflare
# çerezsiz detay isteğini reddedebilir (v32).
_cookie_jar = http.cookiejar.CookieJar()
_opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(_cookie_jar))
_opener_lock = threading.Lock()

# Keşif çalışmazsa kullanılacak sabit lig listesi (ad, slug).
# Kupalar KTFF'de /ligler/ altında değil /kupalar/ altındadır
# (örn. /kupalar/ktff-super-kupa/fikstur); lig adresinden
# çekilirse 404 verir ve skor hiç gelemez (2026-12-26).
# Keşifte /kupalar/ bağlantısı görülen sluglar da bu kümeye
# eklenir; bilinmeyen bir slug 404 verirse diğer yol denenir.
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
    ("Saber Mutfak Kadınlar Ligi", "saber-mutfak-kadinlar-ligi"),
    ("Kadınlar Süper Kupa", "kadinlar-super-kupa"),
]

# /kupalar/ yolundan çekilecek bilinen kupalar.
CUP_SLUGS = {"hitit-kibris-kupasi", "ktff-super-kupa"}


def _section(slug):
    return "kupalar" if slug in CUP_SLUGS else "ligler"


def _fixture_url(slug, hafta=None, section=None):
    url = "%s/%s/%s/fikstur" % (BASE, section or _section(slug), slug)
    if hafta:
        url += "?hafta=%d" % hafta
    return url


MONTHS = {"Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6,
          "Temmuz": 7, "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12}
DATE_RE = re.compile(r"(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(\d{4})")
TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
SCORE_RE = re.compile(r"^(\d{1,2})\s*-\s*(\d{1,2})$")
WEEK_RE = re.compile(r"(\d{1,2})\s*\.\s*Hafta")
ROUND_RE = re.compile(r"(\d{1,2}\s*\.\s*Tur|Çeyrek Final|Yarı Final|Final)", re.IGNORECASE)
MINUTE_RE = re.compile(r"^\d{1,3}('|\+)")
# Canlı maç kartlarında saat yerine durum metni olur
# ("İkinci Yarı", "Devre Arası" vb.); bu parçalar da maç
# çapasıdır, yoksa canlı maçlar listeden düşer.
STATUS_RE = re.compile(
    r"^(İlk Yarı|İkinci Yarı|Devre Arası|Maç Sonucu|MS|CANLI|"
    r"Uzatma|Uzatmalar|Penaltılar|Ertelendi|Hükmen|Başlamadı)$",
    re.IGNORECASE)

# Sayfa alt/üst bilgisi metinleri maç çapası olamaz; bu
# işaretleri taşıyan parçalar takım adı sayılmaz. (Canlıda
# ev="Ligler", dep="Bu site Google Analytics çerezleri
# kullanır." sahte kaydı bu yüzden oluşmuştu; v31.)
BAD_NAME_MARKERS = (
    "çerez", "cerez", "analytics", "google", "ligler",
    "gizlilik", "ana sayfa", "iletişim", "iletisim",
    "tüm hakları", "telif", "kabul et", "kullanır", "kullanir",
    "çıkış yap", "giriş yap", "tüm maçlar", "puan durumu",
)
BAD_WORD_RE = re.compile(r"\b(site|menü|menu)\b", re.IGNORECASE)


def _bad_text(s):
    low = (s or "").lower()
    return any(m in low for m in BAD_NAME_MARKERS) or bool(BAD_WORD_RE.search(low))


def _valid_team_name(name):
    """Parça geçerli bir takım adı mı? En az 2 harf taşımalı;
    tarih/saat/skor/durum biçiminde olmamalı; sayfa metni
    işaretleri ve cümle görünümü taşımamalı."""
    name = (name or "").strip()
    if len(name) < 2:
        return False
    if sum(1 for ch in name if ch.isalpha()) < 2:
        return False
    if (DATE_RE.search(name) or TIME_RE.match(name)
            or SCORE_RE.match(name) or STATUS_RE.match(name)
            or MINUTE_RE.match(name)):
        return False
    if _bad_text(name):
        return False
    # Cümle görünümü: uzun ve noktayla biten metin takım adı
    # değildir ("M. Hacıali Yılmazköy SK" gibi kısaltmalı
    # gerçek adlar noktayla bitmediği için elenmez).
    if name.endswith(".") and len(name.split()) >= 4:
        return False
    return True


# Çalışma süresi bütçesi: iş akışı sınırı 8 dakika; betik
# 6 dakikanın altında bitmeyi hedefler (kurulum + kaydetme
# payı kalır). Bütçe aşılırsa kalan detaylar bir sonraki
# çalışmaya bırakılır ama maclar.json yine de yazılır
# (kısmi güncelleme, hiç güncellememekten iyidir).
START = time.monotonic()
BUDGET_S = float(os.environ.get("MACLAR_BUDGET_S", "360"))

# KTFF detay aktarımı (Caner'in Cloudflare Worker'ı):
# GitHub ortamından KTFF detayına doğrudan istek 403
# alabildiği için detay, Worker üzerinden de çekilir.
# Adres ve anahtar GitHub gizli ayarlarından gelir
# (MACLAR_AKTARIM_ADRES / MACLAR_AKTARIM_ANAHTAR);
# istenirse tırnak içlerine elle de yazılabilir. İkisi de
# boşsa aktarım kanalı atlanır. Kurulum: aktarim/KURULUM.md
AKTARIM_ADRES = os.environ.get("MACLAR_AKTARIM_ADRES", "")
AKTARIM_ANAHTAR = os.environ.get("MACLAR_AKTARIM_ANAHTAR", "")

def time_left():
    return BUDGET_S - (time.monotonic() - START)


# İstek hızı sınırlayıcı: paralel çekimde bile istek başlangıçları
# arasında en az 0,25 sn olur; KTFF boğulmaz.
_req_lock = threading.Lock()
_last_req = [0.0]


def _throttle():
    with _req_lock:
        wait = _last_req[0] + 0.25 - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_req[0] = time.monotonic()


def fetch(url, referer=None):
    _throttle()
    headers = dict(HEADERS)
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    with _opener_lock:
        resp = _opener.open(req, timeout=12)
    with resp:
        raw = resp.read()
        encoding = (resp.headers.get("Content-Encoding") or "").lower()
    if encoding == "gzip" or raw[:2] == b"\x1f\x8b":
        try:
            raw = gzip.decompress(raw)
        except Exception:
            pass
    return raw.decode("utf-8", errors="replace")


# Detay istekleri nazik çekilir: sıralı, başlangıçlar arası
# en az 1,5 sn. Paralel patlama KTFF/Cloudflare hız sınırına
# takılıp 403 alabilir (v32).
_detail_lock = threading.Lock()
_last_detail_req = [0.0]


def _detail_throttle():
    with _detail_lock:
        wait = _last_detail_req[0] + 1.5 - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_detail_req[0] = time.monotonic()


def fetch_detail(url, referer=None):
    _detail_throttle()
    return fetch(url, referer=referer)


def _err_text(e):
    if isinstance(e, urllib.error.HTTPError):
        return "HTTP %d" % e.code
    return "%s: %s" % (type(e).__name__, e)


def fetch_retry(url):
    # En fazla 2 deneme, arada 3 sn. 403/429/5xx ve ağ
    # hatalarında ikinci deneme yapılır; yine olmazsa hata
    # yükselir ve o kayıt eski hâliyle bir sonraki çalışmada
    # yeniden denenir (çalışma düşmez).
    try:
        return fetch(url)
    except urllib.error.HTTPError as e:
        if e.code not in (403, 429, 500, 502, 503, 504):
            raise
    except (urllib.error.URLError, TimeoutError, OSError):
        pass
    time.sleep(3)
    return fetch(url)


# --- Tarayıcı yedeği (v33, v34'te sertleştirildi) ---
# KTFF detay sayfaları doğrudan (urllib) isteğe 403 verebilir;
# gerçek tarayıcı sayfayı açıyor. Detay urllib ile alınamazsa
# veya sayfa gelip olay çıkmazsa aynı sayfa Playwright +
# sistem Chrome/Chromium ile çekilir. Tarayıcı tek sefer
# başlatılır, detaylar aynı sayfada sıralı açılır; istek
# arası bekleme (_detail_throttle) korunur. v34: otomasyon
# izleri azaltıldı, detay önce lig fikstüründen bağlantıya
# tıklanarak açılır, zaman çizelgesi 25 sn'ye kadar beklenir,
# Cloudflare bekleme sayfasında bir kez yenilenir ve
# başarısızlıkta başlık/durum/özet günlüğe yazılır.
_browser_state = {"pw": None, "browser": None, "context": None,
                  "page": None, "failed": False}
_TIMELINE_MARKERS = ("Maç Başladı", "MAÇ BAŞLADI", "Devre Arası",
                     "Sarı kart", "Kırmızı kart", "Oyuncu değişikliği")
_MINUTE_TEXT_RE = re.compile(r"\b\d{1,3}'")


def _browser_page():
    if _browser_state["failed"]:
        raise RuntimeError("tarayıcı başlatılamadı (önceki hata)")
    if _browser_state["page"] is not None:
        return _browser_state["page"]
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        _browser_state["failed"] = True
        print("Tarayıcı başlatılamadı: playwright yok (%s)" % e)
        raise RuntimeError("playwright yok: %s" % e)
    pw = sync_playwright().start()
    browser = None
    last = None
    # Önce runner'daki sistem Chrome'u, yoksa Playwright Chromium'u.
    # Otomasyon izi azaltılır: AutomationControlled kapatılır,
    # gerçekçi dil/saat dilimi ve pencere boyutu kullanılır.
    launch_args = [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-blink-features=AutomationControlled",
        "--lang=tr-TR",
    ]
    for kwargs in ({"channel": "chrome"}, {}):
        try:
            browser = pw.chromium.launch(
                headless=True, args=launch_args, **kwargs)
            break
        except Exception as e:
            last = e
    if browser is None:
        _browser_state["failed"] = True
        print("Tarayıcı başlatılamadı: %s" % last)
        try:
            pw.stop()
        except Exception:
            pass
        raise RuntimeError("tarayıcı başlatılamadı: %s" % last)
    context = browser.new_context(
        user_agent=HEADERS["User-Agent"],
        locale="tr-TR",
        timezone_id="Europe/Istanbul",
        viewport={"width": 1366, "height": 768},
        extra_http_headers={"Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8"})
    # navigator.webdriver izini gizle (otomasyon işareti).
    context.add_init_script(
        "Object.defineProperty(navigator, 'webdriver', "
        "{get: () => undefined});")
    page = context.new_page()
    _browser_state.update(pw=pw, browser=browser,
                          context=context, page=page)
    return page


def _page_text(page):
    try:
        return page.evaluate(
            "() => document.body ? document.body.innerText : ''") or ""
    except Exception:
        return ""


def _timeline_ready(html, text):
    if "Just a moment" in html or "Just a moment" in text:
        return False
    if any(mk in html for mk in _TIMELINE_MARKERS):
        return True
    if "MAÇ BAŞLADI" in text or "Maç Başladı" in text:
        return True
    return bool(_MINUTE_TEXT_RE.search(text))


def _wait_timeline(page, status=None, timeout_s=25):
    """Zaman çizelgesi görünene kadar bekler; HTML döndürür.

    Cloudflare "Just a moment" sayfasında beklenir ve bir kez
    yenilenir. Süre dolarsa başlık/durum/özet içeren hata
    yükselir (günlükten sebep okunabilsin)."""
    deadline = time.monotonic() + timeout_s
    reloaded = False
    html = page.content()
    while True:
        text = _page_text(page)
        if _timeline_ready(html, text):
            return html
        now = time.monotonic()
        if now >= deadline:
            title = ""
            try:
                title = page.title()
            except Exception:
                pass
            snippet = " ".join((text or html).split())[:300]
            raise RuntimeError(
                "zaman çizelgesi gelmedi; başlık=%r; durum=%s; "
                "özet: %s" % (title, status, snippet))
        cloudflare = ("Just a moment" in html or "Just a moment" in text
                      or "challenges.cloudflare.com" in html)
        if cloudflare and not reloaded and now > deadline - timeout_s + 8:
            reloaded = True
            try:
                page.reload(wait_until="domcontentloaded", timeout=20000)
            except Exception:
                pass
        page.wait_for_timeout(1000)
        html = page.content()


def _open_detail_via_fixture(page, url, referer):
    """Detayı lig fikstür sayfasından bağlantıya tıklayarak açar.

    Bağlantı bulunamazsa veya tıklama detaya gitmezse doğrudan
    adrese gidilir. HTTP durumu (biliniyorsa) döner."""
    # Detay kimliği: adresin son parçası (örn. 25918) veya yol.
    path = url.split("ktff.org", 1)[-1] if "ktff.org" in url else url
    detail_id = path.rstrip("/").split("/")[-1]
    try:
        page.goto(referer, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(800)
        clicked = page.evaluate(
            """(detailId) => {
              const links = [...document.querySelectorAll('a[href*="/maclar/"]')];
              const a = links.find(x => x.href.includes('/' + detailId)
                                     || x.getAttribute('href')?.includes(detailId));
              if (!a) return false;
              a.scrollIntoView();
              a.click();
              return true;
            }""", detail_id)
        if clicked:
            try:
                page.wait_for_load_state("domcontentloaded", timeout=20000)
            except Exception:
                pass
            page.wait_for_timeout(500)
            if "/maclar/" in page.url:
                return None
    except Exception:
        pass
    resp = page.goto(url, wait_until="domcontentloaded",
                     timeout=25000, referer=referer or BASE + "/")
    return resp.status if resp is not None else None


def fetch_detail_browser(url, referer=None, match=None):
    """Detay sayfasını gerçek tarayıcıyla çeker; HTML döndürür."""
    if os.environ.get("MACLAR_BROWSER", "on").lower() == "off":
        raise RuntimeError("tarayıcı kapalı (MACLAR_BROWSER=off)")
    _detail_throttle()
    page = _browser_page()
    status = None
    if referer and "/fikstur" in referer:
        status = _open_detail_via_fixture(page, url, referer)
    else:
        resp = page.goto(url, wait_until="domcontentloaded",
                         timeout=25000, referer=referer or BASE + "/")
        status = resp.status if resp is not None else None
    html = _wait_timeline(page, status=status)
    if status is not None and status >= 400:
        title = ""
        try:
            title = page.title()
        except Exception:
            pass
        snippet = " ".join(_page_text(page).split())[:300]
        raise RuntimeError(
            "HTTP %d (tarayıcı); başlık=%r; özet: %s"
            % (status, title, snippet))
    return html


def close_browser():
    try:
        if _browser_state["browser"] is not None:
            _browser_state["browser"].close()
    except Exception:
        pass
    try:
        if _browser_state["pw"] is not None:
            _browser_state["pw"].stop()
    except Exception:
        pass
    _browser_state.update(pw=None, browser=None, context=None, page=None)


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
            alt = (a.get("alt") or "").strip()
            # Bazı kulüp armaları /clubs/ yerine /media/
            # yolundadır (örn. Gaziveren, Mutluyaka); alt
            # metni takım adı olan media resimleri de arma
            # sayılır. Sponsor resimleri alt metni takım
            # adıyla eşleşmediği için eşlemede elenir (v41).
            if "/clubs/" in src or ("/uploads/media/" in src and alt):
                # Konum: logodan önce toplanmış metin parçası
                # sayısı; arma önce alt metniyle, olmazsa
                # konumuna en yakın takım adına eşlenir.
                self.logos.append((len(self.chunks),
                                   src if src.startswith("http") else BASE + src,
                                   alt))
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
        m = re.search(r"/(ligler|kupalar)/([^/]+)/fikstur", href)
        if not m:
            continue
        slug = m.group(2)
        if m.group(1) == "kupalar":
            CUP_SLUGS.add(slug)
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
        sm_anchor = STATUS_RE.match(c) or MINUTE_RE.match(c)
        sc_anchor = SCORE_RE.match(c)
        if (tm or sm_anchor or sc_anchor) and i >= 1:
            # Ev sahibi: çapadan önceki parça (yinelenmişse tek sayılır)
            home = chunks[i - 1]
            if (DATE_RE.search(home) or home.lower() in ("vs",)
                    or SCORE_RE.match(home) or STATUS_RE.match(home)
                    or TIME_RE.match(home)):
                i += 1
                continue
            j = i + 1
            score_ev = score_dep = None
            live = bool(sm_anchor)
            finished = bool(sm_anchor) and c.lower() in ("maç sonucu", "ms")
            note = current_round
            saat = "%02d:%02d" % (int(tm.group(1)), int(tm.group(2))) if tm else ""
            # Çapadan sonra saat parçası da olabilir (bazı kartlarda ikisi de var)
            if not tm and j < n and TIME_RE.match(chunks[j]):
                tm2 = TIME_RE.match(chunks[j])
                saat = "%02d:%02d" % (int(tm2.group(1)), int(tm2.group(2)))
                j += 1
            if sc_anchor and not tm and not sm_anchor:
                # Çapa skorun kendisi: saat yok, maç yine de alınır
                score_ev, score_dep = int(sc_anchor.group(1)), int(sc_anchor.group(2))
            elif j < n and chunks[j].lower() == "vs":
                j += 1
            elif j < n and SCORE_RE.match(chunks[j]):
                sm = SCORE_RE.match(chunks[j])
                score_ev, score_dep = int(sm.group(1)), int(sm.group(2))
                j += 1
            elif tm:
                i += 1
                continue
            # Durum çapasında skor/vs yoksa da maç düşürülmez:
            # sonraki parça deplasman sayılır.
            if j >= n:
                break
            away = chunks[j]
            if DATE_RE.search(away) or STATUS_RE.match(away) or TIME_RE.match(away):
                i += 1
                continue
            j += 1
            if j < n and chunks[j] == away:
                j += 1
            venue = ""
            if j < n:
                nxt = chunks[j]
                if (not TIME_RE.match(nxt) and not DATE_RE.search(nxt)
                        and not STATUS_RE.match(nxt) and not SCORE_RE.match(nxt)
                        and "bay geçen" not in nxt.lower()):
                    venue = nxt
                    j += 1
            # Canlı işareti yalnızca kartın kendi parçalarında aranır;
            # sonraki kartın dakikası bu maçı canlı yapmaz
            window = " ".join(chunks[max(0, i - 1):j])
            if "CANLI" in window:
                live = True
            # Bitiş işareti ("Maç Sonucu"/"MS") çapada olmayabilir:
            # kartın kendi parçalarında ve hemen sonrasındaki
            # parçalarda da aranır. İşaret deplasmandan sonra
            # duruyorsa saha sayılmadığı için pencere dışında
            # kalır (v42). Sonraki kartın işareti bu maça
            # karışmasın diye ikinci parçadaki işaret ancak
            # ilk parça takım adı değilse kabul edilir.
            tail = chunks[j:j + 2]
            marker_at = None
            if tail and tail[0].lower() in ("maç sonucu", "ms"):
                marker_at = 0
            elif (len(tail) > 1
                    and tail[1].lower() in ("maç sonucu", "ms")
                    and not _valid_team_name(tail[0])):
                marker_at = 1
            if marker_at is not None:
                finished = True
                # İşaret (ve önündeki parça) tüketilir; yoksa
                # işaret sonraki turda çapa olup sahte maç
                # üretir. İşaretten sonra saha parçası gelebilir.
                j += marker_at + 1
                if not venue and j < n:
                    nxt = chunks[j]
                    if (not TIME_RE.match(nxt) and not DATE_RE.search(nxt)
                            and not STATUS_RE.match(nxt) and not SCORE_RE.match(nxt)
                            and "bay geçen" not in nxt.lower()):
                        venue = nxt
                        j += 1
            if any(t.lower() in ("maç sonucu", "ms")
                   for t in chunks[max(0, i - 1):j]):
                finished = True
            if "HÜKMEN" in window:
                note = (note + " · Hükmen").strip(" ·")
            if finished or (score_ev is not None and not live):
                durum = "oynandi"
            elif live:
                durum = "canli"
            else:
                durum = "oynanacak"
            href = parser.chunk_href[i] if i < len(parser.chunk_href) else None
            if not href or "/maclar/" not in href:
                for k in range(max(0, i - 2), min(n, j + 2)):
                    h = parser.chunk_href[k] if k < len(parser.chunk_href) else None
                    if h and "/maclar/" in h:
                        href = h
                        break
            # Sahte maç koruması: kayıt ancak tarih başlığı
            # altındaysa, iki takım adı da geçerliyse ve
            # (/maclar/ bağlantısı varsa ya da saat belliyse)
            # kabul edilir. Saati boş maç yalnızca bağlantısı
            # varsa girer; sayfa alt bilgisi böyle elenir.
            has_href = bool(href and "/maclar/" in href)
            if (not current_date or not _valid_team_name(home)
                    or not _valid_team_name(away)
                    or (not has_href and not saat)):
                i += 1
                continue
            if venue and _bad_text(venue):
                venue = ""
            match = {
                "_ci": i - 1,
                "_cj": j - 1,
                "tarih": current_date,
                "saat": saat,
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
    # Logolar (v41): önce konuma göre eşleştir. Her arma,
    # metin akışındaki konumuna en yakın takım adına bağlanır;
    # böylece bazı takımların arması olmayan sayfalarda
    # (örn. U17 Bölgesel) eşleme kaymaz ve var olan armalar
    # yine de alınır. Konum eşlemesi sonuç vermezse ve arma
    # sayısı maç sayısının iki katıysa eski sıralı eşleme
    # yedek olarak kullanılır.
    logos = parser.logos
    if matches and logos:
        sides = []
        for k, match in enumerate(matches):
            sides.append((match.get("_ci", 0), k, "evLogo", match.get("ev")))
            sides.append((match.get("_cj", 0), k, "depLogo", match.get("dep")))
        used_side = set()
        # 1) Alt metni takım adıyla eşleşen armalar kesin
        # eşlenir (media yolundaki armalar böyle bulunur).
        rest = []
        for pos, src, alt in logos:
            na = _norm_name(alt)
            hit = None
            if na:
                for spos, k, key, team in sides:
                    if (k, key) in used_side:
                        continue
                    nt = _norm_name(team)
                    if nt and (na == nt or na in nt or nt in na):
                        hit = (k, key)
                        break
            if hit:
                matches[hit[0]][hit[1]] = src
                used_side.add(hit)
            else:
                rest.append((pos, src))
        # 2) Kalanlar konuma en yakın takım adına eşlenir.
        for pos, src in rest:
            best = None
            for spos, k, key, _team in sides:
                if (k, key) in used_side:
                    continue
                dist = abs(spos - pos)
                if dist <= 8 and (best is None or dist < best[0]):
                    best = (dist, k, key)
            if best:
                _dist, k, key = best
                matches[k][key] = src
                used_side.add((k, key))
        if not used_side and len(logos) >= 2 * len(matches):
            for k, match in enumerate(matches):
                match["evLogo"] = logos[2 * k][1]
                match["depLogo"] = logos[2 * k + 1][1]
    for match in matches:
        match.pop("_ci", None)
        match.pop("_cj", None)
    # href yedeği: kart çevresinde bağlantı yakalanamazsa,
    # sayfadaki /maclar/ bağlantılarından takım adlarıyla
    # eşleşeni bul (v32). Eşleşme yoksa _href boş kalır ve
    # ana akış bunu günlüğe yazar.
    mac_links = [(h, _norm_name(t)) for h, t, _hd in parser.links
                 if h and "/maclar/" in h]
    if mac_links:
        used = {m.get("_href") for m in matches if m.get("_href")}
        for match in matches:
            if match.get("_href"):
                continue
            evn = _norm_name(match.get("ev"))
            depn = _norm_name(match.get("dep"))
            best, best_score = None, 0
            for h, tn in mac_links:
                if h in used or not tn:
                    continue
                score = (2 if evn and evn in tn else 0) \
                    + (2 if depn and depn in tn else 0)
                if score > best_score:
                    best, best_score = h, score
            if best and best_score >= 2:
                match["_href"] = best
                used.add(best)
    return week, matches


# --- Puan durumu ayrıştırma (v40) ---
# KTFF puan durumu sayfasında üç tablo olur: genel sıralama
# (ilk tablo), iç saha ve dış saha. Genel tablo, oynanan maç
# toplamı en büyük olan ve O = G+B+M eşitliğini en çok
# sağlayan tablodur; o seçilir. Sütunlar başlık satırından
# eşleştirilir (sütun adları değişebilir).


class TableCollector(HTMLParser):
    """Sayfadaki tabloları satır/sütun olarak toplar.

    Her hücre: metin, varsa kulüp logosu (/clubs/) ve hücrenin
    sınıfı. Satır sınıfı da saklanır (üst sıra / düşme hattı
    işaretleri satır sınıfında olabilir)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self._table = None
        self._row = None
        self._cell = None
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript"):
            self._skip += 1
            return
        if self._skip:
            return
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = {"cls": a.get("class") or "", "cells": []}
        elif tag in ("td", "th") and self._row is not None:
            self._cell = {"text": [], "logo": "", "cls": a.get("class") or "",
                          "head": tag == "th"}
        elif tag == "img" and self._cell is not None:
            src = a.get("src") or ""
            if "/clubs/" in src and not self._cell["logo"]:
                self._cell["logo"] = src if src.startswith("http") else BASE + src

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            if self._skip:
                self._skip -= 1
            return
        if self._skip:
            return
        if tag in ("td", "th") and self._cell is not None:
            self._cell["text"] = " ".join(
                " ".join(self._cell["text"]).split())
            if self._row is not None:
                self._row["cells"].append(self._cell)
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._table is not None and self._row["cells"]:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            if self._table:
                self.tables.append(self._table)
            self._table = None
            self._row = None
            self._cell = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._cell is not None:
            self._cell["text"].append(data)


def _norm_header(s):
    s = (s or "").lower().replace("ı", "i").replace("ş", "s").replace("ğ", "g")
    s = s.replace("ü", "u").replace("ö", "o").replace("ç", "c")
    return re.sub(r"[^a-z0-9#]+", " ", s).strip()


_STANDINGS_HEADERS = {
    "sira": ("#", "sira", "no", "siralama"),
    "takim": ("takim", "kulup", "takim adi"),
    "o": ("o", "oynadigi", "mac", "oynanan"),
    "g": ("g", "galibiyet"),
    "b": ("b", "beraberlik"),
    "m": ("m", "maglubiyet"),
    "a": ("a", "attigi", "atilan", "atilan gol"),
    "y": ("y", "yedigi", "yenilen", "yenilen gol"),
    "av": ("av", "averaj"),
    "p": ("puan", "p"),
}


def _standings_colmap(header_texts):
    """Başlık satırından sütun eşlemesi çıkarır; takım ve
    O/G/B/M/P sütunları yoksa None döner."""
    colmap = {}
    for idx, h in enumerate(header_texts):
        nh = _norm_header(h)
        for key, names in _STANDINGS_HEADERS.items():
            if nh in names and key not in colmap:
                colmap[key] = idx
                break
    if not all(k in colmap for k in ("takim", "o", "g", "b", "m", "p")):
        return None
    return colmap


def _parse_int(s):
    m = re.search(r"-?\d+", (s or "").replace("−", "-"))
    return int(m.group(0)) if m else None


def _zone_from_classes(*classes):
    text = " ".join(c for c in classes if c).lower()
    if not text:
        return ""
    if any(k in text for k in ("dusme", "düşme", "relegation", "kume")):
        return "dusme"
    if any(k in text for k in ("playout", "play-out", "play out")):
        return "playout"
    if any(k in text for k in ("champ", "sampiyon", "şampiyon",
                                "yukselme", "yükselme", "promotion",
                                "ust", "üst")):
        return "ust"
    return ""


def _standings_rows_from_table(table):
    """Bir tablodan (satır listesi, geçerli satır sayısı)
    döndürür; başlık eşleşmezse ([], 0)."""
    if not table:
        return [], 0
    # Başlık satırı: th taşıyan ilk satır ya da ilk satır
    header_idx = None
    for i, row in enumerate(table[:3]):
        texts = [c["text"] for c in row["cells"]]
        if _standings_colmap(texts):
            header_idx = i
            break
    if header_idx is None:
        return [], 0
    colmap = _standings_colmap([c["text"] for c in table[header_idx]["cells"]])
    rows = []
    valid = 0
    for row in table[header_idx + 1:]:
        cells = row["cells"]
        if len(cells) <= max(colmap.values()):
            continue
        takim = cells[colmap["takim"]]["text"].strip()
        if not _valid_team_name(takim):
            continue
        nums = {}
        ok = True
        for key in ("o", "g", "b", "m", "p"):
            v = _parse_int(cells[colmap[key]]["text"])
            if v is None:
                ok = False
                break
            nums[key] = v
        if not ok:
            continue
        for key in ("a", "y", "av"):
            nums[key] = (_parse_int(cells[colmap[key]]["text"])
                         if key in colmap else None)
        if nums["av"] is None and nums["a"] is not None and nums["y"] is not None:
            nums["av"] = nums["a"] - nums["y"]
        sira = (_parse_int(cells[colmap["sira"]]["text"])
                if "sira" in colmap else None)
        entry = {
            "sira": sira if sira else len(rows) + 1,
            "takim": takim,
            "o": nums["o"], "g": nums["g"], "b": nums["b"],
            "m": nums["m"], "a": nums["a"] if nums["a"] is not None else 0,
            "y": nums["y"] if nums["y"] is not None else 0,
            "av": nums["av"] if nums["av"] is not None else 0,
            "p": nums["p"],
        }
        logo = cells[colmap["takim"]].get("logo") or ""
        if logo:
            entry["logo"] = logo
        zone = _zone_from_classes(
            row.get("cls"), cells[colmap["takim"]].get("cls"),
            cells[0].get("cls") if cells else "")
        if zone:
            entry["bolge"] = zone
        rows.append(entry)
        if nums["o"] == nums["g"] + nums["b"] + nums["m"]:
            valid += 1
    if len(rows) < 4:
        return [], 0
    return rows, valid


def parse_standings(html):
    """Puan durumu sayfasından genel sıralamayı çıkarır.

    Birden çok tablo varsa (genel/iç saha/dış saha), O=G+B+M
    eşitliğini en çok sağlayan ve toplam oynananı en büyük
    tablo seçilir (genel tablo). Tablo bulunamazsa [] döner."""
    parser = TableCollector()
    try:
        parser.feed(html or "")
    except Exception:
        return []
    best, best_score = [], (-1, -1)
    for table in parser.tables:
        rows, valid = _standings_rows_from_table(table)
        if not rows:
            continue
        total_o = sum(r["o"] for r in rows)
        score = (valid, total_o)
        if score > best_score:
            best, best_score = rows, score
    return best


def parse_standings_text(text):
    """Markdown metindeki puan tablosunu çıkarır (jina kanalı).

    "| # | Takım | O | ... |" satırları tablo blokları hâlinde
    toplanır; genel tablo parse_standings ile aynı ölçütle
    seçilir."""
    blocks = []
    current = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if cells and all(set(c) <= set("-: ") and c for c in cells):
                continue  # ayraç satırı
            current.append({"cls": "", "cells": [
                {"text": c, "logo": "", "cls": "", "head": False}
                for c in cells]})
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    best, best_score = [], (-1, -1)
    for block in blocks:
        rows, valid = _standings_rows_from_table(block)
        if not rows:
            continue
        score = (valid, sum(r["o"] for r in rows))
        if score > best_score:
            best, best_score = rows, score
    return best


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


def _pair_from(chunks, i):
    """i konumundaki oyuncu/takım çiftini döndürür:
    (oyuncu, takim, skor_suffix_var, sonraki_indeks) veya None.
    Çift iki biçimde gelebilir: tek parça "AD / Takım" ya da
    "AD" + "/ Takım" iki parça."""
    c = chunks[i]
    if c.startswith("/ ") and i >= 1:
        oyuncu = chunks[i - 1].strip()
        takim = c[2:].strip()
        if oyuncu and takim and len(takim) <= 70 and not MIN_RE.match(oyuncu):
            return oyuncu, takim, bool(SCORE_SUFFIX_RE.search(takim)), i + 1
        return None
    if " / " in c and 5 <= len(c) <= 140:
        oyuncu, takim = [x.strip() for x in c.split(" / ", 1)]
        if oyuncu and takim and len(takim) <= 70:
            return oyuncu, takim, bool(SCORE_SUFFIX_RE.search(takim)), i + 1
    return None


def parse_events(html):
    """Maç detay sayfasından olay akışını çıkarır:
    gol (dakika + oyuncu), sarı/kırmızı kart, oyuncu değişikliği,
    penaltı atışları."""
    parser = TextCollector()
    parser.feed(html)
    return _events_from_chunks(parser.chunks)


def _events_from_chunks(chunks):
    """Metin parçalarından olay akışını çıkarır (HTML ve
    markdown kanalları aynı çekirdeği kullanır).

    KTFF detay sayfalarında dakika, olayın hemen önünde de
    hemen arkasında da gelebilir (akış geriye doğru sıralıdır).
    Dakika parçası, önceki olay dakikası eksikse ona, değilse
    sonraki olaya bağlanır; böylece dakikalar kaymaz."""
    events = []
    pending_min = None      # sonraki olaya bağlanacak dakika
    awaiting = None         # dakikası eksik son olay (arkadan dakika alabilir)
    i = 0
    n = len(chunks)
    while i < n:
        c = chunks[i]
        m = MIN_RE.match(c)
        if m:
            dk = m.group(1) + (m.group(2) or "")
            if awaiting is not None and awaiting.get("dk") is None:
                awaiting["dk"] = dk
                awaiting = None
            else:
                pending_min = dk
            i += 1
            continue
        if PEN_RE.match(c):
            pending_min = "Penaltı"
            awaiting = None
            i += 1
            continue
        if c in ("Devre Arası",) or c.startswith("Maç Başladı") or c.startswith("Maç Başlangıcı"):
            awaiting = None
            pending_min = None
            i += 1
            continue
        pair = _pair_from(chunks, i)
        if not pair:
            i += 1
            continue
        oyuncu, takim, has_score, j = pair
        takim = SCORE_SUFFIX_RE.sub("", takim).strip()
        ikinci = None
        tur = None
        kacti = False
        pen_kw = False
        own_goal = False
        # Olay bloğu: varsa ikinci oyuncu çifti ve anahtar kelimeler
        while j < n:
            nc = chunks[j]
            if MIN_RE.match(nc) or PEN_RE.match(nc):
                break
            if "Kırmızı kart" in nc:
                tur = "kirmizi"
                j += 1
                break
            if "Sarı kart" in nc:
                tur = "sari"
                j += 1
                break
            if "Oyuncu değişikliği" in nc:
                tur = "degisiklik"
                j += 1
                break
            if "Kaçırdı" in nc:
                kacti = True
                j += 1
                break
            if nc == "Penaltı":
                pen_kw = True
                j += 1
                break
            if "Kendi kalesine" in nc:
                own_goal = True
                j += 1
                break
            if ikinci is None and tur is None and not has_score:
                p2 = _pair_from(chunks, j)
                if not p2 and j + 1 < n and chunks[j + 1].startswith("/ "):
                    p2 = _pair_from(chunks, j + 1)
                if p2:
                    # İkinci çift yalnızca oyuncu değişikliğinin
                    # ikinci oyuncusuysa tüketilir. Skor eki taşıyan
                    # çift kendi gol olayıdır; kart anahtarıyla biten
                    # çift kendi kart olayıdır. İkisi de tüketilmez,
                    # yoksa gol/kart bir önceki olayla birleşip kaybolur.
                    after = chunks[p2[3]] if p2[3] < n else ""
                    if p2[2] or "Sarı kart" in after or "Kırmızı kart" in after:
                        break
                    ikinci = p2[0]
                    j = p2[3]
                    continue
            break
        if tur is None and ikinci:
            # Anahtar kelimesiz ikinci çift, ancak dakika bağlıysa
            # (önde ya da hemen arkada) değişiklik sayılır; dakikası
            # olmayan çiftler kadro listesidir, olay değildir.
            if pending_min is not None or (j < n and MIN_RE.match(chunks[j])):
                tur = "degisiklik"
        dk = pending_min
        pending_min = None
        if dk == "Penaltı":
            tur = "penalti"
            oyuncu_out = tr_title(oyuncu) + (" (Kaçırdı)" if kacti else " (Gol)")
        elif tur == "degisiklik":
            oyuncu_out = tr_title(oyuncu) + (" \u2192 " + tr_title(ikinci) if ikinci else "")
        elif tur in ("sari", "kirmizi"):
            oyuncu_out = tr_title(oyuncu)
        elif has_score:
            tur = "gol"
            oyuncu_out = tr_title(oyuncu)
            if pen_kw:
                oyuncu_out += " (Penaltı)"
            if own_goal:
                oyuncu_out += " (kendi kalesine)"
        else:
            # Skor/kart/değişiklik işareti olmayan çift olay değildir
            # (örn. kadro listesi); dakikayı da tüketme.
            if dk is not None:
                pending_min = dk
            i = j
            continue
        ev = {"dk": dk, "tur": tur, "oyuncu": oyuncu_out, "takim": takim}
        events.append(ev)
        awaiting = ev if dk is None else None
        i = j
    for ev in events:
        if ev.get("dk") is None:
            ev["dk"] = ""

    def dk_num(e):
        if e["dk"] == "Penaltı":
            return 999
        m2 = re.match(r"(\d+)(?:\+(\d+))?", e["dk"] or "")
        if not m2:
            return 500
        return int(m2.group(1)) * 10 + int(m2.group(2) or 0)

    events.sort(key=dk_num)
    return events[:80]


_MD_MIN_HEAD_RE = re.compile(r"^(\d{1,3}(?:\+\d{1,2})?')\s+(.+)$")
_MD_MIN_TAIL_RE = re.compile(r"\s(\d{1,3}(?:\+\d{1,2})?')$")
_MD_KEYWORDS = ("Sarı kart", "Kırmızı kart", "Oyuncu değişikliği",
                "Kendi kalesine", "Kaçırdı")


def _chunks_from_markdown(text):
    """r.jina.ai markdown metnini olay çekirdeğinin kullandığı
    metin parçalarına çevirir: markdown işaretleri temizlenir,
    satır başı/sonundaki dakika ayrı parçaya alınır, satır
    sonundaki kart/değişiklik anahtar kelimesi ayrı parçaya
    alınır."""
    chunks = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", line)
        line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line)
        line = re.sub(r"^[#>\-\*•\s]+", "", line)
        line = line.replace("**", "").replace("__", "").replace("`", "")
        line = line.replace("|", " ")
        line = " ".join(line.split())
        if not line or line.startswith("http"):
            continue
        m = _MD_MIN_HEAD_RE.match(line)
        if m:
            chunks.append(m.group(1))
            line = m.group(2).strip()
            if not line:
                continue
        else:
            m2 = _MD_MIN_TAIL_RE.search(line)
            if m2 and " / " in line:
                chunks.append(line[:m2.start()].strip())
                chunks.append(m2.group(1))
                continue
        split_kw = False
        for kw in _MD_KEYWORDS:
            if line.endswith(kw) and " / " in line and len(line) > len(kw) + 3:
                chunks.append(line[:-len(kw)].strip())
                chunks.append(kw)
                split_kw = True
                break
        if not split_kw:
            chunks.append(line)
    return chunks


def parse_events_text(text):
    """Markdown metinden olay akışını çıkarır (jina kanalı)."""
    return _events_from_chunks(_chunks_from_markdown(text))


def goal_coverage(events):
    """Olay listesindeki gol sayısı (penaltı atışları hariç)."""
    return sum(1 for e in (events or []) if e.get("tur") == "gol")


def goal_dk_coverage(events):
    """Dakikası yazılı gol sayısı. Dakikasız gol (örn. RF'den
    skorla gelen boş-dk olay) dakika ihtiyacını kapatmaz;
    kapatırsa KTFF detayı bir daha çekilmez ve dakika sonsuza
    kadar boş kalır (2026-12-26)."""
    return sum(1 for e in (events or [])
               if e.get("tur") == "gol" and e.get("dk"))


def needs_events(match, old_events):
    """Detay sayfasından olay çekilmeli mi?
    - Canlı maçta her çalışmada çekilir (olaylar büyür).
    - Oynanmış maçta eski olay yoksa ya da gol dakikaları
      skoru karşılamıyorsa çekilir; böylece çekilemeyen/
      eksik olay bir sonraki çalışmada yeniden denenir.
    - Gol dakikaları skoru karşılıyorsa tekrar çekilmez."""
    if match.get("durum") == "canli":
        return True
    if match.get("skorEv") is None:
        return False
    total = (match.get("skorEv") or 0) + (match.get("skorDep") or 0)
    if not old_events:
        return True
    return goal_dk_coverage(old_events) < total


def match_start_dt(match):
    """Maçın başlangıç anı (KKTC saati, Asia/Famagusta) veya None.
    match["saat"] KTFF'deki son bilinen saattir; maç saati
    değişmişse fikstür/detay güncel saati taşıdığı için yeni
    saat esas alınır (Caner, 2026-12-26)."""
    try:
        d = datetime.strptime(match.get("tarih") or "", "%Y-%m-%d")
        hh, mm = (match.get("saat") or "").split(":")
        return d.replace(hour=int(hh), minute=int(mm), tzinfo=KKTC_TZ)
    except Exception:
        return None


def approx_goal_minute(match, now, lig_key=""):
    """Skor artışının görüldüğü andan yaklaşık gol dakikası.

    KTFF gol dakikası korumaya takılıp gelmediğinde, skorun
    değiştiği an maçın son bilinen başlangıç saatine göre
    dakikaya çevrilir ve olayda "dkYaklasik" alanıyla saklanır;
    uygulama ~ işaretiyle gösterir. Gerçek KTFF dakikası
    gelince olay listesi yenilenir ve ~ kendiliğinden kalkar
    (Caner, 2026-12-26).

    Model: ilk yarı yarı_süresi dakika (büyükler 45, U17 40),
    en çok 7 dakika uzatma (~45+2 biçimi); devre arası
    büyüklerde 15, U17'de 10 dakika sayılır; ikinci yarı
    aynı yarı süresiyle sürer, yine en çok 7 dakika uzatma
    (~90+3). Skorlar çoğu maçta canlı girilmiyor; ilk kez
    devre arasında ya da maç bittikten kısa süre sonra toplu
    görünüyor (27 Aralık 2026: 14 maçın skoru da böyle
    geldi ve hiçbiri yaklaşık dakika alamadı). Bu yüzden
    devre arasında görülen artış ilk yarı sonuna (~45+3 /
    U17'de ~40+3), bitişten sonraki 45 dakika içinde görülen
    artış maç sonuna (~90+3 / U17'de ~80+3) yazılır; ~
    işareti dakikanın yaklaşık olduğunu zaten gösterir.
    Bundan daha geç gelen skor dakika sayılmaz (saçma zaman
    sınırı korunur)."""
    start = match_start_dt(match)
    if start is None or now is None or now < start:
        return None
    elapsed = int((now - start).total_seconds() // 60) + 1
    key = (lig_key or "").lower()
    if "u17" in key:
        half, break_len = 40, 10
    else:
        half, break_len = 45, 15
    if elapsed <= half:
        return str(elapsed)
    if elapsed <= half + 7:
        return "%d+%d" % (half, elapsed - half)
    if elapsed <= half + break_len:
        # Devre arası: skor ilk yarı sonunda toplu girilmiş
        # sayılır, yaklaşık dakika ilk yarı sonuna yazılır.
        return "%d+3" % half
    minute = elapsed - break_len
    if minute <= half * 2:
        return str(minute)
    if minute <= half * 2 + 7:
        return "%d+%d" % (half * 2, minute - half * 2)
    if minute <= half * 2 + 45:
        # Bitiş sonrası bildirim gecikmesi: skor maç
        # bittikten kısa süre sonra toplu girilmiş sayılır,
        # yaklaşık dakika maç sonuna yazılır.
        return "%d+3" % (half * 2)
    return None  # maç biteli çok olmuş; saçma zaman yazılmaz


def _carry_approx_minutes(old_evs, new_evs):
    """Olay listesi yenilenirken yaklaşık dakikaları korur.

    RF olayları her çalışmada taze (boş dk ile) gelir; eski
    listede dkYaklasik taşıyan golün yaklaşık dakikası, yeni
    listedeki aynı takımın dakikasız golüne taşınır (önce
    oyuncu adı birebir, sonra takım sırası). Yeni olayda
    gerçek dk varsa yaklaşık taşınmaz: gerçek dakika ~'yi
    kaldırır."""
    olds = [e for e in (old_evs or [])
            if e.get("tur") == "gol" and e.get("dkYaklasik")
            and not e.get("dk")]
    if not olds:
        return new_evs
    used = set()
    for e in new_evs or []:
        if e.get("tur") != "gol" or e.get("dk") \
                or e.get("dkYaklasik"):
            continue
        pick = None
        for i, o in enumerate(olds):
            if i in used or o.get("takim") != e.get("takim"):
                continue
            if o.get("oyuncu") and o.get("oyuncu") == e.get("oyuncu"):
                pick = i
                break
        if pick is None:
            for i, o in enumerate(olds):
                if i not in used and o.get("takim") == e.get("takim"):
                    pick = i
                    break
        if pick is not None:
            used.add(pick)
            e["dkYaklasik"] = olds[pick]["dkYaklasik"]
    return new_evs


def stamp_approx_goals(match, old_score, now, lig_key=""):
    """Skor artışı görülen maça yaklaşık gol dakikası yazar.

    old_score: önceki çalışmadaki (skorEv, skorDep); skor
    ilk kez görünüyorsa (None, None) artış sıfırdan sayılır
    ama maç çoktan bitmişse approx_goal_minute None döner ve
    hiçbir şey yazılmaz. Artış kadar gol olayına (önce
    dakikasız ve yaklaşıkı olmayan mevcut olaylara, yetmezse
    oyuncusuz yer tutucu olaya) dkYaklasik işlenir. Gerçek
    dakikası olan olaya dokunulmaz. Döndürür: işlenen sayı."""
    if match.get("skorEv") is None or match.get("skorDep") is None:
        return 0
    old_ev = old_score[0] if old_score and old_score[0] is not None else 0
    old_dep = old_score[1] if old_score and old_score[1] is not None else 0
    gains = [(0, match.get("ev"), match["skorEv"] - old_ev),
             (1, match.get("dep"), match["skorDep"] - old_dep)]
    backfill = False
    if all(g <= 0 for _s, _t, g in gains):
        backfill = True
        # Aynı günün maçı: skor daha önce toplu gelmiş ve
        # yaklaşık dakika o an yazılamamışsa (27 Aralık 2026)
        # dakikasız yer tutucu goller sonradan da işaretlenir;
        # eski günlere dokunulmaz.
        if not now or match.get("tarih") != now.strftime("%Y-%m-%d"):
            return 0
        gains = [(0, match.get("ev"), match["skorEv"]),
                 (1, match.get("dep"), match["skorDep"])]
    approx = approx_goal_minute(match, now, lig_key)
    if approx is None and backfill:
        # Aynı gün içinde saat sınırı geçmiş olsa da yer
        # tutucu gol maç sonuna yaklaşık yazılır.
        half = 40 if "u17" in (lig_key or "").lower() else 45
        approx = "%d+3" % (half * 2)
    if approx is None:
        return 0
    evs = match.get("olaylar")
    if not isinstance(evs, list):
        evs = []
        match["olaylar"] = evs
    stamped = 0
    for side, takim, gain in gains:
        for _ in range(max(0, gain)):
            target = None
            for e in evs:
                if e.get("tur") == "gol" and not e.get("dk") \
                        and not e.get("dkYaklasik") \
                        and _goal_side_of(e, match.get("ev"),
                                          match.get("dep")) == side:
                    target = e
                    break
            if target is None:
                if backfill:
                    continue  # yalnızca var olan yer tutucu işaretlenir
                target = {"dk": "", "tur": "gol", "oyuncu": "",
                          "takim": takim, "_tahmini": 1}
                evs.append(target)
            target["dkYaklasik"] = approx
            stamped += 1
    if stamped:
        print("Yaklaşık gol dakikası (~%s'): %s %s-%s %s"
              % (approx, match.get("ev"), match.get("skorEv"),
                 match.get("skorDep"), match.get("dep")))
    return stamped


def finalize_status(match, now):
    """Başlamış maçın son durumunu fikstür işareti + süreyle belirler.

    KTFF fikstür kartında bitmiş maç "saat + skor" biçiminde
    durur; canlı maçta saatin yerinde dakika/durum yazısı
    ("67'", "İkinci Yarı") olur ve parse_fixture maçı canlı
    işaretler. Bu yüzden (v42):
    - Fikstür canlı işaretliyse maç canlıdır; ancak başlama
      saatinden 210 dakika geçmişse işaret bayat sayılır ve
      maç oynandı yazılır (gecikmeli başlama + uzatma +
      penaltılar bile 210 dakikanın altında kalır).
    - Fikstür canlı işaretsiz ve skorluysa (bitmiş kart
      biçimi) 100 dakikadan sonra maç oynandıdır; hiçbir
      maç 100 dakikadan önce bitmez (U17: 80 dk + devre
      arası, büyükler: 90 dk + devre arası). 100 dakikadan
      önce skor canlı girilmiş olabilir; maç canlı sayılır.
    - Skorsuz başlamış maç 150 dakikaya kadar canlı, sonra
      oynandıdır (skor KTFF'ye geç girilse bile maç
      "oynanacak" kalmaz).
    Başlamamış maçta (veya saati bilinmeyende) fikstür
    durumu korunur.
    """
    start = match_start_dt(match)
    if start is None or start > now:
        return match.get("durum") or "oynanacak"
    elapsed = now - start
    if elapsed >= timedelta(minutes=210):
        return "oynandi"
    if match.get("durum") == "canli":
        return "canli"
    if (match.get("skorEv") is not None
            and elapsed >= timedelta(minutes=100)):
        return "oynandi"
    if elapsed >= timedelta(minutes=150):
        return "oynandi"
    return "canli"


def _norm_name(s):
    s = (s or "").replace("İ", "i").replace("I", "ı").lower().replace("ı", "i").replace("ş", "s").replace("ğ", "g")
    s = s.replace("ü", "u").replace("ö", "o").replace("ç", "c")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _detail_time_from_chunks(chunks):
    """Detay parçalarından maç başlangıç saatini çıkarır
    ("14:00") veya None: "Maç Başladı (14:00)" ya da
    "19 Aralık 2026 - 14:00" başlık satırı."""
    for c in chunks:
        m = re.search(r"Maç (?:Başladı|Başlangıcı) \((\d{1,2}):(\d{2})\)", c)
        if m:
            return "%02d:%02d" % (int(m.group(1)), int(m.group(2)))
    for c in chunks[:160]:
        m = re.search(r"\d{4} - (\d{1,2}):(\d{2})$", c)
        if m:
            return "%02d:%02d" % (int(m.group(1)), int(m.group(2)))
    return None


def parse_detail_time(html):
    parser = TextCollector()
    parser.feed(html)
    return _detail_time_from_chunks(parser.chunks)


def _detail_score_from_chunks(chunks, ev="", dep=""):
    """Detay parçalarından skoru çıkarır: (ev_gol, dep_gol)
    veya None. Sıra: 1) başlık alanındaki "X - Y" parçası
    (ev sahibi adının hemen çevresindeyse o), 2) olay
    akışındaki son skor eki "(X-Y)"."""
    head = chunks[:120]
    evn = _norm_name(ev)
    anchor = None
    if evn:
        for idx, c in enumerate(head):
            if evn and evn in _norm_name(c):
                anchor = idx
                break
    if anchor is not None:
        for c in head[anchor:anchor + 16]:
            m = SCORE_RE.match(c)
            if m:
                return int(m.group(1)), int(m.group(2))
    for c in head[:80]:
        m = SCORE_RE.match(c)
        if m:
            return int(m.group(1)), int(m.group(2))
    last = None
    for c in chunks:
        m = SCORE_SUFFIX_RE.search(c)
        if m:
            sm = re.search(r"\((\d+)-(\d+)\)", c)
            if sm:
                last = (int(sm.group(1)), int(sm.group(2)))
    return last


def parse_detail_score(html, ev="", dep=""):
    parser = TextCollector()
    parser.feed(html)
    return _detail_score_from_chunks(parser.chunks, ev, dep)


def score_from_events(events, ev="", dep=""):
    """Olay listesindeki gollerden skor türetir (kendi kalesine
    gol karşı takıma yazılır). Bir golün takımı iki takımdan
    biriyle eşleşmezse tahmin yapılmaz, None döner."""
    if not events:
        return None
    evn, depn = _norm_name(ev), _norm_name(dep)
    home = away = 0
    seen_goal = False
    for e in events:
        if e.get("tur") != "gol":
            continue
        seen_goal = True
        tn = _norm_name(e.get("takim"))
        is_home = bool(tn) and (tn == evn or tn in evn or evn in tn)
        is_away = bool(tn) and (tn == depn or tn in depn or depn in tn)
        if is_home == is_away:
            return None
        if "kendi kalesine" in (e.get("oyuncu") or ""):
            is_home = not is_home
        if is_home:
            home += 1
        else:
            away += 1
    if not seen_goal:
        return (0, 0)
    return (home, away)


def needs_detail(match, old_events, now):
    """Detay sayfası çekilmeli mi?
    - Fikstür canlı diyorsa çekilir.
    - Maç saati başlamış ama skor yoksa çekilir (skor detaydan
      alınır); skor gelene kadar 48 saat boyunca her çalışmada
      yeniden denenir.
    - Diğer durumlarda olay kuralı (needs_events) geçerlidir."""
    if match.get("durum") == "canli":
        return True
    if not match.get("saat"):
        return True
    start = match_start_dt(match)
    if start is not None and start <= now and match.get("skorEv") is None:
        if now - start < timedelta(hours=48):
            return True
    return needs_events(match, old_events)


def detail_priority(match, old_events, now):
    """Detay çekme önceliği: (kuşak, başlangıç anı); küçük önce.

    Kuşak 0: canlı maçlar.
    Kuşak 1: son 3 gün içinde bitmiş ama gol dakikaları eksik
    maçlar (en yeni önce). Eski birikim en eski önce sıralanınca
    40 detay sınırına takılıp bugünkü maçlara sıra hiç gelmiyordu
    (2026-12-26: 72 maçlık birikim, bugünkiler 62. sıradan sonra).
    Kuşak 2: başlamış ama skoru/saati eksik maçlar.
    Kuşak 3: daha eski, dakikası eksik bitmiş maçlar (en eski
    önce; birikim yeni maç yokken erir).
    Kuşak 4: diğer detay ihtiyaçları."""
    start = match_start_dt(match)
    ts = start.timestamp() if start else float("inf")
    if match.get("durum") == "canli":
        return (0, ts)
    started = start is not None and start <= now
    if started and match.get("skorEv") is not None \
            and needs_events(match, old_events):
        if now - start <= timedelta(days=3):
            return (1, -ts)
        return (3, ts)
    if started and (match.get("skorEv") is None or not match.get("saat")):
        return (2, ts)
    return (4, ts)


def load_old_data():
    try:
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_old():
    data = load_old_data()
    return {l.get("slug"): l for l in data.get("ligler", [])}



def fetch_fixture(slug, hafta=None):
    try:
        return parse_fixture(fetch_retry(_fixture_url(slug, hafta)))
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        # Bilinmeyen kupa/lig: diğer yol denenir (kupalar
        # /kupalar/, ligler /ligler/ altındadır). Başarılı
        # olursa kupa kümesi güncellenir; sonraki hafta/puan/
        # detay istekleri de doğru yolu kullanır.
        alt = "ligler" if _section(slug) == "kupalar" else "kupalar"
        result = parse_fixture(
            fetch_retry(_fixture_url(slug, hafta, section=alt)))
        if alt == "kupalar":
            CUP_SLUGS.add(slug)
        else:
            CUP_SLUGS.discard(slug)
        return result


def _rank(x):
    # Daha dolu kayıt kazanır: skorlu > skorsuz,
    # canlı > oynanacak, saatli > saatsiz
    return ((x.get("skorEv") is not None),
            x.get("durum") == "canli",
            bool(x.get("saat")),
            bool(x.get("_href")),
            bool(x.get("erteleme")))


def merge_matches(base, extra):
    by_key = {}
    for m in base:
        by_key[(m.get("tarih"), m.get("ev"), m.get("dep"))] = m
    for m in extra:
        k = (m.get("tarih"), m.get("ev"), m.get("dep"))
        cur = by_key.get(k)
        if cur is None or _rank(m) > _rank(cur):
            by_key[k] = m
    return sorted(by_key.values(),
                  key=lambda x: (x.get("tarih") or "", x.get("saat") or ""))

# --- Erteleme maçları (v217) ---
# Eski haftaya ait olup tarihi ileri alınmış maçlar güncel
# hafta ±1 taramasında görünmez. Her çalışmada hafta-2 her
# zaman, daha eski haftalardan ikisi dönüşümlü taranır;
# bulunan erteleme maçı eski kayıttan taşınarak korunur.
# KTFF erteleme programı haberleri de okunur (fikstür
# güncellenmeden önce yakalamak için).
ERTELEME_GECMIS_GUN = 2      # son 2 günün erteleme maçı da listede kalır
ERTELEME_HABER_GUN = 21      # haber listesinde geriye bakılan gün
ERTELEME_HABER_ENFAZLA = 3   # çalışmada okunan erteleme haberi
ERTELEME_GECMIS_MAC_GUN = 30  # oynanmamış geçmiş maçın listede kalma süresi
# Erteleme bilgisi alanları (v218): eski tarih, sebep ve KTFF
# haberi; kayıtlar arasında taşınırken korunur.
ERTELEME_FIELDS = ("ertelemeHafta", "eskiTarih", "ertelemeSebep",
                   "ertelemeHaber", "ertelemeHaberTarih",
                   "tarihBekleniyor", "ertelemeSebepArama")


def _copy_erteleme_fields(src, dst):
    for f in ERTELEME_FIELDS:
        if src.get(f) and not dst.get(f):
            dst[f] = src[f]


# Doğrulanmış erteleme bilgileri: KTFF/haber sitelerinde
# yazmayıp başka güvenilir kaynaktan doğrulanan eski
# tarih/sebep, yalnızca birebir eşleşen maça yazılır.
# Maç oynanınca başlıkta gösterilmez; farklı tarih/hafta
# eşleşmediği için başka maçı etkilemez.
ERTELEME_DOGRULANMIS_BILGI = (
    {
        "slug": "aksa-a2-1lig-166",
        "ev": "Mormenekşe GBSK",
        "dep": "Göçmenköy İYSK",
        "ertelemeHafta": 12,
        "tarih": "2026-12-26",
        "eskiTarih": "2026-11-29",
        # Kaynak: 29 Kasım 2026, Salih Eşref İle Spor
        # Gündemi paylaşımı ("olumsuz hava koşulları ve
        # etkili yağış nedeniyle oynanamadı").
        "ertelemeSebep": "Olumsuz hava koşulları ve etkili yağış",
    },
)


def apply_erteleme_dogrulanmis_bilgi(league_matches):
    """Doğrulanmış eski tarih/sebebi birebir eşleşen
    erteleme maçına yazar; yazılan maç sayısını döner."""
    applied = 0
    for bilgi in ERTELEME_DOGRULANMIS_BILGI:
        for m in league_matches.get(bilgi["slug"]) or []:
            if not m.get("erteleme"):
                continue
            if (_norm_name(m.get("ev")) != _norm_name(bilgi["ev"])
                    or _norm_name(m.get("dep"))
                    != _norm_name(bilgi["dep"])
                    or m.get("ertelemeHafta")
                    != bilgi["ertelemeHafta"]
                    or m.get("tarih") != bilgi["tarih"]):
                continue
            m["eskiTarih"] = bilgi["eskiTarih"]
            m["ertelemeSebep"] = bilgi["ertelemeSebep"]
            applied += 1
    return applied


def _erteleme_cutoff(now):
    return (now.date() - timedelta(days=ERTELEME_GECMIS_GUN)).isoformat()


def _recent_match(match, cutoff):
    return (match.get("tarih") or "") >= cutoff


def old_weeks_for_run(week, now):
    """Bu çalışmada taranacak eski haftalar.

    hafta-2 her çalışmada taranır (erteleme en çok yakın
    haftalardan olur). Daha eski haftalardan ikisi, 5
    dakikalık zaman dilimine göre dönüşümlü seçilir; böylece
    her eski hafta en geç yaklaşık bir saat içinde bir kez
    taranır ama KTFF'ye her çalışmada bütün haftalar
    sorulmaz."""
    if not week or week < 3:
        return []
    weeks = [week - 2]
    pool = list(range(1, week - 2))          # 1 .. hafta-3
    if len(pool) <= 2:
        weeks.extend(pool)
    else:
        slot = int(now.timestamp() // 300)   # 5 dakikalık dilim
        start = (slot * 2) % len(pool)
        weeks.extend(pool[(start + i) % len(pool)] for i in range(2))
    return weeks


def fetch_old_week_erteleme(slug, week, cutoff):
    """Eski hafta sayfasındaki güncel/ileri tarihli maçlar.

    Eski haftanın normal maçları geçmiş tarihlidir; tarihi
    son 2 gün içinde ya da ileri olan maç, tarihi ileri
    alınmış erteleme maçıdır. Yalnızca onlar işaretlenip
    döndürülür, oynanmış eski maçlar listeye girmez."""
    _, matches = fetch_fixture(slug, week)
    out = []
    for m in matches:
        if _recent_match(m, cutoff):
            m = dict(m)
            m["erteleme"] = True
            m["ertelemeHafta"] = week
            out.append(m)
    return out


def _league_slug_for_name(text, leagues):
    """Metindeki lig adını bilinen liglerden birine eşler.

    Tam eşleşme önce; olmazsa metinde geçen en uzun lig adı
    kazanır (örn. "AKSA A2 1.Lig" içinde "AKSA 1.Lig"
    geçmez, yanlış lig seçilmez)."""
    norm = _norm_name(text)
    if not norm:
        return None
    best = None
    for name, slug in leagues:
        ln = _norm_name(name)
        if ln == norm:
            return slug
        if ln and ln in norm:
            if best is None or len(ln) > best[0]:
                best = (len(ln), slug)
    return best[1] if best else None


_NEWS_HEAD_RE = re.compile(
    r"^(.{3,70}?)\s*-\s*(\d{1,2})\s+(" + "|".join(MONTHS) +
    r")\s+(\d{4})(?:\s*-\s*Saat\s*(\d{1,2})[.:](\d{2}))?\s*$")
_NEWS_VENUE_RE = re.compile(
    r"^(.+?(?:Stadı|Sahası|Stadyumu)):\s*(.+?)\s+-\s+(.+?)$")
_NEWS_WHEN_RE = re.compile(
    r"(\d{1,2})\s+(" + "|".join(MONTHS) +
    r")\s+(\d{4})\s+tarihinde\s+saat\s*(\d{1,2})[.:](\d{2})")
_NEWS_WEEK_RE = re.compile(r"(\d{1,2})\s*\.\s*haftada", re.IGNORECASE)


_NEWS_REASON_PHRASES = (
    "futbol oynamaya elverişsiz hava ve saha koşulları",
    "elverişsiz hava ve saha koşulları",
    "olumsuz hava koşulları ve etkili yağış",
    "elverişsiz hava koşulları",
    "olumsuz hava koşulları",
    "etkili yağış",
    "yoğun yağış",
    "hava koşulları",
    "saha koşulları",
    "bayram tatili",
    "genel seçim",
    "seçimler",
)


def _news_reason(joined):
    """Haberde açıkça yazan erteleme sebebini çıkarır.

    Yalnızca bilinen sebep ifadeleri ya da "... sebebiyle/
    nedeniyle/dolayısıyla oynanamayan" kalıbı kabul edilir;
    sebep yazmıyorsa None döner (uydurulmaz)."""
    low = joined.lower()
    for phrase in _NEWS_REASON_PHRASES:
        if phrase in low:
            return phrase[0].upper() + phrase[1:]
    m = re.search(r"([^.]{3,80}?)\s+(?:sebebiyle|nedeniyle|"
                  r"dolayısıyla)\s+(?:oynanamayan|oynanamadı|"
                  r"ertelendi)", joined, re.IGNORECASE)
    if m:
        reason = m.group(1).strip(" ,;:")
        if any(k in reason.lower() for k in
               ("hava", "saha", "yağış", "bayram", "zemin",
                "seçim", "kar", "sis", "fırtına")):
            return reason[0].upper() + reason[1:]
    return None


def parse_erteleme_news(html, title, leagues, cutoff,
                        haber_tarih=None):
    """Erteleme programı haberinden maçları çıkarır.

    Beklenen biçim (24.12.2026 haberi):
      "AKSA A2 1.Lig - 26 Aralık 2026 - Saat 14.00"
      "Mormenekşe Cemal Balses Stadı: Mormenekşe GBSK - Göçmenköy İYSK"
    Başlık satırı yoksa lig adı haber başlığından, tarih/saat
    gövdedeki "... tarihinde saat ..." cümlesinden alınır.
    Lig, tarih ya da takım adları kesinleşmezse maç
    eklenmez (sahte maç üretilmez); o maçı eski hafta
    taraması yakalar. Dönüş: {slug: [maç, ...]}"""
    parser = TextCollector()
    parser.feed(html)
    chunks = parser.chunks
    joined = " ".join(chunks)
    # Hafta bilgisi gövdede geçiyorsa ("12.haftada oynanması
    # gereken ...") sırayla maçlara dağıtılır; sayısı maç
    # sayısıyla tutmazsa hafta yazılmaz (uydurulmaz).
    week_hints = [int(w) for w in _NEWS_WEEK_RE.findall(joined)]
    sebep = _news_reason(joined)
    slug = _league_slug_for_name(title, leagues)
    tarih = saat = ""
    wm = _NEWS_WHEN_RE.search(joined)
    if wm:
        tarih = "%04d-%02d-%02d" % (int(wm.group(3)),
                                    MONTHS[wm.group(2)],
                                    int(wm.group(1)))
        saat = "%02d:%02d" % (int(wm.group(4)), int(wm.group(5)))
    found = {}
    order = []
    for chunk in chunks:
        hm = _NEWS_HEAD_RE.match(chunk)
        if hm:
            head_slug = _league_slug_for_name(hm.group(1), leagues)
            if head_slug:
                slug = head_slug
                tarih = "%04d-%02d-%02d" % (int(hm.group(4)),
                                            MONTHS[hm.group(3)],
                                            int(hm.group(2)))
                if hm.group(5):
                    saat = "%02d:%02d" % (int(hm.group(5)),
                                          int(hm.group(6)))
            continue
        vm = _NEWS_VENUE_RE.match(chunk)
        if not vm or not slug or not tarih:
            continue
        venue = vm.group(1).strip()
        home = vm.group(2).strip()
        away = vm.group(3).strip()
        sm = re.search(r"\(Saat\s*(\d{1,2})[.:](\d{2})\)\s*$", away)
        match_saat = saat
        if sm:
            match_saat = "%02d:%02d" % (int(sm.group(1)),
                                        int(sm.group(2)))
            away = away[:sm.start()].strip()
        if (len(home) > 60 or len(away) > 60
                or not _valid_team_name(home)
                or not _valid_team_name(away)
                or tarih < cutoff):
            continue
        match = {
            "tarih": tarih,
            "saat": match_saat,
            "ev": home,
            "dep": away,
            "saha": venue,
            "skorEv": None,
            "skorDep": None,
            "durum": "oynanacak",
            "_href": None,
            "erteleme": True,
        }
        if sebep:
            match["ertelemeSebep"] = sebep
        if title:
            match["ertelemeHaber"] = title
        if haber_tarih:
            match["ertelemeHaberTarih"] = haber_tarih
        key = (slug, tarih, home, away)
        if key not in found:
            found[key] = match
            order.append((slug, match))
    if len(week_hints) == len(order):
        for (_slug, match), wk in zip(order, week_hints):
            match["ertelemeHafta"] = wk
    out = {}
    for slug_key, match in order:
        out.setdefault(slug_key, []).append(match)
    return out


def fetch_erteleme_news(leagues, now, cutoff):
    """KTFF haber listesindeki erteleme programı haberleri.

    Son 21 günün, başlığında "erteleme" geçen en fazla 3
    haberi okunur. Liste ya da haber çekilemezse boş sözlük
    döner; çalışma düşmez."""
    try:
        html = fetch_retry(BASE + "/haberler")
    except Exception as e:
        print("Haber listesi alınamadı (%s); erteleme haberi "
              "atlandı." % _err_text(e))
        return {}
    parser = TextCollector()
    parser.feed(html)
    chunks = parser.chunks
    # Başlık parçasının hemen öncesindeki "KATEGORİ gg.aa.yyyy"
    # parçasından haber tarihi bulunur.
    title_dates = {}
    for i, chunk in enumerate(chunks):
        dm = re.search(r"(\d{2})\.(\d{2})\.(\d{4})\s*$", chunk)
        if dm and i + 1 < len(chunks):
            title_dates.setdefault(
                chunks[i + 1],
                "%s-%s-%s" % (dm.group(3), dm.group(2), dm.group(1)))
    news_cutoff = (now.date()
                   - timedelta(days=ERTELEME_HABER_GUN)).isoformat()
    seen = set()
    items = []
    for href, text, _heading in parser.links:
        if "/haber/" not in href or "erteleme" not in _norm_name(text):
            continue
        url = href if href.startswith("http") else BASE + href
        if url in seen:
            continue
        seen.add(url)
        date = title_dates.get(text)
        if date and date < news_cutoff:
            continue
        items.append((url, text, date))
        if len(items) >= ERTELEME_HABER_ENFAZLA:
            break
    out = {}
    for url, title, date in items:
        try:
            article = fetch_retry(url)
        except Exception as e:
            print("Erteleme haberi alınamadı: %s (%s)"
                  % (title, _err_text(e)))
            continue
        parsed = parse_erteleme_news(article, title, leagues,
                                     cutoff, haber_tarih=date)
        total = sum(len(v) for v in parsed.values())
        print("Erteleme haberi okundu: %s — %d maç" % (title, total))
        for slug, matches in parsed.items():
            out.setdefault(slug, []).extend(matches)
    return out


# --- Erteleme sebebi: haber siteleri (v220) ---
# KTFF birincil kaynaktır; sebep KTFF haberinde yazmıyorsa
# KKTC spor haber sitelerinin herkese açık WordPress arama
# ucuna bakılır (hesap/anahtar gerekmez). Yalnızca sebep
# (ve açıkça belliyse eski tarih) alınır; emin olunamazsa
# boş bırakılır, sebep uydurulmaz.
SEBEP_HABER_SITELER = (
    ("Radyo Futbol", "https://radyofutbol.net"),
    ("Tribün Kıbrıs", "https://tribunkibris.com"),
    ("Nmedya Kıbrıs", "https://nmedyakibris.com"),
)
SEBEP_MAC_ENFAZLA = 3        # çalışmada sebep aranan maç
SEBEP_TEKRAR_SAAT = 12       # bulunamazsa yeniden arama aralığı

_TEAM_SUFFIX = {"sk", "tsk", "gbsk", "iysk", "kosk", "dsk", "gsk",
                "ak", "ysk", "tbs", "tbs k", "spor", "kulubu"}


def _team_core(name):
    """Takım adının çekirdeği: sondaki kulüp kısaltmaları
    atılır ("Mormenekşe GBSK" -> "Mormenekşe"). Haber
    aramasında ve eşleşme korumasında kullanılır."""
    words = (name or "").split()
    while len(words) > 1 and _norm_name(words[-1]) in _TEAM_SUFFIX:
        words.pop()
    return " ".join(words)


def _html_text(html):
    parser = TextCollector()
    try:
        parser.feed(html or "")
    except Exception:
        return re.sub(r"<[^>]+>", " ", html or "")
    return " ".join(parser.chunks)


def _sebep_from_article(text, ev, dep):
    """Haber metninden bu maçın erteleme sebebini çıkarır.

    Koruma: iki takımın çekirdek adı da metinde geçmeli ve
    metin ertelemeden söz etmeli; yoksa None (yanlış maçın
    sebebi yazılmaz)."""
    norm = _norm_name(text)
    if not any(k in norm for k in
               ("ertel", "oynanamadi", "oynanamayan")):
        return None
    if (_norm_name(_team_core(ev)) not in norm
            or _norm_name(_team_core(dep)) not in norm):
        return None
    return _news_reason(text)


def _search_sebep_site(base, ev, dep):
    """Bir haber sitesinde maçın erteleme haberini arar.

    Dönüş: (sebep, haber_tarihi, metin) ya da None. Site
    engellerse/çökerse hata yükselir, çağıran sessizce
    atlar."""
    query = "%s %s ertelendi" % (_team_core(ev), _team_core(dep))
    url = (base + "/wp-json/wp/v2/posts?search="
           + urllib.parse.quote(query)
           + "&per_page=5&_fields=date,link,title,content")
    posts = json.loads(fetch(url, referer=base + "/"))
    if not isinstance(posts, list):
        return None
    for post in posts:
        if not isinstance(post, dict):
            continue
        title = _html_text((post.get("title") or {}).get("rendered"))
        body = _html_text((post.get("content") or {}).get("rendered"))
        text = (title + " " + body).strip()
        sebep = _sebep_from_article(text, ev, dep)
        if sebep:
            return sebep, (post.get("date") or "")[:10], text
    return None


def apply_erteleme_sebep_haber(league_matches, now):
    """Sebebi bilinmeyen erteleme maçları için haber
    sitelerine bakar.

    Çalışmada en fazla SEBEP_MAC_ENFAZLA maç, maç başına en
    fazla len(SEBEP_HABER_SITELER) istek. Sebep bulununca
    saklanır ve bir daha aranmaz; bulunamazsa arama zamanı
    işaretlenir, SEBEP_TEKRAR_SAAT dolmadan tekrar
    sorulmaz. Oynanmış maç atlanır."""
    pending = []
    for matches in league_matches.values():
        for m in matches or []:
            if not m.get("erteleme") or m.get("ertelemeSebep"):
                continue
            if m.get("durum") == "oynandi" or m.get("skorEv") is not None:
                continue
            last = m.get("ertelemeSebepArama") or ""
            try:
                last_dt = datetime.fromisoformat(last)
            except ValueError:
                last_dt = None
            if (last_dt is not None
                    and now - last_dt < timedelta(
                        hours=SEBEP_TEKRAR_SAAT)):
                continue
            pending.append(m)
    if not pending:
        return 0
    # Dönüşümlü seçim: çok maç varsa her çalışmada sıradaki
    # dilim aranır, hiçbiri aç kalmaz.
    slot = int(now.timestamp() // 300)
    start = (slot * SEBEP_MAC_ENFAZLA) % len(pending)
    chosen = [pending[(start + i) % len(pending)]
              for i in range(min(SEBEP_MAC_ENFAZLA, len(pending)))]
    found = 0
    for m in chosen:
        m["ertelemeSebepArama"] = now.isoformat(timespec="seconds")
        for site_name, base in SEBEP_HABER_SITELER:
            try:
                result = _search_sebep_site(base, m.get("ev"),
                                            m.get("dep"))
            except Exception as e:
                print("Sebep araması atlandı: %s (%s)"
                      % (site_name, _err_text(e)))
                continue
            if not result:
                continue
            sebep, haber_tarih, text = result
            m["ertelemeSebep"] = sebep
            found += 1
            print("Erteleme sebebi bulundu (%s): %s - %s: %s"
                  % (site_name, m.get("ev"), m.get("dep"), sebep))
            # Eski tarih: haber "bugün oynanması gereken ...
            # oynanamadı/ertelendi" diyorsa ve haber tarihi
            # maçın yeni tarihinden önceyse eski tarihtir.
            norm = _norm_name(text)
            if (not m.get("eskiTarih") and haber_tarih
                    and haber_tarih < (m.get("tarih") or "9999")
                    and "bugun" in norm
                    and ("oynanamadi" in norm
                         or "ertelendi" in norm)):
                m["eskiTarih"] = haber_tarih
            break
    return found


def merge_erteleme(league_matches, extra_by_slug):
    """Erteleme maçlarını lig listelerine tekilleştirerek ekler.

    Aynı maç fikstürde de varsa fikstür kaydı kalır ama
    erteleme işareti ve hafta bilgisi üzerine yazılır."""
    added = 0
    for slug, extra in (extra_by_slug or {}).items():
        if not extra:
            continue
        # Fikstürü bu çalışmada çekilemeyen lig atlanır: o
        # ligin eski kaydı bütün olarak korunur, yalnızca
        # erteleme maçıyla ezilmez.
        if not league_matches.get(slug):
            continue
        base = league_matches.get(slug) or []
        by_key = {(m.get("tarih"), m.get("ev"), m.get("dep")): m
                  for m in base}
        for m in extra:
            key = (m.get("tarih"), m.get("ev"), m.get("dep"))
            cur = by_key.get(key)
            if cur is not None:
                cur["erteleme"] = True
                _copy_erteleme_fields(m, cur)
                if not cur.get("saha") and m.get("saha"):
                    cur["saha"] = m["saha"]
            else:
                base.append(m)
                by_key[key] = m
                added += 1
        league_matches[slug] = sorted(
            base, key=lambda x: (x.get("tarih") or "",
                                 x.get("saat") or ""))
    return added


def carry_forward_erteleme(old, league_matches, cutoff):
    """Önceki kayıttaki erteleme maçlarını korur.

    Dönüşümlü tarama o eski haftaya bu çalışmada gelmemiş
    olabilir; tarihi geçmemiş erteleme maçı listeden
    düşmez. Aynı takımların maçı yeni tarihte geldiyse eski
    kayıt taşınmaz (tarih değişikliği kazanır)."""
    extra = {}
    for slug, league in (old or {}).items():
        current = league_matches.get(slug) or []
        pairs = {(_norm_name(m.get("ev")), _norm_name(m.get("dep")))
                 for m in current}
        for om in league.get("maclar", []):
            if not om.get("erteleme") or not _recent_match(om, cutoff):
                continue
            if (_norm_name(om.get("ev")),
                    _norm_name(om.get("dep"))) in pairs:
                # Maç listede; işaret/hafta bilgisi eksikse tamamla
                for m in current:
                    if (_norm_name(m.get("ev")) == _norm_name(om.get("ev"))
                            and _norm_name(m.get("dep"))
                            == _norm_name(om.get("dep"))):
                        m["erteleme"] = True
                        _copy_erteleme_fields(om, m)
                continue
            carried = {k: v for k, v in om.items()
                       if not k.startswith("_")}
            carried["_href"] = om.get("detay")
            extra.setdefault(slug, []).append(carried)
    return merge_erteleme(league_matches, extra)


def apply_erteleme_history(old, league_matches, now):
    """Eski tarihi saklar, oynanmamış geçmiş maçı korur (v218).

    - Aynı takımların maçı eski kayıtta daha erken tarihteyse
      o tarih "eskiTarih" olur; maç erteleme işaretlenir.
    - Tarihi geçmiş (en az 2 gün), skoru olmayan maç
      oynanmamış sayılır: "tarihBekleniyor" ile Erteleme
      Maçları başlığında kalır. Fikstürden düşmüşse eski
      kayıttan geri eklenir (son 30 gün).
    Fikstürü çekilemeyen lige dokunulmaz."""
    today = now.date()
    past_limit = (today - timedelta(
        days=ERTELEME_GECMIS_MAC_GUN)).isoformat()
    settled = (today - timedelta(
        days=ERTELEME_GECMIS_GUN)).isoformat()
    added = 0
    for slug, current in league_matches.items():
        if not current:
            continue
        old_matches = (old.get(slug) or {}).get("maclar", [])
        old_by_pair = {}
        for om in old_matches:
            key = (_norm_name(om.get("ev")),
                   _norm_name(om.get("dep")))
            old_by_pair.setdefault(key, []).append(om)
        current_pairs = set()
        for m in current:
            key = (_norm_name(m.get("ev")),
                   _norm_name(m.get("dep")))
            current_pairs.add(key)
            for om in old_by_pair.get(key, []):
                _copy_erteleme_fields(om, m)
                if (om.get("tarih") and m.get("tarih")
                        and om["tarih"] < m["tarih"]
                        and om.get("skorEv") is None):
                    if not m.get("eskiTarih"):
                        m["eskiTarih"] = (om.get("eskiTarih")
                                          or om["tarih"])
                    m["erteleme"] = True
                    m.pop("tarihBekleniyor", None)
            # Fikstürde duran ama tarihi geçmiş skorsuz maç
            if (m.get("tarih") and m["tarih"] <= settled
                    and m.get("skorEv") is None
                    and m.get("durum") != "canli"):
                m["erteleme"] = True
                m["tarihBekleniyor"] = True
                if not m.get("eskiTarih"):
                    m["eskiTarih"] = m["tarih"]
        # Fikstürden düşmüş oynanmamış geçmiş maçlar
        for om in old_matches:
            key = (_norm_name(om.get("ev")),
                   _norm_name(om.get("dep")))
            if key in current_pairs:
                continue
            if (not om.get("tarih")
                    or om["tarih"] > settled
                    or om["tarih"] < past_limit
                    or om.get("skorEv") is not None
                    or om.get("durum") == "canli"):
                continue
            carried = {k: v for k, v in om.items()
                       if not k.startswith("_")}
            carried["_href"] = om.get("detay")
            carried["erteleme"] = True
            carried["tarihBekleniyor"] = True
            if not carried.get("eskiTarih"):
                carried["eskiTarih"] = om["tarih"]
            current.append(carried)
            current_pairs.add(key)
            added += 1
        current.sort(key=lambda x: (x.get("tarih") or "",
                                    x.get("saat") or ""))
    return added



def _fetch_detail_urllib(match, durl, referer=None):
    """Detay sayfasını nazik urllib yoluyla çeker.

    403 alınırsa beklemeden hata yükselir ve kanal zinciri
    sıradaki kanala geçer (eskiden 20 sn beklenip yeniden
    deneniyordu; her maçta bu bekleme bütçeyi bitiriyordu,
    2026-12-26). Diğer hatalarda ?tab=summary yedeği denenir."""
    try:
        return fetch_detail(durl, referer=referer)
    except urllib.error.HTTPError as e:
        if e.code == 403:
            raise
        sep = "&" if "?" in durl else "?"
        return fetch_detail(durl + sep + "tab=summary",
                            referer=referer)
    except Exception:
        sep = "&" if "?" in durl else "?"
        return fetch_detail(durl + sep + "tab=summary",
                            referer=referer)


def _looks_like_detail(chunks, match):
    """Gelen içerik bu maçın detay sayfası gibi mi görünüyor?
    Aracı kanallar hata/engel sayfasını 200 ile döndürebilir;
    takım adı veya "Maç Başladı" işareti yoksa içerik detay
    sayılmaz."""
    text = " ".join(chunks)
    if "Maç Başladı" in text or "MAÇ BAŞLADI" in text:
        return True
    norm = _norm_name(text)
    for key in ("ev", "dep"):
        name = _norm_name(match.get(key))
        if name and name in norm:
            return True
    return False


def _updates_from_chunks(match, chunks, raw_len):
    """Detay parçalarından saat/skor/olay güncellemeleri çıkarır
    (HTML ve markdown kanalları ortak kullanır)."""
    upd = {"_detail_ok": _looks_like_detail(chunks, match)}
    if not match.get("saat"):
        dtm = _detail_time_from_chunks(chunks)
        if dtm:
            upd["saat"] = dtm
    skor_ev, skor_dep = match.get("skorEv"), match.get("skorDep")
    if skor_ev is None:
        sc = _detail_score_from_chunks(chunks, match.get("ev"),
                                       match.get("dep"))
        if sc:
            skor_ev, skor_dep = sc
    evs = _events_from_chunks(chunks)
    if skor_ev is None and evs:
        sc = score_from_events(evs, match.get("ev"), match.get("dep"))
        if sc:
            skor_ev, skor_dep = sc
    if skor_ev is not None and match.get("skorEv") is None:
        upd["skorEv"], upd["skorDep"] = skor_ev, skor_dep
    if evs:
        upd["olaylar"] = evs
    else:
        # Tanı: içerik geldi ama olay çıkmadıysa sebep
        # günlükten okunabilsin (uzunluk + ilk 200 karakter;
        # kişisel veri içermez).
        upd["_diag"] = (raw_len, " ".join(chunks)[:200])
    return upd


def _updates_from_html(match, dhtml):
    parser = TextCollector()
    parser.feed(dhtml)
    return _updates_from_chunks(match, parser.chunks, len(dhtml))


def _acceptable(match, upd):
    """Kanal sonucu kabul edilir mi? Gol olayları skoru
    karşılamıyorsa kabul edilmez, sıradaki kanal denenir;
    hiçbiri karşılamazsa eski olaylar korunur (ana akış
    olayları yalnızca kabul edilen sonuçla değiştirir)."""
    evs = upd.get("olaylar")
    skor_ev = upd.get("skorEv", match.get("skorEv"))
    skor_dep = upd.get("skorDep", match.get("skorDep"))
    total = (skor_ev or 0) + (skor_dep or 0)
    if evs:
        if total > 0 and goal_dk_coverage(evs) < total:
            return False
        return True
    # Olay yok: gollü maçta kabul edilmez.
    if total > 0:
        return False
    if not upd.get("_detail_ok"):
        return False
    if match.get("durum") == "canli":
        # Canlı 0-0: detay sayfası geldiyse kabul; canlı maç
        # her çalışmada yeniden çekilir.
        return True
    if upd.get("skorEv") is not None or upd.get("saat"):
        return True
    # Bitmiş 0-0: detay sayfası geldiyse olay yokluğu geçerli.
    return skor_ev is not None


# --- Detay kanalları (v37) ---
# KTFF detay sayfaları GitHub ortamından doğrudan isteğe 403
# verebiliyor. Her detay sırayla kanallardan denenir; ilk
# kabul edilen sonuçta durulur. Kanallar arası bekleme
# _detail_throttle ile 1,5 sn'dir. Bir kanal üst üste 3
# detayda kabul edilen sonuç vermezse o çalışmada atlanır
# (hız koruma); başarılı kanalın sayacı sıfırlanır.
_channel_fail = {}
_channel_off = set()


def _http_get(url, timeout=20):
    """Aracı kanal isteği: (HTTP kodu, metin, hata) döndürür.
    Hata durumunda kod 0 olur; HTTP hatasında gövde boştur."""
    _detail_throttle()
    headers = {
        "User-Agent": HEADERS["User-Agent"],
        "Accept": "*/*",
        "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip",
    }
    req = urllib.request.Request(url, headers=headers)
    try:
        with _opener_lock:
            resp = _opener.open(req, timeout=timeout)
        with resp:
            raw = resp.read()
            code = resp.status
            encoding = (resp.headers.get("Content-Encoding") or "").lower()
    except urllib.error.HTTPError as e:
        return e.code, "", None
    except Exception as e:
        return 0, "", _err_text(e)
    if encoding == "gzip" or raw[:2] == b"\x1f\x8b":
        try:
            raw = gzip.decompress(raw)
        except Exception:
            pass
    return code, raw.decode("utf-8", errors="replace"), None


def _ch_urllib(match, durl, referer):
    try:
        html = _fetch_detail_urllib(match, durl, referer=referer)
        return 200, _updates_from_html(match, html)
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception as e:
        return 0, {"_err": _err_text(e)}


# curl_cffi (v37): KTFF gezinme isteklerini kabul edip
# fetch tipi istekleri engelliyor olabilir. curl_cffi, Chrome
# tarayıcı parmak iziyle (TLS + HTTP/2) ve gezinme
# başlıklarıyla istek atar. Kurulum başarısız olursa içe
# aktarma boş kalır ve kanal zincirde sessizce atlanır;
# çalışma düşmez.
try:
    from curl_cffi import requests as _curl_requests
except Exception:
    _curl_requests = None

_curl_sess = None


def _curl_session():
    """curl_cffi oturumu: fikstür çekimlerinden gelen çerezler
    urllib kavanozundan aktarılır; oturum detaylar arasında
    korunur (çerez oturumu)."""
    global _curl_sess
    if _curl_sess is not None:
        return _curl_sess
    sess = None
    last = None
    for imp in ("chrome131", "chrome"):
        try:
            sess = _curl_requests.Session(impersonate=imp)
            break
        except Exception as e:
            last = e
    if sess is None:
        raise RuntimeError("curl_cffi oturumu açılamadı: %s" % last)
    for c in _cookie_jar:
        try:
            sess.cookies.set(c.name, c.value,
                             domain=c.domain or "ktff.org",
                             path=c.path or "/")
        except Exception:
            pass
    _curl_sess = sess
    return sess


def _ch_curlcffi(match, durl, referer):
    """Detayı Chrome parmak izi + gezinme başlıklarıyla çeker.

    Referer lig fikstürüdür (bağlantıya tıklama benzetimi);
    bu yüzden Sec-Fetch-Site, referer varken same-origin,
    yokken none olur. 403/engelde yenileme yapılmaz, kanal
    başarısız sayılır ve zincir sıradaki kanala geçer."""
    if _curl_requests is None:
        return 0, {"_err": "curl_cffi yok"}
    _detail_throttle()
    headers = {
        "User-Agent": HEADERS["User-Agent"],
        "Accept": ("text/html,application/xhtml+xml,"
                   "application/xml;q=0.9,image/avif,image/webp,"
                   "*/*;q=0.8"),
        "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin" if referer else "none",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
    }
    if referer:
        headers["Referer"] = referer
    try:
        resp = _curl_session().get(durl, headers=headers,
                                   timeout=25, allow_redirects=True)
    except Exception as e:
        return 0, {"_err": _err_text(e)}
    code = resp.status_code
    if code != 200:
        return code, {}
    return code, _updates_from_html(match, resp.text)


def _ch_aktarim(match, durl, referer):
    """Caner'in Cloudflare Worker aktarımı: detay HTML'i
    Worker üzerinden gelir (aktarim/worker.js). Worker
    KTFF'nin gerçek durumunu X-Kaynak-Durum başlığında
    verir; gövde engel sayfasıysa olay çıkmaz ve zincir
    sıradaki kanala geçer."""
    url = (AKTARIM_ADRES + "?u=" + urllib.parse.quote(durl, safe="")
           + "&k=" + urllib.parse.quote(AKTARIM_ANAHTAR, safe=""))
    return _proxy_html(url, match)


def _ch_jina(match, durl, referer):
    code, text, err = _http_get("https://r.jina.ai/" + durl, timeout=30)
    if not text:
        return code, ({"_err": err} if err else {})
    chunks = _chunks_from_markdown(text)
    return code, _updates_from_chunks(match, chunks, len(text))


def _proxy_html(url, match):
    code, text, err = _http_get(url, timeout=25)
    if not text:
        return code, ({"_err": err} if err else {})
    return code, _updates_from_html(match, text)


def _ch_allorigins(match, durl, referer):
    url = ("https://api.allorigins.win/raw?url="
           + urllib.parse.quote(durl, safe=""))
    return _proxy_html(url, match)


def _ch_codetabs(match, durl, referer):
    return _proxy_html("https://api.codetabs.com/v1/proxy?quest=" + durl,
                       match)


def _ch_corsproxy(match, durl, referer):
    url = ("https://corsproxy.io/?url="
           + urllib.parse.quote(durl, safe=""))
    return _proxy_html(url, match)


def _ch_browser(match, durl, referer):
    try:
        html = fetch_detail_browser(durl, referer=referer, match=match)
        return 200, _updates_from_html(match, html)
    except Exception as e:
        m = re.search(r"HTTP (\d{3})", str(e))
        return (int(m.group(1)) if m else 0), {"_err": _err_text(e)}


# Tarayıcı, herkese açık aracılardan önce denenir: aracılar
# 2026-12-26 kontrolünde 401/521/"Just a moment" veriyordu ve
# her maçta tek tek denenmeleri süre bütçesini bitirip
# tarayıcıya sıra bırakmıyordu.
_CHANNELS = [
    ("urllib", _ch_urllib),
    ("curl_cffi", _ch_curlcffi),
    ("tarayıcı", _ch_browser),
    ("jina", _ch_jina),
    ("allorigins", _ch_allorigins),
    ("codetabs", _ch_codetabs),
    ("corsproxy", _ch_corsproxy),
]
# Aktarım ayarlıysa curl_cffi'nin hemen arkasına girer:
# Caner'in kendi Worker'ı herkese açık aracılardan önce
# denenir. Ayar boşsa kanal zincire hiç girmez.
if AKTARIM_ADRES and AKTARIM_ANAHTAR:
    _CHANNELS.insert(2, ("aktarim", _ch_aktarim))


def fetch_detail_updates(match, href, referer=None):
    """Detay sayfasından saat/skor/olay güncellemelerini döndürür.

    Kanal zinciri (v37): urllib → curl_cffi →
    aktarim (ayarlıysa) → jina → allorigins → codetabs →
    corsproxy → tarayıcı.
    Her kanal denemesi
    "Kanal <ad>: HTTP <kod> / olay <n>" satırıyla günlüğe
    yazılır; ilk kabul edilen sonuçta durulur ve kanal adı
    upd["_yol"] ile döner. Hiçbir kanal kabul edilmezse
    saat/skor taşıyan kısmi sonuç (olaysız) döner; o da
    yoksa hata yükselir, maç bir sonraki çalışmaya kalır,
    çalışma düşmez."""
    durl = href if href.startswith("http") else BASE + href
    best = {}
    errors = []
    for name, fn in _CHANNELS:
        if name in _channel_off:
            continue
        need = 30 if name == "tarayıcı" else 15
        if time_left() < need:
            print("Süre bütçesi %s kanalına yetmiyor; "
                  "sonraki çalışmaya bırakıldı: %s - %s"
                  % (name, match.get("ev"), match.get("dep")))
            break
        code, upd = fn(match, durl, referer)
        evs = upd.get("olaylar") or []
        err = upd.get("_err")
        print("Kanal %s: HTTP %s / olay %d%s"
              % (name, code, len(evs),
                 (" (%s)" % err) if err else ""))
        if _acceptable(match, upd):
            _channel_fail[name] = 0
            upd["_yol"] = name
            for k in ("saat", "skorEv", "skorDep"):
                if upd.get(k) is None and best.get(k) is not None:
                    upd[k] = best[k]
            return upd
        _channel_fail[name] = _channel_fail.get(name, 0) + 1
        # Kesin engel kodu (401/403/521) tek seferde kanalı
        # bu çalışmada kapatır; her maçta yeniden denemek
        # bütçeyi yakıyordu (2026-12-26).
        if code in (401, 403, 521) or _channel_fail[name] >= 3:
            _channel_off.add(name)
            print("Kanal %s bu çalışmada atlanıyor "
                  "(HTTP %s)" % (name, code))
        errors.append("%s: HTTP %s" % (name, code))
        # Kabul edilmeyen kanalın saat/skor bilgisi saklanır;
        # olayları kabul edilmez, eski olaylar korunur.
        for k in ("saat", "skorEv", "skorDep"):
            if upd.get(k) is not None and best.get(k) is None:
                best[k] = upd[k]
        if upd.get("_diag") and not best.get("_diag"):
            best["_diag"] = upd["_diag"]
    if best:
        return best
    raise RuntimeError("; ".join(errors) or "kanal yok")


# --- Takım armaları (v41) ---
# KTFF resim adresleri telefonda doğrudan istekte 403
# veriyor; armalar depoya indirilip yerel yoldan sunulur.
# Takım->arma eşlemesi tüm liglerden ve puan tablolarından
# doldurulur: U17 Bölgesel gibi fikstür sayfasından arma
# adresi çekilemeyen liglerdeki takımlar, büyükler
# liglerindeki maçlarından eşlenir. Kaynak adres değişirse
# arma yeniden indirilir; indirilemezse eski yerel dosya
# korunur ve durum günlüğe yazılır. Kaynak eşlemesi
# armalar/kaynak.json dosyasında saklanır.


def _team_slug(name):
    return _norm_name(name).replace(" ", "-") or "takim"


def _img_ext(data, url="", content_type=""):
    """Resim baytlarından uzantı çıkarır; resim değilse None."""
    if not data or len(data) < 200:
        return None
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    head = data[:512].lstrip().lower()
    if head.startswith(b"<?xml") or head.startswith(b"<svg"):
        return ".svg"
    ct = (content_type or "").lower()
    for ext, key in ((".webp", "webp"), (".png", "png"),
                     (".jpg", "jpeg"), (".gif", "gif"),
                     (".svg", "svg")):
        if key in ct:
            return ext
    m = re.search(r"\.(webp|png|jpe?g|gif|svg)(?:\?|$)",
                  (url or "").lower())
    if m:
        return "." + ("jpg" if m.group(1).startswith("jp") else m.group(1))
    return None


def _http_get_bytes(url, headers=None, timeout=25):
    _throttle()
    hdrs = {"User-Agent": HEADERS["User-Agent"], "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with _opener_lock:
            resp = _opener.open(req, timeout=timeout)
        with resp:
            return resp.status, resp.read(), \
                resp.headers.get("Content-Type") or ""
    except urllib.error.HTTPError as e:
        return e.code, b"", ""
    except Exception:
        return 0, b"", ""


_ARMA_HEADERS = {
    "Accept": "image/avif,image/webp,image/png,image/*,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Referer": "https://ktff.org/",
    "Sec-Fetch-Dest": "image",
    "Sec-Fetch-Mode": "no-cors",
    "Sec-Fetch-Site": "same-origin",
}

_arma_fail = {}
_arma_off = set()
_curl_lock = threading.Lock()


def _arma_urllib(url):
    return _http_get_bytes(url, headers=_ARMA_HEADERS)


def _arma_curl(url):
    if _curl_requests is None:
        return 0, b"", ""
    _throttle()
    headers = dict(_ARMA_HEADERS)
    headers["User-Agent"] = HEADERS["User-Agent"]
    try:
        with _curl_lock:
            resp = _curl_session().get(url, headers=headers,
                                       timeout=25, allow_redirects=True)
        return resp.status_code, resp.content, \
            resp.headers.get("content-type") or ""
    except Exception:
        return 0, b"", ""


def _arma_wsrv(url):
    # wsrv.nl görüntü aracısı: KTFF resmini kendi adresinden
    # getirir; doğrudan istek 403 alırken bu yol çalıştı
    # (2026-12-20 denemesi).
    # w=200: arma en çok 200px genişliğe indirilir
    # (media yolundaki büyük resimler depoyu şişirmesin).
    return _http_get_bytes(
        "https://wsrv.nl/?w=200&url=" + urllib.parse.quote(url, safe=""))


def _arma_proxy(url, proxy_url):
    return _http_get_bytes(proxy_url)


def _arma_browser(url):
    if os.environ.get("MACLAR_BROWSER", "on").lower() == "off":
        return 0, b"", ""
    _detail_throttle()
    try:
        page = _browser_page()
        resp = page.goto(url, wait_until="load", timeout=25000,
                         referer=BASE + "/")
        if resp is None:
            return 0, b"", ""
        return resp.status, resp.body(), \
            resp.headers.get("content-type") or ""
    except Exception:
        return 0, b"", ""


def _arma_channels(url):
    return [
        ("urllib", lambda: _arma_urllib(url)),
        ("curl_cffi", lambda: _arma_curl(url)),
        ("wsrv", lambda: _arma_wsrv(url)),
        ("allorigins", lambda: _arma_proxy(
            url, "https://api.allorigins.win/raw?url="
            + urllib.parse.quote(url, safe=""))),
        ("codetabs", lambda: _arma_proxy(
            url, "https://api.codetabs.com/v1/proxy?quest=" + url)),
        ("corsproxy", lambda: _arma_proxy(
            url, "https://corsproxy.io/?url="
            + urllib.parse.quote(url, safe=""))),
        ("tarayıcı", lambda: _arma_browser(url)),
    ]


def _download_logo(url, team):
    """Armayı kanal zinciriyle indirir: (bayt, uzantı) veya
    (None, None). Bir kanal üst üste 5 armada başarısız
    olursa bu çalışmada atlanır."""
    for name, fn in _arma_channels(url):
        if name in _arma_off:
            continue
        need = 30 if name == "tarayıcı" else 10
        if time_left() < need:
            print("Süre bütçesi arma kanalına yetmiyor; "
                  "sonraki çalışmaya bırakıldı: %s" % team)
            return None, None
        code, data, ctype = fn()
        ext = _img_ext(data, url, ctype) if code == 200 else None
        print("Arma kanalı %s: HTTP %s / bayt %d (%s)"
              % (name, code, len(data or b""), team))
        if ext:
            _arma_fail[name] = 0
            return data, ext
        _arma_fail[name] = _arma_fail.get(name, 0) + 1
        if _arma_fail[name] >= 5:
            _arma_off.add(name)
            print("Arma kanalı %s bu çalışmada atlanıyor "
                  "(5 başarısızlık)" % name)
    return None, None


def _load_kaynak():
    path = os.path.join(ARMA_DIR, "kaynak.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _existing_local(slug):
    for ext in (".webp", ".png", ".jpg", ".gif", ".svg"):
        rel = "armalar/%s%s" % (slug, ext)
        if os.path.isfile(os.path.join(ARMA_DIR, slug + ext)):
            return rel
    return None


def process_logos(result, puanlar, old):
    """Armaları indirir ve maclar.json alanlarını yerel
    yola çevirir. Hata olursa maç verisi yine yazılır."""
    os.makedirs(ARMA_DIR, exist_ok=True)
    kaynak = _load_kaynak()
    mapping = {}

    def note(team, logo):
        if not team or not logo:
            return
        key = _norm_name(team)
        if not key:
            return
        entry = mapping.setdefault(
            key, {"takim": team, "url": None, "local": None})
        if logo.startswith("http"):
            if not entry["url"]:
                entry["url"] = logo
        elif logo.startswith("armalar/"):
            entry["local"] = logo

    # 1) Eşleme: taze maçlar, taze puan tabloları, eski
    # kayıtlar ve kaynak dosyası (sırayla; ilk adres kazanır).
    for lig in result:
        for m in lig.get("maclar", []):
            note(m.get("ev"), m.get("evLogo"))
            note(m.get("dep"), m.get("depLogo"))
    for rows in (puanlar or {}).values():
        for r in rows or []:
            note(r.get("takim"), r.get("logo"))
    for lig in (old or {}).values():
        for m in lig.get("maclar", []):
            note(m.get("ev"), m.get("evLogo"))
            note(m.get("dep"), m.get("depLogo"))
    for rows in load_old_puanlar().values():
        for r in rows or []:
            note(r.get("takim"), r.get("logo"))
    for slug, info in kaynak.items():
        if isinstance(info, dict) and info.get("takim"):
            note(info.get("takim"), info.get("url"))
            note(info.get("takim"), info.get("dosya"))

    # 2) İndirme: kaynak adres aynıysa ve dosya varsa
    # indirilmez; adres değişmişse ya da dosya yoksa indirilir.
    todo = []
    for key, entry in mapping.items():
        slug = _team_slug(entry["takim"])
        entry["slug"] = slug
        local = entry["local"] or _existing_local(slug)
        entry["local"] = local
        kinfo = kaynak.get(slug) or {}
        if entry["url"] and not (local and kinfo.get("url") == entry["url"]):
            todo.append(entry)
    if todo:
        print("Arma indirilecek: %d takım" % len(todo))

    def fetch_one(entry):
        data, ext = _download_logo(entry["url"], entry["takim"])
        if not data:
            return entry, False
        slug = entry["slug"]
        for old_ext in (".webp", ".png", ".jpg", ".gif", ".svg"):
            old_path = os.path.join(ARMA_DIR, slug + old_ext)
            if old_ext != ext and os.path.isfile(old_path):
                try:
                    os.remove(old_path)
                except Exception:
                    pass
        path = os.path.join(ARMA_DIR, slug + ext)
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
        entry["local"] = "armalar/%s%s" % (slug, ext)
        return entry, True

    if todo:
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(fetch_one, e): e for e in todo}
            for fut in as_completed(futs):
                entry = futs[fut]
                try:
                    _e, ok = fut.result()
                except Exception as e:
                    ok = False
                    print("Arma indirilemedi: %s (%s)"
                          % (entry["takim"], _err_text(e)))
                if ok:
                    print("Arma indi: %s -> %s"
                          % (entry["takim"], entry["local"]))
                elif entry["local"]:
                    print("Arma indirilemedi, eski dosya korundu: %s"
                          % entry["takim"])
                else:
                    print("Arma indirilemedi: %s" % entry["takim"])

    # 3) Kaynak eşlemesini yaz (indirilemeyen adres de
    # saklanır; sonraki çalışmada yeniden denenir).
    new_kaynak = {}
    for entry in mapping.values():
        new_kaynak[entry["slug"]] = {
            "takim": entry["takim"],
            "url": entry["url"] or "",
            "dosya": entry["local"] or "",
        }
    kpath = os.path.join(ARMA_DIR, "kaynak.json")
    ktmp = kpath + ".tmp"
    with open(ktmp, "w", encoding="utf-8") as f:
        json.dump(new_kaynak, f, ensure_ascii=False, indent=1,
                  sort_keys=True)
    os.replace(ktmp, kpath)

    # 4) Alanları yerel yola çevir; yerel dosyası olmayan
    # takımın alanı kaldırılır (uygulama boş çerçeve
    # göstermez), eksikler günlüğe yazılır.
    def local_for(team):
        entry = mapping.get(_norm_name(team))
        return entry["local"] if entry else None

    missing = set()
    for lig in result:
        for m in lig.get("maclar", []):
            for side, key in (("ev", "evLogo"), ("dep", "depLogo")):
                local = local_for(m.get(side))
                if local:
                    m[key] = local
                else:
                    m.pop(key, None)
                    if m.get(side):
                        missing.add(m[side])
    for rows in (puanlar or {}).values():
        for r in rows or []:
            local = local_for(r.get("takim"))
            if local:
                r["logo"] = local
            else:
                r.pop("logo", None)
                if r.get("takim"):
                    missing.add(r["takim"])
    have = sum(1 for e in mapping.values() if e["local"])
    print("Arma özeti: %d takım eşlendi, %d armalı, %d eksik"
          % (len(mapping), have, len(missing)))
    if missing:
        print("Arması eksik takımlar: %s"
              % ", ".join(sorted(missing)))
    return have, len(missing)


# --- Puan durumu çekimi (v40) ---
# Puan sayfası fikstür gibi nazik yolla çekilir; 403/engel
# alınırsa detaylardaki kanal zinciri (curl_cffi, aktarım,
# jina, aracılar, tarayıcı) puan sayfası için de denenir.
# Her deneme "Kanal puan <ad>: HTTP <kod> / satır <n>"
# satırıyla günlüğe yazılır. Hiçbir kanal tablo vermezse
# ligin eski tablosu korunur.


def _standings_url(slug):
    return "%s/%s/%s/puan-durumu" % (BASE, _section(slug), slug)


def _find_standings_link(slug):
    """Puan durumu adresi 404 verirse lig fikstür sayfasındaki
    puan durumu bağlantısını bulur; yoksa None."""
    try:
        html = fetch(_fixture_url(slug))
    except Exception:
        return None
    parser = TextCollector()
    parser.feed(html)
    for href, text, _hd in parser.links:
        if href and ("puan" in href.lower()
                     or "puan" in (text or "").lower()):
            return href if href.startswith("http") else BASE + href
    return None


def _ch_puan_urllib(url):
    try:
        html = fetch_retry(url)
        return 200, parse_standings(html)
    except urllib.error.HTTPError as e:
        return e.code, []
    except Exception as e:
        return 0, []


def _ch_puan_curlcffi(url):
    if _curl_requests is None:
        return 0, []
    _detail_throttle()
    headers = {
        "User-Agent": HEADERS["User-Agent"],
        "Accept": ("text/html,application/xhtml+xml,"
                   "application/xml;q=0.9,image/avif,image/webp,"
                   "*/*;q=0.8"),
        "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
        "Referer": BASE + "/",
    }
    try:
        resp = _curl_session().get(url, headers=headers,
                                   timeout=25, allow_redirects=True)
    except Exception:
        return 0, []
    if resp.status_code != 200:
        return resp.status_code, []
    return 200, parse_standings(resp.text)


def _ch_puan_jina(url):
    code, text, err = _http_get("https://r.jina.ai/" + url, timeout=30)
    if not text:
        return code, []
    return code, parse_standings_text(text)


def _ch_puan_proxy(url, proxy_url):
    code, text, err = _http_get(proxy_url, timeout=25)
    if not text:
        return code, []
    return code, parse_standings(text)


def _ch_puan_browser(url):
    if os.environ.get("MACLAR_BROWSER", "on").lower() == "off":
        return 0, []
    _detail_throttle()
    try:
        page = _browser_page()
        resp = page.goto(url, wait_until="domcontentloaded",
                         timeout=25000, referer=BASE + "/")
        status = resp.status if resp is not None else None
        # Tablo satırları görünene kadar kısa bekle;
        # Cloudflare bekleme sayfasında bir kez yenile.
        deadline = time.monotonic() + 20
        reloaded = False
        html = page.content()
        while time.monotonic() < deadline:
            rows = parse_standings(html)
            if rows:
                return 200, rows
            text = _page_text(page)
            if ("Just a moment" in html or "Just a moment" in text) \
                    and not reloaded:
                reloaded = True
                try:
                    page.reload(wait_until="domcontentloaded",
                                timeout=20000)
                except Exception:
                    pass
            page.wait_for_timeout(1000)
            html = page.content()
        if status is not None and status >= 400:
            return status, []
        return 200, parse_standings(html)
    except Exception as e:
        m = re.search(r"HTTP (\d{3})", str(e))
        return (int(m.group(1)) if m else 0), []


def _puan_channels(url):
    chans = [
        ("urllib", lambda: _ch_puan_urllib(url)),
        ("curl_cffi", lambda: _ch_puan_curlcffi(url)),
    ]
    if AKTARIM_ADRES and AKTARIM_ANAHTAR:
        chans.append(("aktarim", lambda: _ch_puan_proxy(
            url, AKTARIM_ADRES + "?u=" + urllib.parse.quote(url, safe="")
            + "&k=" + urllib.parse.quote(AKTARIM_ANAHTAR, safe=""))))
    chans += [
        ("jina", lambda: _ch_puan_jina(url)),
        ("allorigins", lambda: _ch_puan_proxy(
            url, "https://api.allorigins.win/raw?url="
            + urllib.parse.quote(url, safe=""))),
        ("codetabs", lambda: _ch_puan_proxy(
            url, "https://api.codetabs.com/v1/proxy?quest=" + url)),
        ("corsproxy", lambda: _ch_puan_proxy(
            url, "https://corsproxy.io/?url="
            + urllib.parse.quote(url, safe=""))),
        ("tarayıcı", lambda: _ch_puan_browser(url)),
    ]
    return chans


def fetch_standings(name, slug):
    """Bir ligin puan tablosunu çeker; satır listesi döndürür
    (boş liste = alınamadı, eski tablo korunur)."""
    url = _standings_url(slug)
    for ch_name, fn in _puan_channels(url):
        need = 30 if ch_name == "tarayıcı" else 12
        if time_left() < need:
            print("Süre bütçesi puan kanalına yetmiyor; "
                  "sonraki çalışmaya bırakıldı: %s" % name)
            break
        code, rows = fn()
        print("Kanal puan %s: HTTP %s / satır %d"
              % (ch_name, code, len(rows)))
        if rows:
            return rows
        if ch_name == "urllib" and code == 404:
            alt = _find_standings_link(slug)
            if alt and alt != url:
                print("Puan adresi fikstürden bulundu: %s" % alt)
                return fetch_standings_url(name, alt)
            break  # 404: bu ligde puan sayfası yok (örn. kupa)
    return []


def fetch_standings_url(name, url):
    for ch_name, fn in _puan_channels(url):
        need = 30 if ch_name == "tarayıcı" else 12
        if time_left() < need:
            break
        code, rows = fn()
        print("Kanal puan %s: HTTP %s / satır %d"
              % (ch_name, code, len(rows)))
        if rows:
            return rows
    return []


def load_old_puanlar():
    try:
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)
        puanlar = data.get("puanlar")
        return puanlar if isinstance(puanlar, dict) else {}
    except Exception:
        return {}


# --- Radyo Futbol ikinci skor kaynağı (v43) ---
# Sayfa skorları WordPress AJAX ucundan alır:
# POST /wp-admin/admin-ajax.php  action=get_live_scores
# Sayfadaki canli_skor_ajax nesnesi ajax_url + nonce taşır;
# nonce olmadan uç "-1" döndürür. Yanıt JSON'dur:
# {"success": true, "data": [ {lig_id, lig_adi,
# ev_sahibi_takim, deplasman_takim, ev_sahibi_skor,
# deplasman_skor, mac_tarihi ("20/12"), mac_saati,
# mac_durumu ("bitti"/"1_yari"/...), ...} ]}.
# KTFF birincildir; RF yalnızca eksik skor/bitiş doldurur.

RF_SITE = "https://radyofutbol.net"
RF_PAGE = RF_SITE + "/canli-skor/"
RF_FIKSTUR_PAGE = RF_SITE + "/fikstur/"
RF_PUAN_PAGE = RF_SITE + "/puan-tablosu/"
RF_GOL_PAGE = RF_SITE + "/kktc-gol-kralligi/"
RF_AJAX = RF_SITE + "/wp-admin/admin-ajax.php"
# RF lig_id -> bizim lig slugı (2026-12-20 canlı veriden;
# kupalar 2026-12-27 fikstür sayfasından: Kıbrıs Kupası
# 1.Tur=64, 2.Tur=65, Süper Kupa=66).
RF_LIG_SLUG = {
    "51": "aksa-super-lig-163",
    "52": "aksa-1lig-164",
    "54": "aksa-a2-super-lig-165",
    "53": "aksa-a2-1lig-166",
    "58": "digiturk-kibris-btm-1lig-kirmizi-grup",
    "57": "digiturk-kibris-btm-1lig-beyaz-grup",
    "56": "u17-elit-lig-245",
    "59": "u17-bolgesel-lig-1grup",
    "60": "u17-bolgesel-lig-2grup",
    "61": "u17-bolgesel-lig-3grup",
    "62": "u17-bolgesel-lig-4grup",
    "63": "digiturk-kibris-u17-bolgesel-lig-5grup",
    "64": "hitit-kibris-kupasi",
    "65": "hitit-kibris-kupasi",
    "66": "ktff-super-kupa",
}
RF_SLUG_LIG_IDS = {}
for _rf_id, _slug in RF_LIG_SLUG.items():
    RF_SLUG_LIG_IDS.setdefault(_slug, []).append(_rf_id)
RF_CANLI_DURUMLAR = {
    "1_yari", "2_yari", "uzatma_1_yari", "uzatma_2_yari",
    "devre_arasi", "uzatma_devre_arasi", "uzatmalara_gidiyor",
    "penaltilar",
}
# Takım adı eşlemesinde atılan ek/kısaltma parçaları.
_RF_ATILAN = {
    "sk", "tsk", "gsk", "ask", "dsk", "ysk", "kskk", "gsd",
    "gbsk", "iysk", "tcbsk", "ak", "u17", "u21", "a2",
    "spor", "kulubu", "kulup", "kvsd", "skd", "csk", "shsk",
}


def _rf_norm(s):
    """Türkçe güvenli normalleştirme: "İ" Python lower()
    ile birleşik noktalı i'ye dönüşüp parçalanır; önce
    elle çevrilir (RF adları büyük harflidir)."""
    s = (s or "").replace("İ", "i").replace("I", "ı").lower()
    s = s.replace("ı", "i").replace("ş", "s").replace("ğ", "g")
    s = s.replace("ü", "u").replace("ö", "o").replace("ç", "c")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _rf_core(name):
    """Takım adının ayırt edici parçaları (küme).

    Türkçe duyarsız normalleştirilir; kulüp eki kısaltmaları
    ve yaş grubu ekleri atılır. Sponsor öneki gibi fazladan
    parçalar kalır; eşleme alt-küme kuralıyla yapılır."""
    return {t for t in _rf_norm(name).split()
            if t not in _RF_ATILAN}


def _rf_token_eq(a, b):
    if a == b:
        return True
    # Tek harf kısaltma: "i" ~ "iskele"
    if len(a) == 1 and b.startswith(a):
        return True
    if len(b) == 1 and a.startswith(b):
        return True
    return False


def _rf_name_score(rf_name, our_name):
    """RF adı ile bizim adın eşleşme gücü; 0 = eşleşme yok.

    Kural: bir tarafın ayırt edici parçaları diğer tarafın
    parçalarıyla (tek harf kısaltma toleransıyla) karşılanmalı
    ve en az bir ayırt edici parça (4+ harf ya da sayı)
    ortak olmalı. Skor, ortak ayırt edici parça sayısıdır."""
    rf = _rf_core(rf_name)
    our = _rf_core(our_name)
    if not rf or not our:
        return 0

    def covered(src, dst):
        return all(any(_rf_token_eq(s, d) for d in dst)
                   for s in src)

    if not (covered(rf, our) or covered(our, rf)):
        return 0
    shared = 0
    for s in rf:
        if any(_rf_token_eq(s, d) for d in our) \
                and (len(s) >= 4 or s.isdigit()):
            shared += 1
    return shared


def _rf_date(row, now):
    """RF "20/12" tarihini YYYY-MM-DD yapar (yıl, yayın
    aralığından ya da bugüne yakınlıktan bulunur)."""
    m = re.match(r"^(\d{1,2})/(\d{1,2})$",
                 (row.get("mac_tarihi") or "").strip())
    if not m:
        return None
    day, mon = int(m.group(1)), int(m.group(2))
    year = None
    for key in ("mac_baslangic_zamani", "yayin_baslangic_tarihi"):
        v = row.get(key) or ""
        ym = re.match(r"^(\d{4})-", v)
        if ym:
            year = int(ym.group(1))
            break
    if year is None:
        year = now.year
        try:
            cand = datetime(year, mon, day, tzinfo=KKTC_TZ)
        except ValueError:
            return None
        if cand - now > timedelta(days=60):
            year -= 1
        elif now - cand > timedelta(days=300):
            year += 1
    try:
        return datetime(year, mon, day).strftime("%Y-%m-%d")
    except ValueError:
        return None


def _rf_parse(payload, now):
    """RF yanıtını (JSON metni ya da çözülmüş nesne) maç
    listesine çevirir; bozuksa boş liste."""
    try:
        data = json.loads(payload) if isinstance(payload, str) \
            else payload
    except Exception:
        return []
    rows = data.get("data") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return []
    out = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        slug = RF_LIG_SLUG.get(str(r.get("lig_id") or ""))
        tarih = _rf_date(r, now)
        ev = (r.get("ev_sahibi_takim") or "").strip()
        dep = (r.get("deplasman_takim") or "").strip()
        if not slug or not tarih or not ev or not dep:
            continue

        def _int(v):
            try:
                return int(str(v).strip())
            except Exception:
                return None

        out.append({
            "slug": slug,
            "rf_id": str(r.get("id") or ""),
            "lig_id": str(r.get("lig_id") or ""),
            "lig_adi": (r.get("lig_adi") or "").strip(),
            "hafta": _int(r.get("hafta_numarasi")),
            "tarih": tarih,
            "saat": (r.get("mac_saati") or "").strip(),
            "ev": ev,
            "dep": dep,
            "evLogo": (r.get("ev_sahibi_logo") or "").strip(),
            "depLogo": (r.get("deplasman_logo") or "").strip(),
            "skorEv": _int(r.get("ev_sahibi_skor")),
            "skorDep": _int(r.get("deplasman_skor")),
            "durum": (r.get("mac_durumu") or "").strip(),
            "mac_json": r.get("mac_json"),
            "olaylar": _rf_raw_events(r.get("olaylar")),
        })
    return out


def _rf_raw_events(raw):
    """RF olay listesini ham hâliyle süzer (v44).

    RF olay biçimi (2026-12-20 canlı veri): {"tur": "gol" /
    "penalti_gol" / "kendi_kalesine_gol" / "kirmizi_kart",
    "isim": oyuncu adı (bazı gollerde boş), "dakika": "49"
    / "90+3" / None, "takim": "1" (ev) / "2" (dep),
    "yari": "1_yari" / "2_yari" / ""}. Golün dakikasız ve
    isimsiz geldiği kayıtlar da vardır (yalnızca golün
    hangi takıma yazıldığını söyler)."""
    out = []
    if not isinstance(raw, list):
        return out
    for o in raw:
        if not isinstance(o, dict):
            continue
        out.append({
            "tur": str(o.get("tur") or "").strip(),
            "isim": str(o.get("isim") or "").strip(),
            "isim2": str(o.get("isim2") or "").strip(),
            "asist": str(o.get("asist") or "").strip(),
            "dakika": o.get("dakika"),
            "takim": str(o.get("takim") or "").strip(),
            "yari": str(o.get("yari") or "").strip(),
        })
    return out


def _rf_dk(dk):
    """RF dakikasını bizim biçime çevirir ("49", "90+3");
    bilinmiyorsa boş."""
    s = str(dk).strip() if dk is not None else ""
    return s if re.match(r"^\d{1,3}(\+\d{1,2})?$", s) else ""


def _rf_dk_num(e):
    if e.get("dk") == "Penaltı":
        return 999
    m = re.match(r"(\d+)(?:\+(\d+))?", e.get("dk") or "")
    if not m:
        return 500
    return int(m.group(1)) * 10 + int(m.group(2) or 0)


def _rf_clean_isim(isim):
    """RF oyuncu adını temizler: (ad, ikinci_sari_mi).

    İkinci sarıdan kırmızı, RF'de adın sonuna "(🟨🟨)"
    eklenerek işaretlenir; işaret bizim biçimde
    " (İkinci sarı)" eki olur (uygulama bu eki tanır)."""
    second = isim.count("🟨") >= 2
    name = re.sub(r"\([^)]*\)", " ", isim)
    name = re.sub(r"[^\w\sÇĞİÖŞÜçğışöü.\-']", " ", name)
    name = " ".join(name.split())
    return name, second


def _rf_convert_events(rf_events, ev_name, dep_name):
    """RF olaylarını bizim olay biçimine çevirir (v44):
    {"dk", "tur", "oyuncu", "takim", "_rf": 1}.

    - takim bizim ev/dep adımızla birebir yazılır
      (uygulama takımı tam adla eşler).
    - kendi_kalesine_gol: RF'de takim golün yazıldığı
      takımdır; bizim biçimde takim oyuncunun takımıdır
      ve ad " (kendi kalesine)" eki taşır (KTFF biçimi).
    - penalti_gol: tur gol, ad " (Penaltı)" eki taşır.
    - kirmizi_kart: tur kirmizi; "(🟨🟨)" işareti
      " (İkinci sarı)" eki olur.
    - Dakika/ad bilinmiyorsa boş bırakılır, uydurulmaz.
    - Bilinmeyen tür atlanır ve günlüğe yazılır."""
    out = []
    for o in rf_events or []:
        side = o.get("takim")
        if side not in ("1", "2"):
            print("Radyo Futbol olayı atlandı (takım yok): %s" % o)
            continue
        takim = ev_name if side == "1" else dep_name
        isim, second = _rf_clean_isim(o.get("isim") or "")
        oyuncu = tr_title(isim) if isim else ""
        tur = o.get("tur")
        shootout = o.get("yari") == "penaltilar"
        if shootout and tur in ("gol", "penalti_gol"):
            ev_tur = "penalti"
            oyuncu = (oyuncu + " (Gol)").strip()
        elif shootout and tur == "penalti_kacti":
            ev_tur = "penalti"
            oyuncu = (oyuncu + " (Kaçırdı)").strip()
        elif tur == "gol":
            ev_tur = "gol"
        elif tur == "penalti_gol":
            ev_tur = "gol"
            oyuncu = (oyuncu + " (Penaltı)").strip()
        elif tur == "kendi_kalesine_gol":
            ev_tur = "gol"
            takim = dep_name if side == "1" else ev_name
            oyuncu = (oyuncu + " (kendi kalesine)").strip()
        elif tur == "kirmizi_kart":
            ev_tur = "kirmizi"
            if second:
                oyuncu = (oyuncu + " (İkinci sarı)").strip()
        elif tur == "sari_kart":
            ev_tur = "sari"
        elif tur == "penalti_kacti":
            ev_tur = "penalti"
            oyuncu = (oyuncu + " (Kaçırdı)").strip()
        elif tur == "penalti":
            ev_tur = "penalti"
        elif tur in ("degisiklik", "oyuncu_degisikligi"):
            ev_tur = "degisiklik"
            isim2, _second2 = _rf_clean_isim(o.get("isim2") or "")
            if isim2:
                # RF'de isim çıkan, isim2 giren oyuncudur;
                # KTFF biçimi "çıkan → giren"dir.
                oyuncu = (oyuncu + " → " + tr_title(isim2)).strip(" →")
        else:
            print("Radyo Futbol olayı atlandı (bilinmeyen tür "
                  "%r): %s - %s" % (tur, ev_name, dep_name))
            continue
        event = {
            "dk": "Penaltı" if shootout else _rf_dk(o.get("dakika")),
            "tur": ev_tur,
            "oyuncu": oyuncu,
            "takim": takim,
            "_rf": 1,
        }
        asist, _second3 = _rf_clean_isim(o.get("asist") or "")
        if asist and ev_tur == "gol":
            event["asist"] = tr_title(asist)
        out.append(event)
    out.sort(key=_rf_dk_num)
    return out[:80]


def _ktff_only(evs):
    """Olay listesindeki KTFF kaynaklı olaylar (RF/haber
    işaretsiz); haber golü KTFF detayını engellemez."""
    return [e for e in (evs or [])
            if not e.get("_rf") and not e.get("_haber")]


def _rf_only(evs):
    """Olay listesindeki KTFF dışı (RF/haber) olaylar."""
    return [e for e in (evs or [])
            if e.get("_rf") or e.get("_haber")]


def _goal_side_of(e, ev_name, dep_name):
    """Golün yazıldığı taraf: 0 ev, 1 dep, -1 bilinmiyor.
    Kendi kalesine golde oyuncunun takımının karşıtıdır."""
    tn = _norm_name(e.get("takim"))
    evn, depn = _norm_name(ev_name), _norm_name(dep_name)
    is_home = bool(tn) and (tn == evn or tn in evn or evn in tn)
    is_away = bool(tn) and (tn == depn or tn in depn or depn in tn)
    if is_home == is_away:
        return -1
    side = 0 if is_home else 1
    if "kendi kalesine" in (e.get("oyuncu") or ""):
        side = 1 - side
    return side


def _goal_sigs(evs, ev_name, dep_name):
    """Gol imzaları: (taraf, dakika, ad_norm). Ad eki
    (Penaltı/kendi kalesine) imzada ayrıca tutulur."""
    sigs = []
    for e in evs or []:
        if e.get("tur") != "gol":
            continue
        oyuncu = e.get("oyuncu") or ""
        pen = "(Penaltı)" in oyuncu
        kk = "(kendi kalesine)" in oyuncu
        name = re.sub(r"\s*\((Penaltı|kendi kalesine)\)", "", oyuncu)
        sigs.append((_goal_side_of(e, ev_name, dep_name),
                     e.get("dk") or "",
                     _rf_norm(name), pen, kk))
    return sigs


def _name_sim(a, b):
    """İki oyuncu adı aynı kişiyi mi gösteriyor? Boşluksuz
    eşitlik ("yigitcan" ~ "yigit can"), parça alt-kümesi
    ("hasan cirkin" ~ "muhammet hasan cirkin") ve tek
    harf yazım farkı ("hasna" ~ "hasan") aynı sayılır."""
    if not a or not b:
        return False
    if a == b or a.replace(" ", "") == b.replace(" ", ""):
        return True
    ta, tb = set(a.split()), set(b.split())
    if ta <= tb or tb <= ta:
        return True
    import difflib
    return difflib.SequenceMatcher(
        None, a.replace(" ", ""), b.replace(" ", "")).ratio() >= 0.85


def _event_conflict(ktff_evs, rf_evs, ev_name, dep_name):
    """İki kaynak da skoru karşılıyorsa gol çelişkisi var mı?
    (var_mi, ayrıntı). İsimsiz/dakikasız RF golleri çelişki
    sayılmaz (bilgi yokluğu çelişki değildir). İsimli
    goller taraf + benzer adla eşlenir; eşleşmeyen isimli
    gol ya da eşleşen golde dakika/işaret farkı çelişkidir.
    Ad yazımı farkları (boşluk, eksik ilk ad, tek harf)
    çelişki sayılmaz."""
    ks = [s for s in _goal_sigs(ktff_evs, ev_name, dep_name) if s[2]]
    rs = [s for s in _goal_sigs(rf_evs, ev_name, dep_name) if s[2]]
    if not ks or not rs:
        return False, ""
    used = set()
    pairs = []
    unmatched_k = []
    for a in ks:
        hit = None
        for j, b in enumerate(rs):
            if j in used or b[0] != a[0]:
                continue
            if _name_sim(a[2], b[2]):
                hit = j
                break
        if hit is None:
            unmatched_k.append(a)
        else:
            used.add(hit)
            pairs.append((a, rs[hit]))
    unmatched_r = [b for j, b in enumerate(rs) if j not in used]
    if unmatched_k or unmatched_r:
        return True, ("golcü farkı KTFF %s / RF %s"
                      % ([s[2] for s in unmatched_k],
                         [s[2] for s in unmatched_r]))
    for a, b in pairs:
        if a[1] and b[1] and a[1] != b[1]:
            return True, ("dakika farkı %s: KTFF %s / RF %s"
                          % (a[2], a[1], b[1]))
        if a[3] != b[3] or a[4] != b[4]:
            return True, ("işaret farkı %s (penaltı/kendi "
                          "kalesine)" % a[2])
    return False, ""


def _rf_nonce_from_page(html):
    m = re.search(
        r"canli_skor_ajax\s*=\s*\{[^}]*\"nonce\"\s*:\s*\"([^\"]+)\"",
        html or "")
    if m:
        return m.group(1)
    m = re.search(r"\"nonce\"\s*:\s*\"([0-9a-f]{6,})\"", html or "")
    return m.group(1) if m else None


def _rf_ajax_url_from_page(html):
    m = re.search(
        r"canli_skor_ajax\s*=\s*\{[^}]*\"ajax_url\"\s*:\s*\"([^\"]+)\"",
        html or "")
    if m:
        return m.group(1).replace("\\/", "/")
    return RF_AJAX


def _rf_fetch_urllib():
    """Sayfayı çekip nonce ile ucu çağırır; JSON metni ya da
    None döndürür. Kendi çerez kavanozunu kullanır."""
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(jar))
    headers = {
        "User-Agent": HEADERS["User-Agent"],
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
        "Accept-Encoding": "identity",
        "Connection": "close",
    }

    def get(url, data=None, extra=None):
        last = None
        for gz in (False, True):
            h = dict(headers)
            if gz:
                h["Accept-Encoding"] = "gzip"
            if extra:
                h.update(extra)
            req = urllib.request.Request(url, data=data, headers=h)
            try:
                with opener.open(req, timeout=12) as resp:
                    raw = resp.read()
                    enc = (resp.headers.get(
                        "Content-Encoding") or "").lower()
            except Exception as e:
                # Yarım inen gövde (IncompleteRead) nonce/JSON
                # için yeterli olabilir; değilse sıkıştırmasız
                # yeniden denenir.
                raw = getattr(e, "partial", b"") or b""
                enc = ""
                if len(raw) < 1000:
                    last = e
                    continue
            if enc == "gzip" or raw[:2] == b"\x1f\x8b":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            return raw.decode("utf-8", errors="replace")
        raise last if last else OSError("RF isteği başarısız")

    for attempt in (1, 2):
        page = get(RF_PAGE)
        nonce = _rf_nonce_from_page(page)
        if not nonce:
            print("Radyo Futbol: nonce bulunamadı.")
            return None
        ajax = _rf_ajax_url_from_page(page)
        body = urllib.parse.urlencode(
            {"action": "get_live_scores", "nonce": nonce}
        ).encode("utf-8")
        text = get(ajax, data=body, extra={
            "Content-Type":
                "application/x-www-form-urlencoded; charset=UTF-8",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": RF_PAGE,
        })
        if text.strip() in ("-1", "0", ""):
            if attempt == 1:
                print("Radyo Futbol: nonce reddedildi, "
                      "sayfa yenilenip yeniden denenecek.")
                continue
            return None
        return text
    return None


def _rf_fetch_curlcffi():
    if _curl_requests is None:
        return None
    sess = _curl_requests.Session(impersonate="chrome131")
    headers = {
        "User-Agent": HEADERS["User-Agent"],
        "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    }
    page = sess.get(RF_PAGE, headers=headers, timeout=15).text
    nonce = _rf_nonce_from_page(page)
    if not nonce:
        return None
    resp = sess.post(
        _rf_ajax_url_from_page(page),
        data={"action": "get_live_scores", "nonce": nonce},
        headers=dict(headers, Referer=RF_PAGE,
                     **{"X-Requested-With": "XMLHttpRequest"}),
        timeout=15)
    if resp.status_code != 200 or resp.text.strip() in ("-1", "0", ""):
        return None
    return resp.text


def fetch_radyo_futbol(now):
    """RF maç listesini döndürür; alınamazsa boş liste
    (çalışma KTFF verisiyle sürer)."""
    if time_left() < 25:
        print("Radyo Futbol alınamadı (süre bütçesi).")
        return []
    text = None
    try:
        text = _rf_fetch_urllib()
    except Exception as e:
        print("Radyo Futbol urllib çekimi olmadı (%s); "
              "curl_cffi deneniyor." % _err_text(e))
    if not text:
        try:
            text = _rf_fetch_curlcffi()
        except Exception as e:
            print("Radyo Futbol curl_cffi çekimi olmadı (%s)."
                  % _err_text(e))
    if not text:
        print("Radyo Futbol alınamadı.")
        return []
    rows = _rf_parse(text, now)
    if not rows:
        print("Radyo Futbol alınamadı (yanıt ayrıştırılamadı).")
        return []
    print("Radyo Futbol: %d maç alındı." % len(rows))
    return rows


# --- Radyo Futbol fikstür/program/puan yedeği ---
# KTFF yolu silinmez ve her çalışmada önce denenir. Bu
# bölüm yalnızca KTFF'den gelmeyen lig/maç/alanı doldurur:
# - /fikstur/ sayfasının get_fikstur_matches ucu: güncel
#   sezon ligleri + Kıbrıs Kupası turları + Süper Kupa
#   (tarih/saat/takım/skor/logo; saha alanı yoktur).
# - Haftalık hakem/maç programı haberleri: saha bilgisi
#   buradan gelir (ayrı lig programları da taranır).
# - /puan-tablosu/: 12 ligin tablosu tek sayfadadır.
# - /kktc-gol-kralligi/: Süper Lig + 1.Lig sıralaması.
# - get_match_details: gol/kart/değişiklik/asist ve
#   kadro/hakem-saha görselleri (bazılarında saha SVG
#   metni olarak okunabilir).

_RF_TEAM_ALIASES = {
    "ag turkmenkoy": "Alacan Group Türkmenköy ASK",
    "turkmenkoy": "Alacan Group Türkmenköy ASK",
    "cb g gucu": "China Bazaar Gençlik Gücü TSK",
    "genclik gucu": "China Bazaar Gençlik Gücü TSK",
    "dnd g birligi": "DND L. Gençler Birliği SK",
    "gencler birligi": "DND L. Gençler Birliği SK",
    "girne h evi": "Girne Halk Evi SK",
    "akdeniz s birligi": "Akdeniz Spor Birliği",
    "c dikmen gucu": "Çello Dikmen Gücü SK",
    "dikmen gucu": "Çello Dikmen Gücü SK",
    "e uni guvercinlik": "Evleksiz Uni. Güvercinlik İYSK",
    "guvercinlik": "Evleksiz Uni. Güvercinlik İYSK",
    "te tepebasi": "T. Ersalıcı Tepebaşı SK",
    "tepebasi": "T. Ersalıcı Tepebaşı SK",
    "y pinarbasi": "Ysabel Pınarbaşı ÇSK",
    "pinarbasi": "Ysabel Pınarbaşı ÇSK",
    "mh yilmazkoy": "M. Hacıali Yılmazköy SK",
    "yilmazkoy": "M. Hacıali Yılmazköy SK",
    "k kaymakli": "Küçük Kaymaklı TSK",
    "baf u yurdu": "Baf Ülkü Yurdu",
    "dogan t birligi": "Doğan Türk Birliği",
    "magusa t gucu": "Mağusa Türk Gücü",
    "a yesilova": "Alsancak Yeşilova SK",
    "alsancak yesilova": "Alsancak Yeşilova SK",
    "lapta": "Lapta Türk Birliği SK",
    "turk ocagi": "Türk Ocağı Limasol SK",
    "maras genclik": "Maraş GSK",
    "maras": "Maraş GSK",
    "cb genclik gucu": "China Bazaar Gençlik Gücü TSK",
    "gg": "China Bazaar Gençlik Gücü TSK",
    "dtb": "Doğan Türk Birliği",
    "mtg": "Mağusa Türk Gücü",
    "yak": "Yenicami AK",
    "magusa spor akademisi": "Mağusa Spor Akademisi",
}


def _rf_http_text(url, data=None, referer=None, timeout=20):
    """RF sayfası/ucu metni; curl_cffi varsa o, yoksa
    urllib (yarım gövde de denenir). Hata yükselir."""
    headers = {
        "User-Agent": HEADERS["User-Agent"],
        "Accept": "text/html,application/json,*/*;q=0.8",
        "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
        "Referer": referer or (RF_SITE + "/"),
    }
    if _curl_requests is not None:
        try:
            sess = _curl_requests.Session(impersonate="chrome131")
            if data is not None:
                resp = sess.post(url, data=data, headers=headers,
                                 timeout=timeout)
            else:
                resp = sess.get(url, headers=headers, timeout=timeout)
            if resp.status_code == 200 and resp.text:
                return resp.text
            raise OSError("HTTP %s" % resp.status_code)
        except Exception as e:
            print("Radyo Futbol curl_cffi olmadı (%s); "
                  "urllib deneniyor." % _err_text(e))
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data).encode("utf-8")
        headers["Content-Type"] = \
            "application/x-www-form-urlencoded; charset=UTF-8"
        headers["X-Requested-With"] = "XMLHttpRequest"
    last = None
    for enc in ("identity", "gzip"):
        h = dict(headers, **{"Accept-Encoding": enc,
                             "Connection": "close"})
        req = urllib.request.Request(url, data=body, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                got = (resp.headers.get("Content-Encoding")
                       or "").lower()
        except Exception as e:
            raw = getattr(e, "partial", b"") or b""
            got = ""
            if len(raw) < 1000:
                last = e
                continue
        if got == "gzip" or raw[:2] == b"\x1f\x8b":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                # Yarım gzip gövdesi de kısmen açılabilir.
                try:
                    raw = gzip.GzipFile(fileobj=__import__("io").BytesIO(raw)).read()
                except Exception:
                    pass
        text = raw.decode("utf-8", errors="replace")
        if text.strip():
            return text
        last = OSError("boş yanıt")
    raise last if last else OSError("Radyo Futbol isteği başarısız")


def _rf_http_json(url, data=None, referer=None):
    text = _rf_http_text(url, data=data, referer=referer)
    return json.loads(text)


def _rf_ajax(action, params=None, referer=None, nonce=None):
    """RF admin-ajax çağrısı; nonce verilmezse fikstür
    sayfasından alınır."""
    if not nonce:
        for _try in range(3):
            page = _rf_http_text(RF_FIKSTUR_PAGE)
            nonce = _rf_nonce_from_page(page)
            if nonce:
                break
    if not nonce:
        raise OSError("Radyo Futbol nonce bulunamadı")
    data = {"action": action, "nonce": nonce}
    data.update(params or {})
    out = _rf_http_json(RF_AJAX, data=data,
                        referer=referer or RF_FIKSTUR_PAGE)
    if not isinstance(out, dict) or not out.get("success"):
        raise OSError("Radyo Futbol %s başarısız: %s"
                      % (action, (out or {}).get("data")))
    return out.get("data")


def _rf_team_universe(leagues, league_matches, old, puanlar=None):
    """Bilinen takım adları + armaları.

    Kaynaklar: bu çalışmanın KTFF maçları, eski kayıt,
    eski/taze puan tabloları ve arma kaynak dosyası.
    Dönüş: (ad listesi, {norm_ad: arma_yolu})."""
    names = []
    logos = {}

    def note(name, logo=None):
        name = (name or "").strip()
        if not name:
            return
        if name not in names:
            names.append(name)
        if logo and logo.startswith("armalar/"):
            logos.setdefault(_norm_name(name), logo)

    for matches in (league_matches or {}).values():
        for m in matches or []:
            note(m.get("ev"), m.get("evLogo"))
            note(m.get("dep"), m.get("depLogo"))
    for lig in (old or {}).values():
        for m in lig.get("maclar", []):
            note(m.get("ev"), m.get("evLogo"))
            note(m.get("dep"), m.get("depLogo"))
    for rows in (puanlar or {}).values():
        for r in rows or []:
            note(r.get("takim"), r.get("logo"))
    for rows in load_old_puanlar().values():
        for r in rows or []:
            note(r.get("takim"), r.get("logo"))
    for info in _load_kaynak().values():
        if isinstance(info, dict):
            note(info.get("takim"), info.get("dosya"))
    return names, logos


_RF_TEAM_SUFFIXES = {"u17", "a2", "u21", "sk", "tsk", "gsk", "ak",
                     "ysk", "dsk", "kosk", "ask", "csk", "isk",
                     "iysk", "gsd", "skd", "hsk", "kskk", "shsk",
                     "tcbs k", "tcbsk"}


def _rf_team_key(name):
    """Takım karşılaştırma anahtarı: yaş/kulüp ekleri atılır
    (LEFKE U17 = Lefke = Lefke TSK)."""
    words = _rf_norm(name).split()
    while len(words) > 1 and words[-1] in _RF_TEAM_SUFFIXES:
        words.pop()
    return " ".join(words)


def _rf_canonical_team(name, universe, slug=None):
    """RF/program takım adını bilinen tam ada çevirir.

    Eşleşme yoksa ad olduğu gibi döner (arma boş kalır).
    A2/U17 ekleri atılır; kısaltmalar sözlük + parça
    eşlemesiyle çözülür. Belirsiz eşleşme kabul edilmez."""
    raw = " ".join((name or "").split()).strip(" -")
    if not raw:
        return raw
    # RF fikstürü bazı takımları "LEFKE U17" gibi yazar;
    # yaş eki atılır, tamamı büyük ad başlık biçimine döner.
    raw = re.sub(r"\s+(U17|A2|U21)$", "", raw, flags=re.I)
    if raw.isupper():
        raw = tr_title(raw)
    norm = _rf_norm(raw)
    # Lig bağlamı: BTM Beyaz'daki Akdeniz, KVSD'dir;
    # U17'deki Akdeniz Spor Birliği ile karışmaz.
    if slug == "digiturk-kibris-btm-1lig-beyaz-grup" \
            and norm in ("akdeniz", "akdeniz spor birligi"):
        return "Akdeniz KVSD"
    if norm in _RF_TEAM_ALIASES:
        return _RF_TEAM_ALIASES[norm]
    stripped = re.sub(r"\s+(a2|u17|u21)$", "", norm)
    if stripped in _RF_TEAM_ALIASES:
        return _RF_TEAM_ALIASES[stripped]
    by_norm = {}
    for cand in universe or []:
        by_norm.setdefault(_rf_norm(cand), cand)
        by_norm.setdefault(_rf_team_key(cand), cand)
    if norm in by_norm:
        return by_norm[norm]
    if stripped in by_norm:
        return by_norm[stripped]
    key = _rf_team_key(raw)
    if key in by_norm:
        return by_norm[key]
    scored = []
    for cand in universe or []:
        score = _rf_name_score(raw, cand)
        if score:
            scored.append((score, cand))
    if not scored:
        return raw
    scored.sort(key=lambda x: -x[0])
    if len(scored) > 1 and scored[0][0] == scored[1][0] \
            and _norm_name(scored[0][1]) != _norm_name(scored[1][1]):
        return raw
    return scored[0][1]


def _rf_league_slug_for_heading(text):
    """Program başlığını lig slugına çevirir; U17 Bölgesel
    üst başlığı grup satırı gelene kadar None döner."""
    n = _rf_norm(text)
    n = re.sub(r"\b\d+\s*hafta\b", "", n)
    n = re.sub(r"\berteleme maclari\b|\bmac programi\b", "", n)
    n = " ".join(n.split())
    if "kadin" in n and "super kupa" in n:
        return "kadinlar-super-kupa"
    if "kadin" in n:
        return "saber-mutfak-kadinlar-ligi"
    if "kibris kupasi" in n or "hitit" in n:
        return "hitit-kibris-kupasi"
    if "super kupa" in n:
        return "ktff-super-kupa"
    if "btm" in n and "kirmizi" in n:
        return "digiturk-kibris-btm-1lig-kirmizi-grup"
    if "btm" in n and "beyaz" in n:
        return "digiturk-kibris-btm-1lig-beyaz-grup"
    if "u17" in n and "bolgesel" in n:
        m = re.search(r"([1-5])\s*grup", n)
        if m:
            return {1: "u17-bolgesel-lig-1grup",
                    2: "u17-bolgesel-lig-2grup",
                    3: "u17-bolgesel-lig-3grup",
                    4: "u17-bolgesel-lig-4grup",
                    5: "digiturk-kibris-u17-bolgesel-lig-5grup"}[int(m.group(1))]
        return None
    if "elit" in n:
        return "u17-elit-lig-245"
    if "a2" in n and "super" in n:
        return "aksa-a2-super-lig-165"
    if "a2" in n and ("1 lig" in n or "1lig" in n
                      or "birinci" in n):
        return "aksa-a2-1lig-166"
    if "btm" in n:
        return None  # grup başlığı gelene kadar bilinmez
    if "super lig" in n:
        return "aksa-super-lig-163"
    if "birinci lig" in n or n in ("1 lig", "aksa 1 lig") \
            or n.endswith(" 1 lig"):
        return "aksa-1lig-164"
    return None


def _rf_html_lines(html_text):
    """Haber gövdesini satırlara böler (<br>/<p> korunur)."""
    text = re.sub(r"<br\s*/?>", "\n", html_text or "", flags=re.I)
    text = re.sub(r"</(p|div|li|tr|h[1-6])\s*>", "\n", text,
                  flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html_lib.unescape(text)
    return [" ".join(line.split()) for line in text.splitlines()
            if line.strip()]


_RF_PROGRAM_LINE_RE = re.compile(
    r"^(\d{1,2})[.:](\d{2})\s+(.+?)\s*$")
_RF_VENUE_RE = re.compile(
    r"^(.+?(?:Stadı|Sahası|Stadyumu|Stad|Saha))\s+(.+?)\s*[-–]\s*(.+?)$")


def parse_rf_program(html_text, title=""):
    """Hakem/maç programı haberinden maçları çıkarır.

    Biçim: lig başlığı, tarih başlığı, sonra
    "14.00 <Saha> <Ev>-<Dep> (Hakem)" satırları. Ayrı lig
    programlarında başlık yalnızca grup olabilir
    ("KIRMIZI GRUP 9.HAFTA"); o durumda lig, haber
    başlığından + gruptan bulunur. Dönüş: {slug: [maç]}.
    """
    lines = _rf_html_lines(html_text)
    title_slug = _rf_league_slug_for_heading(title)
    slug = title_slug
    week = None
    tarih = ""
    out = {}
    seen = set()
    for line in lines:
        if "(BAY)" in line.upper():
            continue
        dm = DATE_RE.search(line)
        if dm and len(line) < 45:
            tarih = "%04d-%02d-%02d" % (int(dm.group(3)),
                                        MONTHS[dm.group(2)],
                                        int(dm.group(1)))
            continue
        mm = _RF_PROGRAM_LINE_RE.match(line)
        if mm and slug and tarih:
            rest = re.sub(r"\s*\([^)]*\)\s*$", "", mm.group(3)).strip()
            vm = _RF_VENUE_RE.match(rest)
            if vm:
                saha, ev, dep = (vm.group(1).strip(),
                                 vm.group(2).strip(),
                                 vm.group(3).strip())
            else:
                # Saha eki yazılmamışsa son "Ev-Dep" parçası
                # takımlardır; öncesi saha sayılır ancak
                # takım adı gibi görünüyorsa saha boş kalır.
                tm = re.match(r"^(.+?)\s+([^-]+?)\s*[-–]\s*(.+?)$", rest)
                if tm and len(tm.group(1).split()) >= 2:
                    saha, ev, dep = (tm.group(1).strip(),
                                     tm.group(2).strip(),
                                     tm.group(3).strip())
                else:
                    parts = re.split(r"\s*[-–]\s*", rest, maxsplit=1)
                    if len(parts) != 2:
                        continue
                    saha, ev, dep = "", parts[0].strip(), parts[1].strip()
            if not _valid_team_name(ev) or not _valid_team_name(dep):
                continue
            match = {
                "tarih": tarih,
                "saat": "%02d:%02d" % (int(mm.group(1)),
                                       int(mm.group(2))),
                "ev": ev,
                "dep": dep,
                "saha": saha,
                "skorEv": None,
                "skorDep": None,
                "durum": "oynanacak",
                "_rf_program": True,
            }
            if week:
                match["_rf_hafta"] = week
            key = (slug, tarih, _rf_norm(ev), _rf_norm(dep))
            if key not in seen:
                seen.add(key)
                out.setdefault(slug, []).append(match)
            continue
        # Başlık satırları
        wm = re.search(r"(\d{1,2})\s*\.\s*HAFTA", line, re.I)
        head_slug = _rf_league_slug_for_heading(line)
        if head_slug:
            slug = head_slug
            week = int(wm.group(1)) if wm else None
            continue
        gm = re.match(r"^([1-5])\s*\.\s*GRUP$", line, re.I)
        if gm:
            slug = _rf_league_slug_for_heading(
                "U17 Bölgesel %s.Grup" % gm.group(1))
            continue
        if re.match(r"^(KIRMIZI|BEYAZ)\s+GRUP\b", line, re.I):
            slug = _rf_league_slug_for_heading("BTM " + line)
            week = int(wm.group(1)) if wm else None
            continue
        if wm and len(line) < 60 and _rf_norm(line).endswith("hafta"):
            # Lig adı başlıkta, hafta gövdede (örn. ayrı
            # U17 programları) olabilir.
            if title_slug:
                slug = title_slug
            week = int(wm.group(1))
    return out


def fetch_rf_program(now, cutoff):
    """Son program/hakem haberlerini okur.

    WordPress arama ucundan "maç programı" ve "hakemler"
    başlıkları; son 14 günün haberleri ayrıştırılır.
    Tarihi cutoff'tan eski maçlar atılır."""
    out = {}
    seen_links = set()
    since = (now.date() - timedelta(days=14)).isoformat()
    for term in ("maç programı", "hakemler"):
        if time_left() < 30:
            break
        url = (RF_SITE + "/wp-json/wp/v2/posts?search="
               + urllib.parse.quote(term)
               + "&per_page=10&_fields=date,link,title,content")
        try:
            posts = _rf_http_json(url)
        except Exception as e:
            print("Radyo Futbol program araması olmadı (%s): %s"
                  % (term, _err_text(e)))
            continue
        if not isinstance(posts, list):
            continue
        for post in posts:
            if not isinstance(post, dict):
                continue
            date = (post.get("date") or "")[:10]
            link = post.get("link") or ""
            title = _html_text((post.get("title") or {}).get("rendered"))
            norm_title = _rf_norm(title)
            if date < since or link in seen_links:
                continue
            if not any(k in norm_title for k in
                       ("mac programi", "hakemler", "programi")):
                continue
            seen_links.add(link)
            body = (post.get("content") or {}).get("rendered") or ""
            parsed = parse_rf_program(body, title)
            total = 0
            for slug, matches in parsed.items():
                keep = [m for m in matches
                        if (m.get("tarih") or "") >= cutoff]
                if keep:
                    out.setdefault(slug, []).extend(keep)
                    total += len(keep)
            if total:
                print("Radyo Futbol programı okundu: %s — %d maç"
                      % (title, total))
    return out


def _rf_fixture_groups(page_html):
    m = re.search(r"window\.fiksturLigGruplari\s*=\s*(\[.*?\]);",
                  page_html or "", re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except Exception:
        return []
    return data if isinstance(data, list) else []


def fetch_rf_fixture(now, needed_slugs=None):
    """Fikstür ucundan güncel sezon maçlarını alır.

    needed_slugs verilirse yalnızca o ligler sorulur.
    Liglerde son hafta + bir sonraki hafta (girilmişse
    gelecek fikstür), kupalarda turun tamamı alınır.
    Dönüş: (satırlar, {slug: hafta})."""
    nonce = groups = None
    for _try in range(3):
        page = _rf_http_text(RF_FIKSTUR_PAGE)
        nonce = _rf_nonce_from_page(page)
        groups = _rf_fixture_groups(page)
        if nonce and groups:
            break
    if not nonce or not groups:
        raise OSError("Radyo Futbol fikstür sayfası okunamadı")
    # Güncel sezon: eşlenen liglerdeki en yeni sezon.
    seasons = []
    for group in groups:
        for row in group.get("sezonlar") or []:
            if str(row.get("id")) in RF_LIG_SLUG and row.get("sezon"):
                seasons.append(row["sezon"])
    season = max(seasons) if seasons else ""
    rows = []
    weeks = {}
    for group in groups:
        for row in group.get("sezonlar") or []:
            lig_id = str(row.get("id") or "")
            slug = RF_LIG_SLUG.get(lig_id)
            if not slug or row.get("sezon") != season:
                continue
            if needed_slugs is not None and slug not in needed_slugs:
                continue
            haftalar = [int(w) for w in row.get("haftalar") or []]
            queries = []
            if row.get("tip") == "turnuva" or not haftalar:
                queries = [("", "")]
            else:
                last = max(haftalar)
                queries = [(str(last), ""), (str(last + 1), "")]
                weeks[slug] = max(weeks.get(slug) or 0, last)
            for hafta, tarih in queries:
                if time_left() < 25:
                    print("Radyo Futbol fikstürü süre bütçesiyle "
                          "kesildi.")
                    return rows, weeks
                try:
                    data = _rf_ajax(
                        "get_fikstur_matches",
                        {"tarih": tarih, "lig_id": lig_id,
                         "hafta_no": hafta, "sezon": season},
                        referer=RF_FIKSTUR_PAGE, nonce=nonce)
                except Exception as e:
                    # Gelecek hafta henüz girilmemişse uç
                    # hata/boş döner; bu normaldir.
                    if hafta and haftalar and int(hafta) > max(haftalar):
                        continue
                    print("Radyo Futbol fikstürü alınamadı "
                          "(lig %s hafta %s): %s"
                          % (lig_id, hafta or "-", _err_text(e)))
                    continue
                if isinstance(data, list):
                    rows.extend(_rf_parse({"data": data}, now))
    # Erteleme maçı eski haftada kalır; son iki gün
    # tarihle (ligsiz) de sorulur ki skoru gelsin.
    for delta in (1, 0):
        if time_left() < 25:
            break
        day = (now.date() - timedelta(days=delta)).isoformat()
        try:
            data = _rf_ajax(
                "get_fikstur_matches",
                {"tarih": day, "lig_id": "", "hafta_no": "",
                 "sezon": season},
                referer=RF_FIKSTUR_PAGE, nonce=nonce)
        except Exception as e:
            print("Radyo Futbol tarih sorgusu alınamadı "
                  "(%s): %s" % (day, _err_text(e)))
            continue
        if isinstance(data, list):
            rows.extend(_rf_parse({"data": data}, now))
    seen_ids = set()
    unique = []
    for row in rows:
        rid = row.get("rf_id")
        if rid and rid in seen_ids:
            continue
        seen_ids.add(rid)
        unique.append(row)
    print("Radyo Futbol fikstürü: %d maç alındı." % len(unique))
    return unique, weeks


def _rf_match_note(row):
    lig = _rf_norm(row.get("lig_adi"))
    if "kibris kupasi" in lig:
        m = re.search(r"(\d+)\s*tur", lig)
        return ("%s. Tur" % m.group(1)) if m else "Kupa"
    if "super kupa" in lig:
        return "Final"
    return ""


def _rf_find_existing(matches, tarih, ev, dep):
    """Aynı maçın mevcut kaydı: önce aynı tarih, sonra
    10 gün içinde aynı takımlar (program tarihi yanlış
    yazılmış olabilir; KTFF kaydı kazanır)."""
    best = None
    best_diff = None
    for m in matches or []:
        if _norm_name(m.get("ev")) != _norm_name(ev) \
                or _norm_name(m.get("dep")) != _norm_name(dep):
            continue
        if m.get("tarih") == tarih:
            return m
        try:
            diff = abs((datetime.strptime(m.get("tarih") or "",
                                           "%Y-%m-%d")
                        - datetime.strptime(tarih, "%Y-%m-%d")).days)
        except Exception:
            continue
        if diff <= 10 and (best_diff is None or diff < best_diff):
            best, best_diff = m, diff
    return best


def merge_rf_fixture_program(leagues, league_matches, league_week,
                             fixture_rows, program, universe,
                             known_logos,
                             kaynak_adi="Radyo Futbol"):
    """RF fikstür + program maçlarını eksik doldurma
    olarak birleştirir. KTFF'den bu çalışmada gelen
    kaydın saat/saha/skoru ezilmez; eski/RF kaydında
    programdaki yeni saat/saha güncellenir.
    Dönüş: (eklenen, doldurulan)."""
    added = filled = 0
    slug_set = {slug for _name, slug in leagues}

    def apply_one(slug, cand):
        nonlocal added, filled
        if slug not in slug_set:
            return
        matches = league_matches.setdefault(slug, [])
        ev = _rf_canonical_team(cand.get("ev"), universe, slug)
        dep = _rf_canonical_team(cand.get("dep"), universe, slug)
        tarih = cand.get("tarih") or ""
        if not ev or not dep:
            return
        if tarih:
            cur = _rf_find_existing(matches, tarih, ev, dep)
        else:
            # Tarihsiz toplu sonuç: aynı takımların en yeni
            # geçmiş kaydı doldurulur, yeni maç açılmaz.
            cur = None
            for m in matches:
                if _norm_name(m.get("ev")) == _norm_name(ev) \
                        and _norm_name(m.get("dep")) == \
                        _norm_name(dep) and m.get("tarih"):
                    if cur is None or m["tarih"] > cur["tarih"]:
                        cur = m
            if cur is not None and cur.get("skorEv") is not None:
                return  # skor zaten var; tarihsiz sonuç ezmez
        if cur is None:
            if not tarih or cand.get("_sadece_doldur"):
                return
            match = {
                "tarih": tarih,
                "saat": cand.get("saat") or "",
                "ev": ev,
                "dep": dep,
                "saha": cand.get("saha") or "",
                "skorEv": cand.get("skorEv"),
                "skorDep": cand.get("skorDep"),
                "durum": cand.get("durum") or "oynanacak",
                "_rf_kaynak": True,
            }
            if cand.get("rf_id"):
                match["rfId"] = cand["rf_id"]
            if cand.get("not"):
                match["not"] = cand["not"]
            if cand.get("erteleme"):
                match["erteleme"] = True
            if cand.get("mac_json"):
                match["_rf_mac_json"] = cand["mac_json"]
            # Arma: bilinen takımın KTFF arması korunur;
            # yalnızca armasız/yeni takımda RF logosu alınır.
            for side, name in (("ev", ev), ("dep", dep)):
                logo = cand.get(side + "Logo")
                if logo and _norm_name(name) not in known_logos:
                    match[side + "Logo"] = logo
            matches.append(match)
            added += 1
            return
        changed = False
        stale = bool(cur.get("_eski_kayit") or cur.get("_rf_kaynak")
                     or cur.get("_haber_kaynak"))
        # Erteleme programı: oynanmamış maçın yeni tarihi
        # eski tarihin yerine geçer (skorlu maç taşınmaz).
        if cand.get("erteleme") and cur.get("skorEv") is None:
            if tarih and cur.get("tarih") != tarih:
                if not cur.get("eskiTarih"):
                    cur["eskiTarih"] = cur.get("tarih")
                cur["tarih"] = tarih
                changed = True
            if not cur.get("erteleme"):
                cur["erteleme"] = True
                changed = True
            stale = True
        if cand.get("saha") and (not cur.get("saha") or stale):
            if cur.get("saha") != cand["saha"]:
                cur["saha"] = cand["saha"]
                changed = True
        if cand.get("saat") and (not cur.get("saat") or stale):
            if cur.get("saat") != cand["saat"]:
                cur["saat"] = cand["saat"]
                changed = True
        if cur.get("skorEv") is None and cand.get("skorEv") is not None:
            cur["skorEv"] = cand["skorEv"]
            cur["skorDep"] = cand["skorDep"]
            changed = True
        if cand.get("rf_id") and not cur.get("rfId"):
            cur["rfId"] = cand["rf_id"]
            changed = True
        if cand.get("mac_json") and not cur.get("_rf_mac_json"):
            cur["_rf_mac_json"] = cand["mac_json"]
        if cand.get("not") and not cur.get("not"):
            cur["not"] = cand["not"]
            changed = True
        if changed:
            filled += 1

    for row in fixture_rows or []:
        durum = row.get("durum") or ""
        if durum == "bitti":
            mapped = "oynandi"
        elif durum in RF_CANLI_DURUMLAR:
            mapped = "canli"
        else:
            mapped = "oynanacak"
        apply_one(row["slug"], {
            "tarih": row.get("tarih"),
            "saat": row.get("saat"),
            "ev": row.get("ev"),
            "dep": row.get("dep"),
            "saha": "",
            "skorEv": row.get("skorEv")
                     if durum in RF_CANLI_DURUMLAR or durum == "bitti"
                     else None,
            "skorDep": row.get("skorDep")
                      if durum in RF_CANLI_DURUMLAR or durum == "bitti"
                      else None,
            "durum": mapped,
            "rf_id": row.get("rf_id"),
            "not": _rf_match_note(row),
            "mac_json": row.get("mac_json"),
            "evLogo": row.get("evLogo"),
            "depLogo": row.get("depLogo"),
        })
        if row.get("hafta"):
            slug = row["slug"]
            if (league_week.get(slug) or 0) < row["hafta"]:
                league_week[slug] = row["hafta"]
    for slug, matches in (program or {}).items():
        for cand in matches:
            apply_one(slug, cand)
            hafta = cand.get("_rf_hafta")
            if hafta and (league_week.get(slug) or 0) < hafta:
                league_week[slug] = hafta
    for slug in list(league_matches):
        league_matches[slug] = sorted(
            league_matches[slug],
            key=lambda x: (x.get("tarih") or "", x.get("saat") or ""))
    print("%s fikstür/program/sonuç: %d maç eklendi, "
          "%d kayıt dolduruldu." % (kaynak_adi, added, filled))
    return added, filled


def _rf_table_rows(table_html):
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", table_html,
                         re.S | re.I):
        cells = []
        for td in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr,
                             re.S | re.I):
            cells.append(" ".join(
                html_lib.unescape(re.sub(r"<[^>]+>", " ", td)).split()))
        if cells:
            rows.append(cells)
    return rows


def parse_rf_puan(html_text, leagues, universe):
    """Puan tablosu sayfasındaki 12 lig tablosunu ayrıştırır.
    Dönüş: {lig_adı: [puan satırı]} (bizim puan biçimi)."""
    name_by_slug = {slug: name for name, slug in leagues}
    out = {}
    for m in re.finditer(
            r'<table[^>]*data-lig=["\'](\d+)["\'][^>]*>(.*?)</table>',
            html_text or "", re.S | re.I):
        lig_id, body = m.groups()
        slug = RF_LIG_SLUG.get(lig_id)
        if not slug or slug not in name_by_slug:
            continue
        rows = []
        for cells in _rf_table_rows(body):
            if len(cells) < 9 or not re.match(r"^\d+\.$", cells[0]):
                continue
            try:
                a_y = cells[6].split(":")
                rows.append({
                    "sira": int(cells[0].rstrip(".")),
                    "takim": _rf_canonical_team(cells[1], universe,
                                                 slug),
                    "o": int(cells[2]), "g": int(cells[3]),
                    "b": int(cells[4]), "m": int(cells[5]),
                    "a": int(a_y[0]), "y": int(a_y[1]),
                    "av": int(cells[7]), "p": int(cells[8]),
                })
            except Exception:
                continue
        if rows:
            out[name_by_slug[slug]] = rows
    return out


def parse_rf_gol_kralligi(html_text, leagues, universe):
    """Gol krallığı sayfası: Süper Lig + 1.Lig grupları.
    Dönüş: {lig_adı: [{sira, oyuncu, takim, gol}]}."""
    name_by_slug = {slug: name for name, slug in leagues}
    out = {}
    for m in re.finditer(
            r'class=["\'][^"\']*rf-gk-group[^"\']*["\']'
            r'[^>]*data-league=["\']manual-(\d+)-[^"\']*["\']'
            r'[^>]*>(.*?)</tbody>',
            html_text or "", re.S | re.I):
        lig_id, body = m.groups()
        slug = RF_LIG_SLUG.get(lig_id)
        if not slug or slug not in name_by_slug:
            continue
        rows = []
        for cells in _rf_table_rows(body):
            # Satır: sıra, oyuncu, takım (logo altıyla iki
            # kez gelebilir), gol.
            nums = [c for c in cells if re.match(r"^\d+$", c)]
            rank = next((c for c in cells
                         if re.match(r"^\d+\.$", c)), None)
            if not rank or len(cells) < 4 or not nums:
                continue
            oyuncu = cells[1] if len(cells) > 1 else ""
            takim = cells[2] if len(cells) > 2 else ""
            # Oyuncu hücresinde takım adı da yazar
            # ("Andy Okpe Aslanköy"); sondan atılır.
            o_words, t_words = oyuncu.split(), takim.split()
            if t_words and len(o_words) > len(t_words) and \
                    _rf_norm(" ".join(o_words[-len(t_words):])) \
                    == _rf_norm(takim):
                oyuncu = " ".join(o_words[:-len(t_words)])
            try:
                rows.append({
                    "sira": int(rank.rstrip(".")),
                    "oyuncu": tr_title(oyuncu),
                    "takim": _rf_canonical_team(takim, universe,
                                                 slug),
                    "gol": int(nums[-1]),
                })
            except Exception:
                continue
        if rows:
            out[name_by_slug[slug]] = rows
    return out


def _rf_venue_from_mac_json(mac_json):
    """mac_json içindeki hakem/saha SVG'sinden saha adı.
    PNG görsellerde metin yoktur; boş döner."""
    try:
        items = json.loads(mac_json) if isinstance(mac_json, str) \
            else mac_json
    except Exception:
        return ""
    for item in items or []:
        if not isinstance(item, dict):
            continue
        if item.get("key") != "hakemler_saha":
            continue
        url = item.get("url") or ""
        if not url.lower().endswith(".svg"):
            return ""
        try:
            svg = _rf_http_text(url, timeout=12)
        except Exception:
            return ""
        texts = [" ".join(html_lib.unescape(t).split())
                 for t in re.findall(r"<text[^>]*>(.*?)</text>",
                                     svg, re.S | re.I)]
        for i, text in enumerate(texts):
            if _rf_norm(text) in ("saha stat", "saha", "stat") \
                    and i + 1 < len(texts):
                return texts[i + 1]
    return ""


def apply_rf_match_details(leagues, league_matches, now,
                           max_details=20):
    """RF maç detayı: eksik olayları ve (SVG varsa) sahayı
    doldurur. KTFF olayı dolu maça dokunulmaz; RF olayı
    yalnızca KTFF gol dakikası skoru karşılamıyorsa ve
    RF karşılıyorsa alınır (apply_radyo_futbol kuralı)."""
    if time_left() < 35:
        return 0
    cutoff = (now.date() - timedelta(days=21)).isoformat()
    tasks = []
    for _name, slug in leagues:
        for m in league_matches.get(slug) or []:
            if not m.get("rfId") or (m.get("tarih") or "") < cutoff:
                continue
            if m.get("skorEv") is None:
                continue
            total = (m.get("skorEv") or 0) + (m.get("skorDep") or 0)
            ktff_evs = _ktff_only(m.get("olaylar")
                                  or m.get("_old_evs"))
            if goal_dk_coverage(ktff_evs) >= total and total > 0:
                continue
            tasks.append(m)
    tasks.sort(key=lambda m: (m.get("tarih") or "",
                              m.get("saat") or ""), reverse=True)
    done = 0
    nonce = None
    for m in tasks[:max_details]:
        if time_left() < 25:
            break
        try:
            if nonce is None:
                for _try in range(3):
                    page = _rf_http_text(RF_FIKSTUR_PAGE)
                    nonce = _rf_nonce_from_page(page)
                    if nonce:
                        break
            data = _rf_ajax("get_match_details",
                            {"mac_id": m["rfId"]},
                            referer=RF_PAGE, nonce=nonce)
        except Exception as e:
            print("Radyo Futbol detayı alınamadı: %s - %s (%s)"
                  % (m.get("ev"), m.get("dep"), _err_text(e)))
            continue
        if not isinstance(data, dict):
            continue
        rf_evs = _rf_convert_events(
            _rf_raw_events(data.get("olaylar")),
            m.get("ev"), m.get("dep"))
        total = (m.get("skorEv") or 0) + (m.get("skorDep") or 0)
        if rf_evs and goal_coverage(rf_evs) >= total \
                and goal_coverage(rf_evs) <= total:
            _carry_approx_minutes(
                list(m.get("_old_evs") or [])
                + list(m.get("olaylar") or []), rf_evs)
            m["olaylar"] = rf_evs
            done += 1
            print("Radyo Futbol detayı doldurdu: %s - %s "
                  "(%d olay)" % (m.get("ev"), m.get("dep"),
                                 len(rf_evs)))
        if not m.get("saha"):
            venue = _rf_venue_from_mac_json(m.get("_rf_mac_json"))
            if venue:
                m["saha"] = venue
        kadrolar = data.get("kadrolar")
        if kadrolar and not m.get("kadrolar"):
            m["kadrolar"] = kadrolar
    return done


# --- Haber siteleri yedeği (Caner, 2026-12-27) ---
# "Hepsini birden yapalım": Radyo Futbol'a ek olarak
# Tribün Kıbrıs + Nmedya Kıbrıs (program/saha/sonuç/puan)
# ve CYSPORT + Ada Sporu (golcü/dakika) birlikte çalışır.
# KTFF hazırda durur ve birincildir; haber siteleri
# yalnızca eksik maçı/alanı doldurur, KTFF/RF kaydını
# ezmez. Her kaynak ayrı try içinde çalışır: biri
# engellenirse/çökerse diğerleri devam eder. Siteler
# WordPress'tir; herkese açık wp-json arama ucu kullanılır
# (hesap/anahtar yok, korumayı aşma yok).
HABER_PROGRAM_SITELER = (
    ("Tribün Kıbrıs", "https://tribunkibris.com"),
    ("Nmedya Kıbrıs", "https://nmedyakibris.com"),
)
HABER_GOLCU_SITELER = (
    ("CYSPORT", "https://cysport.tv"),
    ("Ada Sporu", "https://www.adasporu.com"),
)
HABER_GUN = 14            # program/sonuç/puan haberi yaşı
HABER_GOLCU_MAC_ENFAZLA = 12   # çalışmada golcü aranan maç
HABER_GOLCU_GUN = 21      # golcü aranan maç yaşı


def _wp_search_posts(base, term, per_page=10):
    """WordPress arama ucundan haberler; hata yükselir,
    çağıran kaynağı atlayıp diğerleriyle devam eder."""
    url = (base + "/wp-json/wp/v2/posts?search="
           + urllib.parse.quote(term)
           + "&per_page=%d&orderby=date&order=desc"
           "&_fields=date,link,title,content" % per_page)
    posts = json.loads(_rf_http_text(url, referer=base + "/"))
    return posts if isinstance(posts, list) else []


def _haber_search_posts(base, term, per_page=10):
    """Haber arama: önce WordPress REST, olmazsa sitenin
    kendi arama sayfası (?s=) + haber sayfaları.

    CYSPORT/Ada Sporu'nda REST kapalı olabilir; arama
    sayfası herkese açık normal yoldur. Dönüş, REST
    biçiminde sözlük listesi. İki yol da olmazsa hata
    yükselir, çağıran kaynağı atlar."""
    try:
        posts = _wp_search_posts(base, term, per_page)
        if posts:
            return posts
    except Exception as e:
        print("REST araması olmadı (%s %s); site araması "
              "deneniyor." % (base, _err_text(e)))
    host = urllib.parse.urlparse(base).hostname or ""
    search_url = base + "/?s=" + urllib.parse.quote_plus(term)
    html_text = _rf_http_text(search_url, referer=base + "/")
    links = []
    for href in re.findall(r'href=["\']([^"\']+)["\']',
                           html_text or ""):
        url = urllib.parse.urljoin(base + "/", html_lib.unescape(href))
        parsed = urllib.parse.urlparse(url)
        if parsed.hostname != host or parsed.path in ("", "/"):
            continue
        if any(k in parsed.path for k in
               ("/category/", "/kategori/", "/tag/", "/etiket/",
                "/author/", "/page/", "/wp-", ".jpg", ".png")):
            continue
        if url not in links:
            links.append(url)
        if len(links) >= per_page:
            break
    posts = []
    for url in links[:5]:
        if time_left() < 20:
            break
        try:
            article = _rf_http_text(url, referer=search_url)
        except Exception as e:
            print("Haber sayfası alınamadı: %s (%s)"
                  % (url, _err_text(e)))
            continue
        date = ""
        dm = re.search(
            r'(?:article:published_time|datePublished|'
            r'datetime)=["\'](\d{4}-\d{2}-\d{2})', article or "")
        if dm:
            date = dm.group(1)
        tm = re.search(r"<title[^>]*>(.*?)</title>",
                       article or "", re.S | re.I)
        posts.append({
            "date": date, "link": url,
            "title": {"rendered": _html_text(tm.group(1))
                      if tm else ""},
            "content": {"rendered": article},
        })
    if not posts:
        raise OSError("arama sonucu yok: %s" % base)
    return posts


def _wp_post_parts(post):
    title = _html_text((post.get("title") or {}).get("rendered"))
    body = (post.get("content") or {}).get("rendered") or ""
    return (post.get("date") or "")[:10], post.get("link") or "", \
        title, body


_HABER_SONUC_RE = re.compile(
    r"^(.+?)\s*[–—-]\s*(.+?)(?:,|:)?\s+(\d{1,2})\s*[–—-]\s*"
    r"(\d{1,2})(?:\s*\(.*\))?$")


def parse_haber_sonuclar(html_text, title=""):
    """Toplu sonuç haberinden skorlar.

    Biçim: lig başlığı altında "Ev – Dep, 4 – 1" satırları
    (örn. Tribün Kıbrıs puan durumu haberleri). Tarih
    satırı varsa maç tarihi yazılır; yoksa tarih boş kalır
    ve kayıt yalnızca mevcut maçı doldurur (yeni maç
    oluşturmaz). Dönüş: {slug: [maç]}."""
    lines = _rf_html_lines(html_text)
    slug = _rf_league_slug_for_heading(title)
    baglam = _haber_baglam_slug(title) or _haber_baglam_slug(
        " ".join(lines[:12]))
    tarih = ""
    out = {}
    seen = set()
    for line in lines:
        if "(BAY)" in line.upper():
            continue
        dm = DATE_RE.search(line)
        if dm and len(line) < 45:
            tarih = "%04d-%02d-%02d" % (int(dm.group(3)),
                                        MONTHS[dm.group(2)],
                                        int(dm.group(1)))
            continue
        grup = _haber_grup_slug(line, baglam)
        if grup:
            slug = grup
            continue
        head_slug = _rf_league_slug_for_heading(line)
        if head_slug and not re.search(r"\d\s*[–—-]\s*\d", line):
            slug = head_slug
            continue
        if not slug:
            continue
        em = re.match(r"^(.+?)\s*[–—-]\s*(.+?)\s*[:,-]?\s*"
                      r"(ertelendi|oynanamadı|oynanmadı)\.?$",
                      line, re.I)
        if em and _valid_team_name(em.group(1).strip()) \
                and _valid_team_name(em.group(2).strip()):
            out.setdefault(slug, []).append({
                "tarih": tarih, "saat": "",
                "ev": em.group(1).strip(),
                "dep": em.group(2).strip(), "saha": "",
                "skorEv": None, "skorDep": None,
                "durum": "oynanacak", "erteleme": True,
                "_sadece_doldur": not tarih,
            })
            continue
        m = _HABER_SONUC_RE.match(line)
        if not m:
            continue
        ev, dep = m.group(1).strip(" -–—"), m.group(2).strip(" -–—")
        # Program satırı ("14.00 Saha Ev-Dep") sonuç değildir.
        if re.match(r"^\d{1,2}[.:]\d{2}\b", ev):
            continue
        if not _valid_team_name(ev) or not _valid_team_name(dep):
            continue
        key = (slug, tarih, _rf_norm(ev), _rf_norm(dep))
        if key in seen:
            continue
        seen.add(key)
        out.setdefault(slug, []).append({
            "tarih": tarih,
            "saat": "",
            "ev": ev,
            "dep": dep,
            "saha": "",
            "skorEv": int(m.group(3)),
            "skorDep": int(m.group(4)),
            "durum": "oynandi",
            "_sadece_doldur": not tarih,
        })
    return out


def _haber_puan_satiri(cells, header, slug, universe, sira_yedek):
    row = dict(zip(header, cells))
    takim = row.get("takim") or ""
    if not takim:
        return None
    try:
        return {
            "sira": int(re.sub(r"\D", "", row.get(
                "#", row.get("sira", ""))) or sira_yedek),
            "takim": _rf_canonical_team(takim, universe, slug),
            "o": int(row["o"]), "g": int(row["g"]),
            "b": int(row["b"]), "m": int(row["m"]),
            "a": int(row["a"]), "y": int(row["y"]),
            "av": int(str(row["av"]).replace("+", "")),
            "p": int(row.get("puan", row.get("p"))),
        }
    except Exception:
        return None


def parse_haber_puan(html_text, title, leagues, universe):
    """Puan durumu haberindeki tabloları ayrıştırır.

    Tek lig haberinde lig başlıktan bulunur; BTM/A2 gibi
    çok tablolu haberlerde her tablo, hemen üstündeki
    başlığa göre eşleştirilir (sıraya göre değil; Tribün
    BTM'de önce Beyaz sonra Kırmızı verir). Tablo bazen
    düz metin satırıdır. Dönüş: {lig_adı: [puan satırı]}."""
    name_by_slug = {slug: name for name, slug in leagues}
    out = {}
    title_slug = _rf_league_slug_for_heading(title)
    baglam = _haber_baglam_slug(title)
    # HTML tablolar: tablo öncesi son başlıklar ligi söyler.
    pos = 0
    for tm in re.finditer(r"<table[^>]*>(.*?)</table>",
                          html_text or "", re.S | re.I):
        before = _rf_html_lines((html_text or "")[pos:tm.start()])
        pos = tm.end()
        slug = None
        for line in reversed(before[-6:]):
            slug = _haber_grup_slug(line, baglam) or \
                _rf_league_slug_for_heading(line)
            if slug:
                break
        slug = slug or title_slug
        if not slug or slug not in name_by_slug:
            continue
        if name_by_slug[slug] in out:
            continue  # Genel/İç/Dış: ilki (genel) alınır
        rows, header = [], None
        for cells in _rf_table_rows(tm.group(1)):
            norm = [_rf_norm(c) for c in cells]
            if "takim" in norm and ("puan" in norm or "p" in norm):
                header = norm
                continue
            if header is None or len(cells) < len(header):
                continue
            row = _haber_puan_satiri(cells, header, slug,
                                     universe, len(rows) + 1)
            if row:
                rows.append(row)
        if len(rows) >= 4:
            out[name_by_slug[slug]] = rows
    if out:
        return out
    # Düz metin tablo: "1 Doğan Türk Birliği 12 10 2 0 40 9
    # +31 32" satırları, üstünde lig başlığı.
    slug = title_slug
    rows_by_slug = {}
    plain_re = re.compile(
        r"^(\d{1,2})\.?\s+(.+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+"
        r"(\d+)\s+(\d+)\s+(\d+)\s+([+-]?\d+)\s+(\d+)$")
    for line in _rf_html_lines(html_text):
        grup = _haber_grup_slug(line, baglam)
        head = grup or _rf_league_slug_for_heading(line)
        if head and not plain_re.match(line):
            slug = head
            continue
        m = plain_re.match(line)
        if not m or not slug or slug not in name_by_slug:
            continue
        rows_by_slug.setdefault(slug, []).append({
            "sira": int(m.group(1)),
            "takim": _rf_canonical_team(m.group(2), universe, slug),
            "o": int(m.group(3)), "g": int(m.group(4)),
            "b": int(m.group(5)), "m": int(m.group(6)),
            "a": int(m.group(7)), "y": int(m.group(8)),
            "av": int(m.group(9)), "p": int(m.group(10)),
        })
    for slug, rows in rows_by_slug.items():
        if len(rows) >= 4:
            out[name_by_slug[slug]] = rows
    return out


def _haber_baglam_slug(text):
    """Başlık/gövde bağlamı: grup başlıklarının hangi lige
    ait olduğunu söyler (BTM / U17 Bölgesel / Elit)."""
    n = _rf_norm(text)
    if "btm" in n:
        return "btm"
    if "bolgesel" in n:
        return "bolgesel"
    if "elit" in n:
        return "u17-elit-lig-245"
    return None


def _haber_grup_slug(line, baglam):
    n = _rf_norm(line)
    if n.startswith("kirmizi grup"):
        return "digiturk-kibris-btm-1lig-kirmizi-grup"
    if n.startswith("beyaz grup"):
        return "digiturk-kibris-btm-1lig-beyaz-grup"
    m = re.match(r"^([1-5]) grup$", n)
    if m and baglam == "bolgesel":
        return _rf_league_slug_for_heading(
            "U17 Bölgesel %s.Grup" % m.group(1))
    return None


def parse_haber_program(html_text, title=""):
    """Program haberi: RF/Nmedya biçimi + Tribün biçimi.

    Tribün Kıbrıs (BTM/U17): grup başlığı, "26 Aralık 2026
    Cumartesi, Saat 14.00" başlığı, altında "Saha, Ev –
    Dep, Hakem" satırları (eski haberlerde sıra ters
    olabilir; saha Stadı/Sahası parçasıyla tanınır).
    Dönüş: {slug: [maç]}."""
    out = parse_rf_program(html_text, title)
    lines = _rf_html_lines(html_text)
    baglam = _haber_baglam_slug(title) or _haber_baglam_slug(
        " ".join(lines[:12]))
    slug = _rf_league_slug_for_heading(title)
    if baglam == "u17-elit-lig-245":
        slug = baglam
    tarih = saat = ""
    seen = {(sl, m.get("tarih"), _rf_norm(m.get("ev")),
             _rf_norm(m.get("dep")))
            for sl, ms in out.items() for m in ms}
    for line in lines:
        if "(BAY)" in line.upper():
            continue
        grup = _haber_grup_slug(line, baglam)
        if grup:
            slug = grup
            continue
        head = _rf_league_slug_for_heading(line)
        if head and not re.search(r"\d\s*[–—-]\s*\d", line) \
                and len(line) < 60:
            slug = head
            continue
        dm = DATE_RE.search(line)
        if dm and len(line) < 60:
            tarih = "%04d-%02d-%02d" % (int(dm.group(3)),
                                        MONTHS[dm.group(2)],
                                        int(dm.group(1)))
            tm = re.search(r"[Ss]aat\s*(\d{1,2})[.:](\d{2})", line)
            saat = ("%02d:%02d" % (int(tm.group(1)),
                                   int(tm.group(2)))) if tm else ""
            continue
        if not slug or not tarih or "," not in line:
            continue
        if re.match(r"^\d{1,2}[.:]\d{2}\s", line):
            continue  # RF biçimi zaten ayrıştırıldı
        parts = [x.strip() for x in line.split(",") if x.strip()]
        saha = ev = dep = ""
        for part in parts:
            if re.search(r"(Stadı|Sahası|Stadyumu)$", part) \
                    and "–" not in part and " - " not in part:
                saha = part
            elif "–" in part or " - " in part:
                tm2 = re.split(r"\s*[–—-]\s*", part, maxsplit=1)
                if len(tm2) == 2:
                    ev, dep = tm2[0].strip(), tm2[1].strip()
        if not ev or not dep:
            continue
        if not _valid_team_name(ev) or not _valid_team_name(dep):
            continue
        key = (slug, tarih, _rf_norm(ev), _rf_norm(dep))
        if key in seen:
            continue
        seen.add(key)
        out.setdefault(slug, []).append({
            "tarih": tarih, "saat": saat, "ev": ev, "dep": dep,
            "saha": saha, "skorEv": None, "skorDep": None,
            "durum": "oynanacak", "_rf_program": True,
        })
    return out


def fetch_haber_program_sonuc(site_name, base, now, cutoff):
    """Bir haber sitesinden program + toplu sonuç maçları.

    Dönüş: {slug: [maç]}. Site engellerse hata yükselir;
    çağıran bu kaynağı atlar, diğerleri devam eder."""
    out = {}
    seen_links = set()
    since = (now.date() - timedelta(days=HABER_GUN)).isoformat()
    for term in ("hakemler", "maç programı", "puan durumu",
                 "sonuçlar", "panorama", "erteleme",
                 "kadınlar ligi",
                 "programı ve maçları yönetecek hakemler"):
        if time_left() < 30:
            break
        try:
            posts = _haber_search_posts(base, term)
        except Exception as e:
            print("%s araması olmadı (%s): %s"
                  % (site_name, term, _err_text(e)))
            continue
        for post in posts:
            if not isinstance(post, dict):
                continue
            date, link, title, body = _wp_post_parts(post)
            if date < since or link in seen_links:
                continue
            norm_title = _rf_norm(title)
            # Tribün program başlıkları değişkendir
            # ("...HEYECANLI GÜN"); gövdedeki sabit cümle
            # de kabul edilir.
            if not any(k in norm_title for k in
                       ("hakemler", "mac programi", "programi",
                        "puan durumu", "sonuclar", "panorama",
                        "erteleme", "kadinlar", "haftanin")) \
                    and "yonetecek hakemler" not in _rf_norm(
                        _html_text(body)):
                continue
            seen_links.add(link)
            total = 0
            erteleme_haberi = "erteleme" in norm_title
            for parsed in (parse_haber_program(body, title),
                           parse_haber_sonuclar(body, title)):
                if erteleme_haberi:
                    for ms in parsed.values():
                        for m in ms:
                            if m.get("skorEv") is None:
                                m["erteleme"] = True
                for slug, matches in parsed.items():
                    keep = []
                    for m in matches:
                        if m.get("tarih") and m["tarih"] < cutoff:
                            continue
                        # Program maçı haber tarihinden
                        # belirgin geçmişte olamaz (Nmedya
                        # 19 Aralık haberinde A2 tarihleri
                        # bir hafta eski yazılmıştı); sonuç
                        # satırı geçmiş tarihli olabilir.
                        if (date and m.get("tarih")
                                and m.get("skorEv") is None
                                and m["tarih"] < (
                                    datetime.strptime(
                                        date, "%Y-%m-%d")
                                    - timedelta(days=1)
                                ).strftime("%Y-%m-%d")):
                            print("%s program tarihi şüpheli, "
                                  "atlandı: %s %s - %s (haber %s)"
                                  % (site_name, m["tarih"],
                                     m.get("ev"), m.get("dep"),
                                     date))
                            continue
                        keep.append(m)
                    if keep:
                        out.setdefault(slug, []).extend(keep)
                        total += len(keep)
            if total:
                print("%s program/sonuç okundu: %s — %d maç"
                      % (site_name, title, total))
    return out


def fetch_haber_puan(site_name, base, leagues, universe, now):
    """Bir haber sitesinden eksik liglerin puan tabloları.

    Dönüş: {lig_adı: [satır]}; hata yükselirse çağıran
    bu kaynağı atlar."""
    out = {}
    seen_links = set()
    since = (now.date() - timedelta(days=HABER_GUN)).isoformat()
    for term in ("puan durumu", "puan tablosu"):
        if time_left() < 25:
            break
        try:
            posts = _haber_search_posts(base, term)
        except Exception as e:
            print("%s puan araması olmadı (%s): %s"
                  % (site_name, term, _err_text(e)))
            continue
        for post in posts:
            if not isinstance(post, dict):
                continue
            date, link, title, body = _wp_post_parts(post)
            if date < since or link in seen_links:
                continue
            if "puan" not in _rf_norm(title):
                continue
            seen_links.add(link)
            for name, rows in parse_haber_puan(
                    body, title, leagues, universe).items():
                if name not in out and rows:
                    out[name] = rows
                    print("Puan %s'dan: %s — %d takım"
                          % (site_name, name, len(rows)))
    return out


_HABER_GOL_RE = re.compile(
    r"^(?:[-•*]\s*)?(?:dk\.?\s*)?(\d{1,3}(?:\+\d{1,2})?)\s*['’]"
    r"\s*(.+?)(?:\s*\(([^)]+)\))?\s*$", re.I)
_HABER_GOL_DK_RE = re.compile(
    r"^(?:[-•*]\s*)?dk\.?\s*(\d{1,3}(?:\+\d{1,2})?)\s*[:.\-]?\s*"
    r"(.+?)(?:\s*\(([^)]+)\))?\s*$", re.I)


def _haber_taraf(paren, ev_name, dep_name):
    """Parantezdeki takım adından taraf: 0 ev, 1 dep,
    None bilinmiyor. Baş harf kısaltması da tanınır
    (DTB = Doğan Türk Birliği, MTG = Mağusa Türk Gücü)."""
    if not paren:
        return None
    s_ev = _rf_name_score(paren, ev_name)
    s_dep = _rf_name_score(paren, dep_name)
    alias = _RF_TEAM_ALIASES.get(_rf_norm(paren))
    if alias:
        s_ev = max(s_ev, _rf_name_score(alias, ev_name))
        s_dep = max(s_dep, _rf_name_score(alias, dep_name))
    pn = _rf_norm(paren).replace(" ", "")
    if len(pn) >= 2:
        for cand, which in ((ev_name, "ev"), (dep_name, "dep")):
            initials = "".join(
                w[0] for w in _rf_norm(_team_core(cand)).split()
                if w)
            if pn == initials:
                if which == "ev":
                    s_ev = max(s_ev, 2)
                else:
                    s_dep = max(s_dep, 2)
    if s_ev and not s_dep:
        return 0
    if s_dep and not s_ev:
        return 1
    if s_ev > s_dep:
        return 0
    if s_dep > s_ev:
        return 1
    return None


def _haber_gol_olayi(dk, oyuncu, side, ev_name, dep_name,
                     pen=False, kk=False):
    takim = ev_name if side == 0 else dep_name
    if kk:
        # Bizim biçim: takim oyuncunun takımı, gol karşıya
        # yazılır (KTFF biçimi).
        takim = dep_name if side == 0 else ev_name
    oyuncu = tr_title(re.sub(
        r"\s*\((kendi kalesine|penaltı|penalti|p|kk)\)$", "",
        oyuncu.strip(" -"), flags=re.I))
    if kk:
        oyuncu += " (kendi kalesine)"
    elif pen:
        oyuncu += " (Penaltı)"
    return {"dk": dk, "tur": "gol", "oyuncu": oyuncu,
            "takim": takim, "_haber": 1}


def _parse_gol_satiri(line, ev_name, dep_name):
    """Tek satırlık liste golleri: "13' Ali (Çetinkaya)",
    "90+3' Muhittin (P) (DTB)", "Dk.13 Ali ..."."""
    m = _HABER_GOL_RE.match(line) or _HABER_GOL_DK_RE.match(line)
    if not m:
        return None
    dk, rest, paren = m.group(1), m.group(2).strip(), \
        (m.group(3) or "").strip()
    # Satır içi gruplu yazım tek satır sayılmaz; inline
    # ayrıştırıcıya bırakılır.
    if re.search(r"(?:dk\.?\s*\d|,\s*\d{1,3}\s*['’])",
                 rest, re.I):
        return None
    pen = False
    pm = re.match(r"^(.*?)\s*\(([^)]+)\)\s*$", rest)
    if pm and paren and _rf_norm(pm.group(2)) in (
            "p", "penalti", "pen"):
        pen = True
        rest = pm.group(1).strip()
    if _rf_norm(paren) in ("p", "penalti", "pen"):
        pen, paren = True, ""
    kk = "kendi kalesine" in _rf_norm(rest + " " + paren) \
        or _rf_norm(paren) == "kk"
    oyuncu = re.sub(r"\s*\((?:kendi kalesine|penaltı|penalti|p|kk)\)",
                    "", rest, flags=re.I).strip(" -")
    if not oyuncu or len(oyuncu.split()) > 5:
        return None
    side = _haber_taraf(paren, ev_name, dep_name)
    if side is None:
        return None
    return _haber_gol_olayi(dk, oyuncu, side, ev_name, dep_name,
                            pen=pen, kk=kk)


def _parse_gol_inline(text, ev_name, dep_name):
    """Satır içi gruplu Goller satırı (Ada Sporu/CYSPORT).

    Biçimler:
    - "Dk 10, Dk 76 pen Yusuf İbrahim (Değirmenlik).
       Dk 53, Dk 73 pen Fofana, Dk 54 Bamba (CB Gençlik Gücü)."
    - "14. Hüseyin Deynekli, 46. ve 70. (penaltı) Emmanuel
       Ernest (Mağusa Türk Gücü); 55. Arcan Erçelik (...)"
    - "Amara Fofana (6, 76), Issiaka Bamba (60) |
       Andy Okpe (28)" (isim önce; | öncesi ev, sonrası dep)
    - "17. Dk. Emirhan, 62. Dk. Diallo (Mesarya), ..."
    Tarafı bulunamayan grup atılır."""
    text = " ".join((text or "").split()).strip(" .")
    if not text:
        return []
    events = []
    # İsim önce biçimi
    if "|" in text and re.search(r"\((?:\d{1,3}(?:\+\d{1,2})?"
                                 r"['’]?(?:\s*,\s*\d{1,3}"
                                 r"(?:\+\d{1,2})?['’]?)*)\)", text):
        for side, part in enumerate(text.split("|")[:2]):
            for nm in re.finditer(
                    r"([A-ZÇĞİÖŞÜ][\wÇĞİÖŞÜçğışöü.'-]*(?:\s+"
                    r"[A-ZÇĞİÖŞÜ][\wÇĞİÖŞÜçğışöü.'-]*){0,3})\s*"
                    r"\(([\d+,'’\s]+)\)", part):
                for dk in re.findall(r"\d{1,3}(?:\+\d{1,2})?",
                                     nm.group(2)):
                    events.append(_haber_gol_olayi(
                        dk, nm.group(1), side, ev_name, dep_name))
        if events:
            return events
    # Takım grupları: takım parantezi grubun sonunda gelir;
    # önceki parantezden bu paranteze kadar olan metin o
    # takımındır (liste virgülle aynı satırda da olabilir).
    team_marks = []
    for tm in re.finditer(r"\(([^)]+)\)", text):
        side = _haber_taraf(tm.group(1), ev_name, dep_name)
        if side is not None:
            team_marks.append((tm.start(), tm.end(), side))
    if not team_marks:
        return events
    minute_re = re.compile(
        r"(?:dk\.?\s*)?(\d{1,3}(?:\+\d{1,2})?)\s*"
        r"(?:['’]|\.\s*dk\.?|dk\.?|\.)?\s*"
        r"(\(penaltı\)|\(pen\.?\)|\(p\)|pen\.?)?\s*", re.I)
    prev_end = 0
    for mark_start, mark_end, side in team_marks:
        seg = text[prev_end:mark_start]
        prev_end = mark_end
        found = []
        pos = 0
        while pos < len(seg):
            mm = minute_re.search(seg, pos)
            if not mm:
                break
            # Dakika işareti olmalı: dk/'/nokta ya da uzatma
            token = mm.group(0)
            if not re.search(r"(dk|['’]|\.|\+)", token, re.I):
                pos = mm.end()
                continue
            dk, pen = mm.group(1), bool(mm.group(2))
            rest = seg[mm.end():]
            nxt = re.search(
                r",?\s*(?:ve\s+)?(?:dk\.?\s*\d{1,3}"
                r"(?:\+\d{1,2})?\b|\d{1,3}(?:\+\d{1,2})?\s*"
                r"(?:['’]|\.\s*dk\.?|dk\.?|\.)"
                r"|\d{1,3}\+\d{1,2}\b)", rest, re.I)
            name = (rest[:nxt.start()] if nxt else rest)
            name = name.strip(" ,.;")
            name = re.sub(r"^(ve|ile)\s+", "", name, flags=re.I)
            kk = "kendi kalesine" in _rf_norm(name) \
                or _rf_norm(name).endswith(" kk")
            if re.search(r"\((?:p|penaltı|penalti|pen\.?)\)",
                         name, re.I):
                pen = True
            name = re.sub(
                r"\s*\((?:kendi kalesine|kk|p|penaltı|"
                r"penalti|pen\.?)\)", "", name,
                flags=re.I).strip(" ,.;")
            if name and len(name.split()) <= 5 \
                    and _valid_team_name(name):
                found.append([dk, pen, kk, name])
            else:
                found.append([dk, pen, kk, None])
            if not nxt:
                break
            pos = mm.end() + nxt.start()
            skip = re.match(r",?\s*(?:ve\s+)?", seg[pos:], re.I)
            if skip:
                pos += skip.end()
        next_name = None
        for item in reversed(found):
            if item[3]:
                next_name = item[3]
            elif next_name:
                item[3] = next_name
        for dk, pen, kk, name in found:
            if name:
                events.append(_haber_gol_olayi(
                    dk, name, side, ev_name, dep_name,
                    pen=pen, kk=kk))
    return events


def parse_haber_golculer(html_text, ev_name, dep_name):
    """Maç raporundan gol (ve varsa kırmızı kart) olayları.

    Liste biçimi (CYSPORT) ve satır içi gruplu biçim
    (Ada Sporu/CYSPORT) desteklenir; "Stat:"/"Yer:" saha,
    "Kırmızı Kart:" satırı kart olarak alınır. Tarafı
    bulunamayan gol atılır. Dönüş: (olaylar, saha)."""
    lines = _rf_html_lines(html_text)
    events = []
    saha = ""
    in_goals = False
    inline_parts = []
    for line in lines:
        norm = _rf_norm(line)
        if norm.startswith(("stat ", "saha ", "yer ")):
            saha = re.sub(r"^(Stat|Saha|Yer)\s*:\s*", "", line,
                          flags=re.I).strip()
            in_goals = False
            continue
        if norm.startswith("kirmizi kart"):
            in_goals = False
            rest = re.sub(r"^Kırmızı Kart(?:lar)?\s*:\s*", "",
                          line, flags=re.I)
            for part in re.split(r";\s*", rest):
                ev = _parse_gol_satiri(part.strip(), ev_name,
                                       dep_name)
                if ev:
                    ev["tur"] = "kirmizi"
                    ev["oyuncu"] = re.sub(
                        r"\s*\((Penaltı|kendi kalesine)\)$", "",
                        ev["oyuncu"])
                    events.append(ev)
            continue
        gm = re.search(r"Goller?\s*:\s*(.*)$", line, re.I)
        if gm or norm in ("goller", "gol"):
            in_goals = True
            rest = gm.group(1).strip() if gm else ""
            if rest:
                ev = _parse_gol_satiri(rest, ev_name, dep_name)
                if ev:
                    events.append(ev)
                else:
                    inline_parts.append(rest)
            continue
        if in_goals and norm.startswith(
                ("hakem", "sari", "teknik", "kadrolar",
                 "ilk 11", "macin", "mac bilgileri")):
            in_goals = False
            continue
        if not in_goals:
            continue
        ev = _parse_gol_satiri(line, ev_name, dep_name)
        if ev:
            events.append(ev)
        elif re.search(r"\d{1,3}\s*(?:['’]|dk)", line, re.I):
            inline_parts.append(line)
    if inline_parts:
        goals = [e for e in events if e.get("tur") == "gol"]
        inline = _parse_gol_inline(" ".join(inline_parts),
                                   ev_name, dep_name)
        # Liste zaten doluysa satır içi yinelenen sayılmaz.
        if len(inline) > len(goals):
            events = [e for e in events
                      if e.get("tur") != "gol"] + inline
    events.sort(key=_rf_dk_num)
    return events[:60], saha


# CYSPORT/Ada Sporu'nda REST/arama yok; keşif sitemap ile.
_HABER_SITEMAP_CACHE = {}
_HABER_ARTICLE_CACHE = {}


def _haber_sitemap_entries(base):
    """Sitemap kayıtları: [(url, lastmod, başlık)].

    CYSPORT: sitemap-news.xml (son günler, başlıklı) +
    aylık sitemap; Ada Sporu: tek sitemap.xml."""
    if base in _HABER_SITEMAP_CACHE:
        return _HABER_SITEMAP_CACHE[base]
    entries = []
    urls = [base + "/sitemap.xml"]
    if "cysport" in base:
        urls.insert(0, base + "/sitemap-news.xml")
    seen = set()
    for sm_url in urls:
        try:
            xml = _rf_http_text(sm_url, referer=base + "/",
                                timeout=15)
        except Exception as e:
            print("Sitemap alınamadı: %s (%s)"
                  % (sm_url, _err_text(e)))
            continue
        # Aylık sitemap bağlantıları (CYSPORT)
        for loc in re.findall(r"<loc>([^<]+)</loc>", xml or ""):
            loc = html_lib.unescape(loc.strip())
            if "sitemap" in loc and loc.endswith(".xml") \
                    and loc not in urls:
                urls.append(loc)
        for block in re.findall(r"<url>(.*?)</url>", xml or "",
                                re.S):
            lm = re.search(r"<loc>([^<]+)</loc>", block)
            if not lm:
                continue
            url = html_lib.unescape(lm.group(1).strip())
            if url in seen or url.endswith(".xml"):
                continue
            seen.add(url)
            dm = re.search(r"<lastmod>(\d{4}-\d{2}-\d{2})",
                           block)
            tm = re.search(r"<news:title>(.*?)</news:title>",
                           block, re.S)
            entries.append((url, dm.group(1) if dm else "",
                            _html_text(tm.group(1)) if tm else ""))
    _HABER_SITEMAP_CACHE[base] = entries
    return entries


def _haber_golcu_posts(base, match, now):
    """Sitemap'ten maç günü çevresindeki rapor adayları.

    Maç tarihi ile +2 gün arasında yayımlanmış (lastmod)
    haberler çekilir; gövdede iki takım da aranır
    (çağıran süzer). Makaleler çalışma içinde önbellekli."""
    tarih = match.get("tarih") or ""
    try:
        start = datetime.strptime(tarih, "%Y-%m-%d").date()
    except Exception:
        start = now.date()
    lo = start.isoformat()
    hi = (start + timedelta(days=3)).isoformat()
    cands = [(url, mod, title)
             for url, mod, title in _haber_sitemap_entries(base)
             if not mod or lo <= mod <= hi]
    # Başlık/slug takım adı taşıyorsa öne al
    cores = [_rf_norm(_team_core(match.get("ev"))),
             _rf_norm(_team_core(match.get("dep")))]

    def rank(item):
        text = _rf_norm(item[2] + " " + item[0])
        return -sum(1 for c in cores if c and c in text)
    cands.sort(key=rank)
    posts = []
    for url, mod, title in cands[:20]:
        if time_left() < 20:
            break
        if url in _HABER_ARTICLE_CACHE:
            posts.append(_HABER_ARTICLE_CACHE[url])
            continue
        try:
            article = _rf_http_text(url, referer=base + "/",
                                    timeout=15)
        except Exception as e:
            print("Haber sayfası alınamadı: %s (%s)"
                  % (url, _err_text(e)))
            continue
        tm = re.search(r"<title[^>]*>(.*?)</title>",
                       article or "", re.S | re.I)
        post = {
            "date": mod, "link": url,
            "title": {"rendered": title or (
                _html_text(tm.group(1)) if tm else "")},
            "content": {"rendered": article},
        }
        _HABER_ARTICLE_CACHE[url] = post
        posts.append(post)
    return posts


def _haber_golcu_gerekli(match, now):
    """Bu maç için haber sitesinde golcü aranmalı mı?"""
    if match.get("skorEv") is None or match.get("skorDep") is None:
        return False
    total = match["skorEv"] + match["skorDep"]
    if total <= 0:
        return False
    cutoff = (now.date()
              - timedelta(days=HABER_GOLCU_GUN)).isoformat()
    if (match.get("tarih") or "") < cutoff:
        return False
    evs = match.get("olaylar") or match.get("_old_evs") or []
    named = sum(1 for e in evs if e.get("tur") == "gol"
                and e.get("dk") and (e.get("oyuncu") or "").strip())
    return named < total


def apply_haber_golculer(leagues, league_matches, now):
    """CYSPORT/Ada Sporu raporlarından eksik golcü/dakika.

    Yalnızca gol dakikası+adı skoru karşılamayan maçlar
    aranır; haber golleri taraf taraf skoru birebir
    karşılamazsa alınmaz (yanlış rapor/taraf koruması).
    Mevcut kart/değişiklik olayları korunur, rapordaki
    kırmızı kart eklenir. Her site ayrı çalışır; biri
    engellenirse diğeri devam eder.
    Dönüş: doldurulan maç sayısı."""
    if time_left() < 35:
        return 0
    tasks = []
    for _name, slug in leagues:
        for m in league_matches.get(slug) or []:
            if _haber_golcu_gerekli(m, now):
                tasks.append(m)
    tasks.sort(key=lambda m: (m.get("tarih") or "",
                              m.get("saat") or ""), reverse=True)
    done = 0
    for m in tasks[:HABER_GOLCU_MAC_ENFAZLA]:
        if time_left() < 25:
            break
        for site_name, base in HABER_GOLCU_SITELER:
            if time_left() < 20:
                break
            try:
                posts = _haber_golcu_posts(base, m, now)
            except Exception as e:
                print("%s golcü araması atlandı: %s - %s (%s)"
                      % (site_name, m.get("ev"), m.get("dep"),
                         _err_text(e)))
                continue
            filled = False
            for post in posts:
                if not isinstance(post, dict):
                    continue
                date, _link, title, body = _wp_post_parts(post)
                if date and m.get("tarih") \
                        and date < m["tarih"]:
                    continue
                text_norm = _rf_norm(title + " " + _html_text(body))
                if (_rf_norm(_team_core(m.get("ev")))
                        not in text_norm
                        or _rf_norm(_team_core(m.get("dep")))
                        not in text_norm):
                    continue
                events, saha = parse_haber_golculer(
                    body, m.get("ev"), m.get("dep"))
                goals = [e for e in events
                         if e.get("tur") == "gol"]
                if not goals:
                    continue
                ev_goals = sum(
                    1 for e in goals
                    if _goal_side_of(e, m.get("ev"),
                                     m.get("dep")) == 0)
                dep_goals = sum(
                    1 for e in goals
                    if _goal_side_of(e, m.get("ev"),
                                     m.get("dep")) == 1)
                if ev_goals != m["skorEv"] \
                        or dep_goals != m["skorDep"]:
                    print("%s golcüleri skoru karşılamıyor "
                          "(%d-%d, skor %d-%d), alınmadı: %s - %s"
                          % (site_name, ev_goals, dep_goals,
                             m["skorEv"], m["skorDep"],
                             m.get("ev"), m.get("dep")))
                    continue
                keep = [e for e in (m.get("olaylar")
                                    or m.get("_old_evs") or [])
                        if e.get("tur") != "gol"]
                keep_keys = {(e.get("tur"), e.get("dk"),
                              _rf_norm(e.get("oyuncu")))
                             for e in keep}
                extra = [e for e in events
                         if e.get("tur") != "gol"
                         and (e.get("tur"), e.get("dk"),
                              _rf_norm(e.get("oyuncu")))
                         not in keep_keys]
                m["olaylar"] = sorted(keep + extra + goals,
                                      key=_rf_dk_num)
                if saha and not m.get("saha"):
                    m["saha"] = saha
                done += 1
                filled = True
                print("%s golcüleri doldurdu: %s - %s (%d gol)"
                      % (site_name, m.get("ev"), m.get("dep"),
                         len(goals)))
                break
            if filled:
                break
    return done


def seed_old_leagues(old, league_matches, now):
    """KTFF'den çekilemeyen ligin eski kaydını başlangıç
    listesi yapar; RF yedeği bunun üzerine ekler. Çok eski
    (21 günden eski) lig maçları düşer, kupalar kalır.
    Dönüş: tohumlanan lig sayısı."""
    cutoff = (now.date() - timedelta(days=21)).isoformat()
    seeded = 0
    for slug, lig in (old or {}).items():
        if league_matches.get(slug):
            continue
        matches = []
        for om in lig.get("maclar", []):
            if slug not in CUP_SLUGS \
                    and (om.get("tarih") or "") < cutoff \
                    and not om.get("erteleme"):
                continue
            m = copy.deepcopy(om)
            m["_eski_kayit"] = True
            m["_old_evs"] = m.pop("olaylar", None)
            m["_old_skor"] = (m.get("skorEv"), m.get("skorDep"))
            if m.get("detay"):
                m["_href"] = m["detay"]
            matches.append(m)
        if matches:
            league_matches[slug] = matches
            seeded += 1
    return seeded


def apply_radyo_futbol(leagues, league_matches, rf_rows):
    """RF verisini KTFF maçlarına eksik doldurma olarak
    uygular. Döndürür: (eşleşen, doldurulan, çelişki)."""
    matched = filled = conflicts = 0
    by_slug = {}
    for name, slug in leagues:
        by_slug[slug] = league_matches.get(slug) or []
    used = set()
    for rf in rf_rows:
        cands = []
        for idx, m in enumerate(by_slug.get(rf["slug"], [])):
            if m.get("tarih") != rf["tarih"]:
                continue
            s_ev = _rf_name_score(rf["ev"], m.get("ev"))
            s_dep = _rf_name_score(rf["dep"], m.get("dep"))
            if s_ev and s_dep:
                cands.append((s_ev + s_dep, idx, m))
        if not cands:
            print("Radyo Futbol eşleşmedi: %s %s - %s (%s)"
                  % (rf["tarih"], rf["ev"], rf["dep"], rf["slug"]))
            continue
        cands.sort(key=lambda c: -c[0])
        if len(cands) > 1 and cands[0][0] == cands[1][0]:
            print("Radyo Futbol eşleşmesi belirsiz, atlandı: "
                  "%s %s - %s" % (rf["tarih"], rf["ev"], rf["dep"]))
            continue
        _score, idx, m = cands[0]
        key = (rf["slug"], idx)
        if key in used:
            print("Radyo Futbol yinelenen eşleşme, atlandı: "
                  "%s %s - %s" % (rf["tarih"], rf["ev"], rf["dep"]))
            continue
        used.add(key)
        matched += 1
        rf_live = rf["durum"] in RF_CANLI_DURUMLAR
        rf_done = rf["durum"] == "bitti"
        if not (rf_live or rf_done):
            continue  # beklemede vb.: skor doldurulmaz
        if rf["skorEv"] is None or rf["skorDep"] is None:
            continue
        changed = False
        if m.get("skorEv") is None:
            m["skorEv"] = rf["skorEv"]
            m["skorDep"] = rf["skorDep"]
            changed = True
            print("Radyo Futbol skoru doldurdu: %s - %s %d-%d"
                  % (m.get("ev"), m.get("dep"),
                     rf["skorEv"], rf["skorDep"]))
        elif (m.get("skorEv"), m.get("skorDep")) != \
                (rf["skorEv"], rf["skorDep"]):
            conflicts += 1
            print("Radyo Futbol çelişkisi (KTFF korundu): "
                  "%s - %s KTFF %s-%s / RF %d-%d"
                  % (m.get("ev"), m.get("dep"),
                     m.get("skorEv"), m.get("skorDep"),
                     rf["skorEv"], rf["skorDep"]))
        if rf_done and m.get("durum") != "oynandi":
            # Bitiş işareti finalize_status sonrası da korunsun.
            m["_rf_bitti"] = True
            if m.get("skorEv") is not None:
                changed = True
                print("Radyo Futbol bitişi doldurdu: %s - %s"
                      % (m.get("ev"), m.get("dep")))
        # Dakika adayı: RF olayları bizim biçime çevrilip
        # maçta saklanır; birleştirme ikinci geçişte yapılır.
        m["_rf_evs"] = _rf_convert_events(
            rf.get("olaylar"), m.get("ev"), m.get("dep"))
        if changed:
            filled += 1
    # Dakika birleştirme (v44): KTFF birincildir. KTFF
    # olayları yoksa ya da gol sayısı skoru karşılamıyorsa
    # ve RF olayları karşılıyorsa RF olayları alınır. İki
    # kaynak da doluysa KTFF kalır; çelişki günlüğe
    # yazılır. RF gol sayısı skoru aşıyorsa RF alınmaz.
    # RF çekimi bu çalışmada başarısızsa önceki çalışmadan
    # kalan RF olayları aday olur (KTFF kısmi olayı RF
    # dolusunu ezmez).
    ev_filled = ev_conflicts = 0
    for slug, matches in by_slug.items():
        for m in matches:
            ktff_evs = m.get("olaylar") or _ktff_only(m.get("_old_evs"))
            rf_evs = m.pop("_rf_evs", None)
            if rf_evs is None:
                rf_evs = _rf_only(m.get("_old_evs"))
            if not rf_evs:
                continue
            total = (m.get("skorEv") or 0) + (m.get("skorDep") or 0)
            if m.get("skorEv") is None:
                continue
            rf_goals = goal_coverage(rf_evs)
            if rf_goals > total:
                print("Radyo Futbol olayları alınmadı (gol "
                      "sayısı skoru aşıyor: %d > %d): %s - %s"
                      % (rf_goals, total, m.get("ev"), m.get("dep")))
                continue
            # KTFF kapsamı dakikayla ölçülür: dakikası boş
            # KTFF golü, RF dakikası gelirse onunla değişir.
            ktff_goals = goal_dk_coverage(ktff_evs)
            ktff_covers = ktff_goals >= total and (total > 0
                                                   or bool(ktff_evs))
            # RF dakikası KTFF'ninkinden iyi değilse ve KTFF'de
            # dakikalı gol varsa RF (boş-dk) olayları KTFF'yi ezmez.
            if ktff_goals and goal_dk_coverage(rf_evs) <= ktff_goals:
                continue
            rf_covers = rf_goals >= total
            if ktff_covers:
                if rf_covers and total > 0:
                    var, detay = _event_conflict(
                        ktff_evs, rf_evs, m.get("ev"), m.get("dep"))
                    if var:
                        ev_conflicts += 1
                        print("Radyo Futbol dakika çelişkisi "
                              "(KTFF korundu): %s - %s (%s)"
                              % (m.get("ev"), m.get("dep"), detay))
                continue
            if not rf_covers:
                print("Radyo Futbol olayları skoru karşılamıyor "
                      "(%d/%d), KTFF olayları korundu: %s - %s"
                      % (rf_goals, total, m.get("ev"), m.get("dep")))
                continue
            # Yaklaşık dakikalar taze RF listesine taşınır;
            # RF'de gerçek dakika varsa ~ taşınmaz, kalkar.
            _carry_approx_minutes(
                list(m.get("_old_evs") or []) + list(ktff_evs or []),
                rf_evs)
            m["olaylar"] = rf_evs
            ev_filled += 1
            print("Radyo Futbol dakikaları doldurdu: %s - %s "
                  "(%d olay)" % (m.get("ev"), m.get("dep"),
                                 len(rf_evs)))
    print("Radyo Futbol özeti: %d eşleşti, %d dolduruldu, "
          "%d çelişki; dakika: %d dolduruldu, %d çelişki"
          % (matched, filled, conflicts, ev_filled, ev_conflicts))
    return matched, filled, conflicts, ev_filled, ev_conflicts


def main():
    old_data = load_old_data()
    old = {lig.get("slug"): lig for lig in old_data.get("ligler", [])
           if lig.get("slug")}
    # KTFF hazırda durur ve birincildir; günde bir kez
    # sınırı yok (Caner, 2026-12-27: "Yapma"). Her
    # çalışmada önce KTFF denenir; gelmeyen lig/maç/alan
    # Radyo Futbol yedeğinden doldurulur (2g).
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
    kadin_kesif = any("kadin" in _rf_norm(name + " " + slug)
                      for name, slug in leagues)
    for name, slug in FALLBACK_LEAGUES:
        if slug in known:
            continue
        if kadin_kesif and "kadin" in slug:
            continue  # KTFF'nin gerçek kadın slugı kullanılıyor
        leagues.append((name, slug))

    # 1) Fikstürler paralel çekilir (8 işçi, hız sınırlayıcılı).
    # Çekilemeyen lig eski kayıtla tohumlanıp Radyo
    # Futbol'la doldurulur (2g).
    league_week = {}
    league_matches = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch_fixture, slug): (name, slug)
                for name, slug in leagues}
        for fut in as_completed(futs):
            name, slug = futs[fut]
            try:
                week, matches = fut.result()
            except Exception as e:
                print("Çekilemedi: %s (%s)" % (name, e))
                week, matches = None, []
            league_week[slug] = week
            league_matches[slug] = matches

    # 2) Hafta geçişinde maç düşmesin: bir önceki ve bir sonraki
    # hafta da paralel çekilip tekilleştirilerek birleştirilir.
    week_tasks = []
    for name, slug in leagues:
        week = league_week.get(slug)
        if week and league_matches.get(slug):
            for w in (week - 1, week + 1):
                if w >= 1:
                    week_tasks.append((name, slug, w))
    now = datetime.now(KKTC_TZ)
    cutoff = _erteleme_cutoff(now)
    if week_tasks:
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = {ex.submit(fetch_fixture, slug, w): (name, slug, w)
                    for name, slug, w in week_tasks}
            for fut in as_completed(futs):
                name, slug, w = futs[fut]
                try:
                    _, wmatches = fut.result()
                except Exception as e:
                    print("Hafta çekilemedi: %s %d (%s)" % (name, w, e))
                    continue
                # Bir önceki haftanın maçı güncel/ileri
                # tarihliyse tarihi ileri alınmış erteleme
                # maçıdır; işaretlenir (v217).
                if w == (league_week.get(slug) or 0) - 1:
                    for m in wmatches:
                        if _recent_match(m, cutoff):
                            m["erteleme"] = True
                            m["ertelemeHafta"] = w
                league_matches[slug] = merge_matches(
                    league_matches[slug], wmatches)

    # 2b) Erteleme maçları (v217): eski haftalar taranır.
    # hafta-2 her çalışmada, daha eski haftalardan ikisi
    # dönüşümlü (old_weeks_for_run). Eski hafta sayfasında
    # yalnızca güncel/ileri tarihli maçlar alınır.
    old_tasks = []
    for name, slug in leagues:
        week = league_week.get(slug)
        if week and league_matches.get(slug):
            for w in old_weeks_for_run(week, now):
                old_tasks.append((name, slug, w))
    if old_tasks:
        erteleme_extra = {}
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = {ex.submit(fetch_old_week_erteleme, slug, w, cutoff):
                    (name, slug, w) for name, slug, w in old_tasks}
            for fut in as_completed(futs):
                name, slug, w = futs[fut]
                try:
                    found = fut.result()
                except Exception as e:
                    print("Eski hafta çekilemedi: %s %d (%s)"
                          % (name, w, e))
                    continue
                if found:
                    erteleme_extra.setdefault(slug, []).extend(found)
                    for m in found:
                        print("Erteleme maçı bulundu: %s %d. hafta "
                              "%s - %s (%s %s)"
                              % (name, w, m.get("ev"), m.get("dep"),
                                 m.get("tarih"), m.get("saat")))
        merge_erteleme(league_matches, erteleme_extra)

    # 2c) KTFF erteleme programı haberleri (v217): fikstür
    # sayfası güncellenmeden önce de maç listeye girsin.
    try:
        news_extra = fetch_erteleme_news(leagues, now, cutoff)
        if news_extra:
            merge_erteleme(league_matches, news_extra)
    except Exception as e:
        print("Erteleme haberleri uygulanamadı (%s); eski hafta "
              "taramasıyla devam ediliyor." % _err_text(e))

    # 2d) Önceki kayıttaki erteleme maçları korunur:
    # dönüşümlü tarama bu çalışmada o haftaya gelmemiş
    # olabilir, maç listeden düşmez.
    try:
        carried = carry_forward_erteleme(old, league_matches, cutoff)
        if carried:
            print("Erteleme maçı eski kayıttan korundu: %d" % carried)
    except Exception as e:
        print("Erteleme taşıma uygulanamadı (%s)." % _err_text(e))

    # 2e) Eski tarih saklama + oynanmamış geçmiş maçlar (v218)
    try:
        waiting = apply_erteleme_history(old, league_matches, now)
        if waiting:
            print("Tarihi beklenen erteleme maçı korundu: %d"
                  % waiting)
    except Exception as e:
        print("Erteleme geçmişi uygulanamadı (%s)." % _err_text(e))

    # 2f) Doğrulanmış erteleme bilgisi birebir eşleşen
    # maça yazılır; ardından sebebi hâlâ bilinmeyen
    # erteleme maçları için haber sitelerine bakılır
    # (v220); KTFF birincil kaynak olarak kalır, siteler
    # yalnızca sebep içindir.
    try:
        dogrulanmis = apply_erteleme_dogrulanmis_bilgi(
            league_matches)
        if dogrulanmis:
            print("Doğrulanmış erteleme bilgisi yazıldı: %d"
                  % dogrulanmis)
        sebep_found = apply_erteleme_sebep_haber(league_matches, now)
        if sebep_found:
            print("Haber sitelerinden sebep bulundu: %d"
                  % sebep_found)
    except Exception as e:
        print("Sebep araması uygulanamadı (%s)." % _err_text(e))

    # 2g) KTFF hazırda durur ve birincildir; engel
    # kalkarsa bu akış kendiliğinden KTFF'ye döner.
    # KTFF'den gelmeyen lig eski kayıtla tohumlanır,
    # eksik lig/gelecek maç/saha/skor önce Radyo Futbol
    # fikstür + programından, sonra Tribün Kıbrıs ve
    # Nmedya Kıbrıs program/sonuç haberlerinden
    # doldurulur (Caner, 2026-12-27: "Hepsini birden
    # yapalım"). Her kaynak ayrı try içindedir: biri
    # engellenirse diğerleri çalışmaya devam eder.
    # Hiçbir lig çekilemese bile dosya yedek veriyle
    # güncellenir.
    now = datetime.now(KKTC_TZ)
    cutoff = _erteleme_cutoff(now)
    ktff_slugs = {slug for _n, slug in leagues
                  if league_matches.get(slug)}
    rf_fallback_used = False
    haber_fallback_used = False
    try:
        seeded = seed_old_leagues(old, league_matches, now)
        if seeded:
            print("KTFF'den gelmeyen %d lig eski kayıtla "
                  "tohumlandı." % seeded)
    except Exception as e:
        print("Eski kayıt tohumlanamadı (%s)." % _err_text(e))
    today = now.date().isoformat()
    needed = set()
    for _name, slug in leagues:
        matches = league_matches.get(slug) or []
        if slug not in ktff_slugs:
            needed.add(slug)
        elif not any((m.get("tarih") or "") >= today
                     and not m.get("tarihBekleniyor")
                     for m in matches):
            needed.add(slug)
    saha_eksik = any(
        (m.get("tarih") or "") >= today and not m.get("saha")
        for matches in league_matches.values()
        for m in matches or [])
    skor_eksik = any(
        (m.get("tarih") or "") <= today
        and m.get("skorEv") is None
        and not m.get("tarihBekleniyor")
        for matches in league_matches.values()
        for m in matches or [])
    if needed or saha_eksik or skor_eksik:
        universe, known_logos = _rf_team_universe(
            leagues, league_matches, old)
        fixture_rows, rf_weeks = [], {}
        if needed:
            try:
                fixture_rows, rf_weeks = fetch_rf_fixture(
                    now, needed_slugs=needed)
                for slug, hafta in rf_weeks.items():
                    if (league_week.get(slug) or 0) < hafta:
                        league_week[slug] = hafta
            except Exception as e:
                print("Radyo Futbol fikstürü alınamadı (%s); "
                      "diğer kaynaklarla devam ediliyor."
                      % _err_text(e))
        program = {}
        try:
            program = fetch_rf_program(now, cutoff)
        except Exception as e:
            print("Radyo Futbol programı alınamadı (%s); "
                  "diğer kaynaklarla devam ediliyor."
                  % _err_text(e))
        try:
            added, filled = merge_rf_fixture_program(
                leagues, league_matches, league_week,
                fixture_rows, program, universe, known_logos)
            rf_fallback_used = bool(added or filled)
        except Exception as e:
            print("Radyo Futbol birleştirmesi olmadı (%s); "
                  "diğer kaynaklarla devam ediliyor."
                  % _err_text(e))
        for site_name, base in HABER_PROGRAM_SITELER:
            if time_left() < 40:
                print("Süre bütçesi %s için yetmiyor; "
                      "sonraki çalışmaya bırakıldı." % site_name)
                break
            try:
                haber = fetch_haber_program_sonuc(
                    site_name, base, now, cutoff)
                added, filled = merge_rf_fixture_program(
                    leagues, league_matches, league_week,
                    [], haber, universe, known_logos,
                    kaynak_adi=site_name)
                haber_fallback_used = haber_fallback_used \
                    or bool(added or filled)
            except Exception as e:
                print("%s program/sonuç yedeği olmadı (%s); "
                      "diğer kaynaklarla devam ediliyor."
                      % (site_name, _err_text(e)))

    fetched = sum(1 for slug in league_matches if league_matches[slug])
    if fetched == 0:
        print("Hiçbir lig çekilemedi; maclar.json değiştirilmedi.")
        return 0

    # 3) Eski skor/olay koruma + detay görevlerini öncelikle topla.
    # Öncelik kuşakları detail_priority'de: 0 canlı + bitmiş ama
    # gol dakikaları eksik (en eski bitmiş önce), 1 başlamış ama
    # skoru/saati eksik, 2 diğerleri.
    detail_tasks = []
    for name, slug in leagues:
        matches = league_matches.get(slug) or []
        old_matches = {}
        if slug in old:
            for om in old[slug].get("maclar", []):
                old_matches[(om.get("tarih"), om.get("ev"), om.get("dep"))] = om
        for match in matches:
            key = (match.get("tarih"), match.get("ev"), match.get("dep"))
            om = old_matches.get(key) or {}
            match["_old_evs"] = om.get("olaylar")
            # Skor artışı yaklaşık gol dakikası için saklanır.
            match["_old_skor"] = (om.get("skorEv"), om.get("skorDep"))
            # Fikstür bu sefer skor vermediyse eski skor korunur
            if match.get("skorEv") is None and om.get("skorEv") is not None:
                match["skorEv"] = om.get("skorEv")
                match["skorDep"] = om.get("skorDep")
            href = match.get("_href") or match.get("detay") or om.get("detay")
            # Detay ihtiyacı KTFF olaylarına göre belirlenir:
            # RF'den doldurulmuş dakikalar KTFF detayının
            # yeniden çekilmesini engellemez (v44).
            ktff_old_evs = _ktff_only(match["_old_evs"])
            # Eski kayıtla tohumlanan maçta KTFF detayı
            # zorlanmaz (lig zaten çekilememiştir); olaylar
            # Radyo Futbol detayından doldurulur.
            if match.get("_eski_kayit"):
                continue
            if needs_detail(match, ktff_old_evs, now):
                if href:
                    prio = detail_priority(match, ktff_old_evs, now)
                    detail_tasks.append((prio, match, href, slug))
                else:
                    print("Bağlantı bulunamadı, detay çekilemiyor: "
                          "%s - %s (%s)"
                          % (match.get("ev"), match.get("dep"),
                             match.get("tarih")))
    detail_tasks.sort(key=lambda t: t[0])
    # Çalışma başına en fazla 40 detay; kalanlar sonraki
    # çalışmaya (öncelik: canlı + dakikası eksik bitmiş).
    detail_tasks = detail_tasks[:40]

    # 4) Detaylar sıralı ve nazik çekilir (1,5 sn ara, oturum
    # çerezleri, lig fikstürü Referer'ı); urllib yetmezse
    # tarayıcı yedeği devreye girer (v33). Süre bütçesi
    # aşılırsa kalanlar bir sonraki çalışmaya bırakılır
    # (eski olaylar korunur).
    done_details = 0
    puanlar = {}
    gol_kralligi = old_data.get("golKralligi") or {}
    try:
        for idx, (_prio, match, href, slug) in enumerate(detail_tasks):
            if time_left() < 20:
                print("Süre bütçesi doldu; şu detaylar sonraki "
                      "çalışmaya bırakıldı:")
                for _, m, _h, _s in detail_tasks[idx:]:
                    print("  - %s - %s (%s %s)"
                          % (m.get("ev"), m.get("dep"),
                             m.get("tarih"), m.get("saat")))
                break
            referer = _fixture_url(slug)
            try:
                upd = fetch_detail_updates(match, href, referer=referer)
            except Exception as e:
                print("Detay çekilemedi: %s - %s (%s)"
                      % (match.get("ev"), match.get("dep"), _err_text(e)))
                continue
            done_details += 1
            if upd.get("saat"):
                match["saat"] = upd["saat"]
            if upd.get("skorEv") is not None:
                match["skorEv"] = upd["skorEv"]
                match["skorDep"] = upd["skorDep"]
            evs = upd.get("olaylar")
            if evs and goal_coverage(evs) >= goal_coverage(
                    _ktff_only(match.get("_old_evs"))):
                # KTFF dakikası geldiyse ~ kalkar; KTFF olayı
                # dakikasızsa yaklaşık dakika korunur.
                _carry_approx_minutes(match.get("_old_evs"), evs)
                match["olaylar"] = evs
            yol = upd.pop("_yol", None)
            if evs:
                print("Dakikalar geldi (%s): %s - %s (%d olay)"
                      % (yol or "?", match.get("ev"),
                         match.get("dep"), len(evs)))
            diag = upd.pop("_diag", None)
            if diag:
                print("Detay çekildi ama olay çıkmadı: %s - %s "
                      "(sayfa %d karakter; özet: %s)"
                      % (match.get("ev"), match.get("dep"),
                         diag[0], diag[1]))
            # Detay çekildiği hâlde gol dakikaları hâlâ
            # skoru karşılamıyorsa günlüğe yaz; maç bir
            # sonraki çalışmada yeniden denenir.
            evs_now = match.get("olaylar") or _ktff_only(
                match.get("_old_evs"))
            if (match.get("durum") != "canli"
                    and match.get("skorEv") is not None
                    and needs_events(match, evs_now)):
                print("Olaylar hâlâ eksik (sonraki çalışmada "
                      "yeniden denenecek): %s - %s"
                      % (match.get("ev"), match.get("dep")))

        # 4b) Puan durumları: her ligin tablosu çekilir;
        # çekilemeyen ligin eski tablosu korunur. Skorlar
        # güncellendikçe tablo da her çalışmada yenilenir.
        old_puanlar = load_old_puanlar()
        puanlar = {}
        ktff_puan_names = set()
        for name, slug in leagues:
            rows = []
            # Her ligin kanal zinciri uzun sürebilir; bütçe
            # azsa KTFF puanı denenmez, tabloyu Radyo
            # Futbol yedeği doldurur, dosya yine yazılır.
            if time_left() >= 60:
                try:
                    rows = fetch_standings(name, slug)
                except Exception as e:
                    print("Puan durumu alınamadı: %s (%s)"
                          % (name, _err_text(e)))
            if rows:
                puanlar[name] = rows
                ktff_puan_names.add(name)
                print("Puan OK: %s — %d takım" % (name, len(rows)))
            elif old_puanlar.get(name):
                puanlar[name] = old_puanlar[name]
                print("Puan durumu alınamadı: %s "
                      "(eski tablo korundu)" % name)
            else:
                print("Puan durumu alınamadı: %s" % name)

        # 4b2) KTFF puanı alınamayan liglerde Radyo Futbol
        # puan tablosu (12 lig tek sayfada); KTFF'den gelen
        # tablo ezilmez. Gol krallığı (Süper Lig + 1.Lig)
        # üst alan olarak saklanır; alınamazsa eskisi kalır.
        missing_puan = [name for name, _s in leagues
                        if name not in ktff_puan_names]
        if missing_puan and time_left() >= 20:
            try:
                universe, _logos = _rf_team_universe(
                    leagues, league_matches, old, puanlar)
                rf_puan = parse_rf_puan(
                    _rf_http_text(RF_PUAN_PAGE), leagues, universe)
                for name in missing_puan:
                    if rf_puan.get(name):
                        puanlar[name] = rf_puan[name]
                        rf_fallback_used = True
                        print("Puan Radyo Futbol'dan: %s — %d takım"
                              % (name, len(rf_puan[name])))
            except Exception as e:
                print("Radyo Futbol puan tablosu alınamadı (%s)."
                      % _err_text(e))
        # 4b3) Hâlâ eksik puan tabloları Tribün Kıbrıs /
        # Nmedya Kıbrıs puan haberlerinden; KTFF/RF tablosu
        # ezilmez, her site ayrı çalışır.
        for site_name, base in HABER_PROGRAM_SITELER:
            still = [name for name, _s in leagues
                     if name not in puanlar]
            if not still or time_left() < 25:
                break
            try:
                universe, _logos = _rf_team_universe(
                    leagues, league_matches, old, puanlar)
                haber_puan = fetch_haber_puan(
                    site_name, base, leagues, universe,
                    datetime.now(KKTC_TZ))
                for name in still:
                    if haber_puan.get(name):
                        puanlar[name] = haber_puan[name]
                        haber_fallback_used = True
            except Exception as e:
                print("%s puan yedeği olmadı (%s); diğer "
                      "kaynaklarla devam ediliyor."
                      % (site_name, _err_text(e)))
        if time_left() >= 20:
            try:
                universe, _logos = _rf_team_universe(
                    leagues, league_matches, old, puanlar)
                rf_gol = parse_rf_gol_kralligi(
                    _rf_http_text(RF_GOL_PAGE), leagues, universe)
                if rf_gol:
                    gol_kralligi = rf_gol
                    print("Gol krallığı Radyo Futbol'dan: %s"
                          % ", ".join("%s %d oyuncu"
                                      % (k, len(v))
                                      for k, v in rf_gol.items()))
            except Exception as e:
                print("Radyo Futbol gol krallığı alınamadı (%s)."
                      % _err_text(e))

    finally:
        close_browser()

    # 4c) Radyo Futbol ikinci kaynağı (v43 skor, v44
    # dakika): KTFF'de eksik skor/bitiş/dakika doldurulur;
    # KTFF çelişirse korunur. RF çekimi başarısızsa da
    # birleştirme çalışır (önceki RF dakikaları KTFF kısmi
    # olayına ezdirilmez). Hata maç verisinin yazılmasını
    # engellemez.
    rf_rows = []
    try:
        rf_rows = fetch_radyo_futbol(datetime.now(KKTC_TZ))
    except Exception as e:
        print("Radyo Futbol skoru alınamadı (%s); önceki RF "
              "olayları ve diğer kaynaklarla devam ediliyor."
              % _err_text(e))
    try:
        apply_radyo_futbol(leagues, league_matches, rf_rows)
    except Exception as e:
        print("Radyo Futbol birleştirmesi olmadı (%s); "
              "diğer kaynaklarla devam ediliyor."
              % _err_text(e))
    try:
        # RF maç detayı: gol/kart/değişiklik/asist eksikleri
        # (KTFF olayı doluysa dokunulmaz).
        apply_rf_match_details(leagues, league_matches,
                               datetime.now(KKTC_TZ))
    except Exception as e:
        print("Radyo Futbol detayı olmadı (%s); diğer "
              "kaynaklarla devam ediliyor." % _err_text(e))
    try:
        # CYSPORT + Ada Sporu: eksik golcü/dakika raporlardan.
        if apply_haber_golculer(leagues, league_matches,
                                datetime.now(KKTC_TZ)):
            haber_fallback_used = True
    except Exception as e:
        print("Haber golcüleri olmadı (%s); mevcut veriyle "
              "devam ediliyor." % _err_text(e))

    # 4d) Yaklaşık gol dakikası (Caner, 2026-12-26): skor
    # artışı bu çalışmada ilk kez görülen maçta, artış anı
    # maçın son bilinen başlangıç saatine göre dakikaya
    # çevrilip ~ ile gösterilecek dkYaklasik alanına yazılır.
    # Gerçek KTFF dakikası gelince olay listesi yenilenir ve
    # ~ kalkar. Hata maç verisinin yazılmasını engellemez.
    try:
        stamp_now = datetime.now(KKTC_TZ)
        for name, slug in leagues:
            for match in league_matches.get(slug) or []:
                old_score = match.pop("_old_skor", (None, None))
                if "olaylar" not in match and match.get("_old_evs"):
                    match["olaylar"] = match["_old_evs"]
                stamp_approx_goals(match, old_score, stamp_now,
                                   slug or name)
    except Exception as e:
        print("Yaklaşık dakika uygulanamadı (%s)." % _err_text(e))
        for _name, slug in leagues:
            for match in league_matches.get(slug) or []:
                match.pop("_old_skor", None)

    # 5) Durum hesabı ve sonuç (lig sırası korunur).
    # "şimdi" burada tazelenir: detay/puan çekimi dakikalar
    # sürebilir; durum hesabı yazım anına yakın saatle
    # yapılır (v42; eski hâliyle 14.30 maçı 17.00
    # güncellemesinde 150 dakika sınırının hemen altında
    # kalıp canlı görünüyordu).
    now = datetime.now(KKTC_TZ)
    result = []
    for name, slug in leagues:
        matches = league_matches.get(slug) or []
        if not matches:
            if slug in old:
                result.append(old[slug])
                print("Eski kayıt korundu: %s" % name)
            continue
        for match in matches:
            # Detay bağlantısı saklanır: erteleme maçı eski
            # kayıttan taşınınca bağlantı kayboluyor ve dakika
            # hiç çekilemiyordu (2026-12-26 A2 maçları).
            _href = match.pop("_href", None)
            if _href:
                match["detay"] = _href
            for _internal in ("_eski_kayit", "_rf_kaynak",
                              "_rf_mac_json", "_rf_program",
                              "_rf_hafta", "_sadece_doldur",
                              "_haber_kaynak"):
                match.pop(_internal, None)
            old_evs = match.pop("_old_evs", None)
            if "olaylar" not in match and old_evs:
                match["olaylar"] = old_evs
            # Son durum: fikstür işareti + geçen süre
            # (finalize_status; bitmiş kart 100 dakikadan
            # sonra oynandı, canlı işaret 210 dakikada bayatlar).
            if match.get("skorEv") is not None:
                match.pop("tarihBekleniyor", None)
            if match.get("tarihBekleniyor"):
                match["durum"] = "oynanacak"
            else:
                match["durum"] = finalize_status(match, now)
            # Radyo Futbol maçı bitmiş diyorsa süre hesabı
            # canlı dese bile maç oynandıdır (v43).
            if match.pop("_rf_bitti", None) \
                    and match["durum"] == "canli":
                match["durum"] = "oynandi"
        result.append({"ad": name, "slug": slug,
                       "hafta": league_week.get(slug)
                       or (old.get(slug) or {}).get("hafta"),
                       "maclar": matches})
        print("OK: %s — %d maç" % (name, len(matches)))

    # 5b) Armalar: indirilir ve alanlar yerel yola çevrilir
    # (v41). Hata maç verisinin yazılmasını engellemez.
    try:
        process_logos(result, puanlar, old)
    except Exception as e:
        print("Arma işlemi tamamlanamadı (%s); maç verisi "
              "yine de yazılıyor." % _err_text(e))

    data = {
        "guncelleme": datetime.now(KKTC_TZ).isoformat(timespec="seconds"),
        "kaynak": ("KTFF (ktff.org) + Radyo Futbol + "
                   "Tribün Kıbrıs + Nmedya Kıbrıs + "
                   "CYSPORT + Ada Sporu (yedekler)"
                   if haber_fallback_used else
                   "KTFF (ktff.org) + Radyo Futbol "
                   "(fikstür/saha/skor/puan yedeği)"
                   if rf_fallback_used else
                   "KTFF (ktff.org) + Radyo Futbol "
                   "(skor/dakika yedeği)"),
        "ligler": result,
        "puanlar": puanlar,
        "golKralligi": gol_kralligi,
    }
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    total = sum(len(l["maclar"]) for l in result)
    print("maclar.json güncellendi: %d lig, %d maç, %d detay, "
          "süre %.1f sn" % (len(result), total, done_details,
                            time.monotonic() - START))
    return 0


if __name__ == "__main__":
    sys.exit(main())
