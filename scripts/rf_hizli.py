# -*- coding: utf-8 -*-
"""Radyo Futbol hızlı skor güncellemesi (v80).

Ana güncelleme (maclar_guncelle.py) 5 dakikada bir KTFF
fikstür/detay/puan/arma çekimiyle maclar.json'u üretir ve
birkaç dakika sürer. Bu hafif betik yalnızca Radyo
Futbol'u çeker (saniyeler sürer), maclar.json'daki eksik
skor/bitiş/dakika bilgisini v43/v44 kurallarıyla doldurur
ve değişiklik varsa dosyayı yazar. Dış zamanlayıcı
(cron-job.org) iş akışını 2 dakikada bir başlatır; böylece
Radyo Futbol'a giren skor/dakika en geç 2-3 dakika içinde
uygulamada görünür.

Kurallar ana betikle birebir aynıdır (maclar_guncelle
içe aktarılır): KTFF birincildir; RF yalnızca KTFF'de
eksik olanı doldurur; skor/dakika çelişirse KTFF korunur
ve çelişki günlüğe yazılır; RF gol sayısı skoru aşıyorsa
RF olayları alınmaz. KTFF çekimi yapılmaz: yeni maç,
fikstür, puan durumu ve arma değişiklikleri ana
güncellemeyle gelir.

Durum hesabı da ana betikle aynıdır (finalize_status +
RF bitişi). İki koruma eklenir: dosyada "oynandi" olan
maç bu betikle canlıya dönmez (bitmiş maç geri açılmaz;
düzeltme gerekirse ana güncelleme yapar) ve RF maçın
canlı olduğunu söylüyorsa maç canlı sayılır (KTFF
fikstüründeki canlı işareti bu betikte olmadığından
100 dakika kuralı canlı maçı erken bitirmesin).

RF alınamazsa ya da değişiklik yoksa dosya değişmez ve
çıkış kodu 0 olur (iş akışı sessizce biter).
"""
import copy
import json
import os
import sys
import time

# Süre bütçesi maclar_guncelle içe aktarılmadan önce
# ayarlanır: hızlı çalışma 1 dakikanın altında bitmeli.
os.environ.setdefault("MACLAR_BUDGET_S", "55")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import maclar_guncelle as mg  # noqa: E402

OUT = mg.OUT


def _rf_live_marks(leagues, league_matches, rf_rows):
    """RF'de canlı görünen maçları işaretler.

    Eşleştirme apply_radyo_futbol ile aynı ölçütle yapılır
    (lig + tarih + iki takım adı puanı); yalnızca canlı
    durumundaki eşleşmeler "_rf_canli" işareti alır.
    Skor/dakika doldurma yine apply_radyo_futbol'dadır;
    bu işaret durum hesabında kullanılır."""
    by_slug = {}
    for _name, slug in leagues:
        by_slug[slug] = league_matches.get(slug) or []
    used = set()
    for rf in rf_rows:
        if rf.get("durum") not in mg.RF_CANLI_DURUMLAR:
            continue
        cands = []
        for idx, m in enumerate(by_slug.get(rf["slug"], [])):
            if m.get("tarih") != rf["tarih"]:
                continue
            s_ev = mg._rf_name_score(rf["ev"], m.get("ev"))
            s_dep = mg._rf_name_score(rf["dep"], m.get("dep"))
            if s_ev and s_dep:
                cands.append((s_ev + s_dep, idx, m))
        if not cands:
            continue
        cands.sort(key=lambda c: -c[0])
        if len(cands) > 1 and cands[0][0] == cands[1][0]:
            continue
        _score, idx, m = cands[0]
        key = (rf["slug"], idx)
        if key in used:
            continue
        used.add(key)
        m["_rf_canli"] = True


