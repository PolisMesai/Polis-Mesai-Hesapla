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
"""
import gzip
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
    (~90+3). Devre arasına denk gelen artışta (uzatma payı
    dolduktan sonra ikinci yarı başlayana kadar) dakika
    yazılmaz: gol ilk yarıda atılmış olabilir ama hangi
    dakika olduğu bilinmez. Maç bittikten çok sonra gelen
    skor da dakika sayılmaz (saçma zaman sınırı)."""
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
        return None  # devre arası: dakika bilinmez
    minute = elapsed - break_len
    if minute <= half * 2:
        return str(minute)
    if minute <= half * 2 + 7:
        return "%d+%d" % (half * 2, minute - half * 2)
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
    if all(g <= 0 for _s, _t, g in gains):
        return 0
    approx = approx_goal_minute(match, now, lig_key)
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


def load_old():
    try:
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)
        return {l.get("slug"): l for l in data.get("ligler", [])}
    except Exception:
        return {}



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

RF_PAGE = "https://radyofutbol.net/canli-skor/"
RF_AJAX = "https://radyofutbol.net/wp-admin/admin-ajax.php"
# RF lig_id -> bizim lig slugı (2026-12-20 canlı veriden).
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
}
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
            "tarih": tarih,
            "ev": ev,
            "dep": dep,
            "skorEv": _int(r.get("ev_sahibi_skor")),
            "skorDep": _int(r.get("deplasman_skor")),
            "durum": (r.get("mac_durumu") or "").strip(),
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
            "dakika": o.get("dakika"),
            "takim": str(o.get("takim") or "").strip(),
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
        if tur == "gol":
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
        elif tur == "degisiklik":
            ev_tur = "degisiklik"
        else:
            print("Radyo Futbol olayı atlandı (bilinmeyen tür "
                  "%r): %s - %s" % (tur, ev_name, dep_name))
            continue
        out.append({
            "dk": _rf_dk(o.get("dakika")),
            "tur": ev_tur,
            "oyuncu": oyuncu,
            "takim": takim,
            "_rf": 1,
        })
    out.sort(key=_rf_dk_num)
    return out[:80]


def _ktff_only(evs):
    """Olay listesindeki KTFF kaynaklı olaylar (RF işaretsiz)."""
    return [e for e in (evs or []) if not e.get("_rf")]


def _rf_only(evs):
    """Olay listesindeki RF kaynaklı olaylar ("_rf" işaretli)."""
    return [e for e in (evs or []) if e.get("_rf")]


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

    # 1) Fikstürler paralel çekilir (8 işçi, hız sınırlayıcılı).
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

    fetched = sum(1 for slug in league_matches if league_matches[slug])
    if fetched == 0:
        print("Hiçbir lig çekilemedi; maclar.json değiştirilmedi.")
        return 0

    now = datetime.now(KKTC_TZ)
    cutoff = _erteleme_cutoff(now)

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
        for name, slug in leagues:
            rows = []
            if time_left() >= 15:
                try:
                    rows = fetch_standings(name, slug)
                except Exception as e:
                    print("Puan durumu alınamadı: %s (%s)"
                          % (name, _err_text(e)))
            if rows:
                puanlar[name] = rows
                print("Puan OK: %s — %d takım" % (name, len(rows)))
            elif old_puanlar.get(name):
                puanlar[name] = old_puanlar[name]
                print("Puan durumu alınamadı: %s "
                      "(eski tablo korundu)" % name)
            else:
                print("Puan durumu alınamadı: %s" % name)

    finally:
        close_browser()

    # 4c) Radyo Futbol ikinci kaynağı (v43 skor, v44
    # dakika): KTFF'de eksik skor/bitiş/dakika doldurulur;
    # KTFF çelişirse korunur. RF çekimi başarısızsa da
    # birleştirme çalışır (önceki RF dakikaları KTFF kısmi
    # olayına ezdirilmez). Hata maç verisinin yazılmasını
    # engellemez.
    try:
        rf_rows = fetch_radyo_futbol(datetime.now(KKTC_TZ))
        apply_radyo_futbol(leagues, league_matches, rf_rows)
    except Exception as e:
        print("Radyo Futbol uygulanamadı (%s); KTFF verisiyle "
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
                       "hafta": league_week.get(slug), "maclar": matches})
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
        "kaynak": "KTFF (ktff.org) + Radyo Futbol (skor/dakika yedeği)",
        "ligler": result,
        "puanlar": puanlar,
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