def _finalize_fast(match, now):
    """Hızlı betiğin durum hesabı: ana betikle aynı kural
    (finalize_status + RF bitişi) ve iki koruma:
    - RF maç canlı diyorsa maç canlıdır (başlamışsa).
    - Dosyada bitmiş (oynandi) maç canlıya dönmez."""
    old_durum = match.get("durum")
    rf_bitti = match.pop("_rf_bitti", None)
    rf_canli = match.pop("_rf_canli", None)
    if rf_bitti:
        match["durum"] = "oynandi"
        return
    if old_durum == "oynandi":
        match["durum"] = "oynandi"
        return
    if rf_canli:
        start = mg.match_start_dt(match)
        if start is not None and start <= now:
            match["durum"] = "canli"
            return
    match["durum"] = mg.finalize_status(match, now)


def run(fetch_fn=None, out_path=None, now=None):
    """Hızlı güncellemeyi çalıştırır.

    fetch_fn: testlerde sahte RF satırları veren işlev
    (verilmezse gerçek Radyo Futbol çekimi yapılır).
    Döndürür: 0 (her durumda; hata dosyayı bozmaz)."""
    started = time.monotonic()
    out_path = out_path or OUT
    try:
        with open(out_path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print("maclar.json okunamadı (%s); hızlı güncelleme "
              "atlandı." % mg._err_text(e))
        return 0
    if not isinstance(data, dict) or not data.get("ligler"):
        print("maclar.json boş/eksik; hızlı güncelleme atlandı.")
        return 0

    before = copy.deepcopy(data.get("ligler"))
    now = now or mg.datetime.now(mg.KKTC_TZ)

    leagues = []
    league_matches = {}
    old_scores = {}
    for lig in data["ligler"]:
        slug = lig.get("slug")
        leagues.append((lig.get("ad") or slug, slug))
        matches = lig.get("maclar") or []
        lig["maclar"] = matches
        league_matches[slug] = matches
        for m in matches:
            # Skor artışı yaklaşık gol dakikası için saklanır
            # (Caner, 2026-12-26).
            old_scores[id(m)] = (m.get("skorEv"), m.get("skorDep"),
                                 slug or lig.get("ad") or "")
            # Ana betikteki düzen: mevcut olaylar "eski olay"
            # sayılır; KTFF/RF ayrımı "_rf" işaretiyle yapılır.
            m["_old_evs"] = m.pop("olaylar", None)

    try:
        rf_rows = fetch_fn(now) if fetch_fn else \
            mg.fetch_radyo_futbol(now)
    except Exception as e:
        print("Radyo Futbol alınamadı (%s); dosya değişmedi."
              % mg._err_text(e))
        rf_rows = []
    if not rf_rows:
        print("Radyo Futbol alınamadı; dosya değişmedi.")
        return 0

    try:
        _rf_live_marks(leagues, league_matches, rf_rows)
        mg.apply_radyo_futbol(leagues, league_matches, rf_rows)
    except Exception as e:
        print("Radyo Futbol uygulanamadı (%s); dosya "
              "değişmedi." % mg._err_text(e))
        return 0

    for lig in data["ligler"]:
        for m in lig["maclar"]:
            old_evs = m.pop("_old_evs", None)
            if "olaylar" not in m and old_evs:
                m["olaylar"] = old_evs
            m.pop("_rf_evs", None)
            _finalize_fast(m, now)

    # Yaklaşık gol dakikası: skor artışı bu çalışmada ilk
    # kez görülen maçta artış anı, maçın son bilinen
    # başlangıç saatine göre dakikaya çevrilir (~ ile
    # gösterilir; gerçek KTFF dakikası gelince kalkar).
    for lig in data["ligler"]:
        for m in lig["maclar"]:
            old_ev, old_dep, lig_key = old_scores.get(
                id(m), (None, None, ""))
            mg.stamp_approx_goals(m, (old_ev, old_dep), now, lig_key)

    if data.get("ligler") == before:
        print("Hızlı güncelleme: değişiklik yok (%.1f sn)."
              % (time.monotonic() - started))
        return 0

    data["guncelleme"] = mg.datetime.now(
        mg.KKTC_TZ).isoformat(timespec="seconds")
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, out_path)
    print("Hızlı güncelleme yazıldı (%.1f sn)."
          % (time.monotonic() - started))
    return 0


if __name__ == "__main__":
    sys.exit(run())
