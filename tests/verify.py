#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2027 전세대출 이자·한도 비교 계산기 — 로컬 Playwright 전수 검증

실행 (프로젝트 루트 기준):
    python3 tests/verify.py
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEWS = os.path.join(ROOT, "previews")
REPORT_PATH = os.path.join(HERE, "report.json")
TODAY = "2026-12-21"
DEPLOY_URL = "https://koreansumilim.github.io/jeonse-loan-calc/"
AI_FINDER_URL = "https://koreansumilim.github.io/ai-income-finder/"
OFFICIAL_DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
MOCK_MID_URL = "https://link.coupang.com/a/MOCKJEONSE1"
MOCK_BOTTOM_URL = "https://link.coupang.com/a/MOCKJEONSE2"
# 1팀 쿠팡 파트너스 라이브 단축 링크 (2026-12-21 반영)
LIVE_MID_URL = "https://link.coupang.com/a/jD4jIQvCxg?subid=webtool"
LIVE_BOTTOM_URL = "https://link.coupang.com/a/jD4hXbBDxI?subid=webtool"

BUNDLED_LIBS = "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(BUNDLED_LIBS):
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if BUNDLED_LIBS not in cur:
        os.environ["LD_LIBRARY_PATH"] = BUNDLED_LIBS + (":" + cur if cur else "")

from playwright.sync_api import sync_playwright  # noqa: E402

KST = timezone(timedelta(hours=9))
results = []
metrics = {}


def check(cid, name, cond, detail=""):
    ok = bool(cond)
    results.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)[:500]})
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} — {name}" + (f" :: {detail}" if detail else ""))
    return ok


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close(); return port


def start_server():
    port = free_port()
    proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 10
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return proc, f"http://127.0.0.1:{port}"
        time.sleep(0.1)
    raise RuntimeError("server did not start")


class ConsoleTracker:
    def __init__(self, base_origin):
        self.base_origin = base_origin
        self.console_errors = []; self.page_errors = []; self.external_requests = []; self.failed_requests = []

    def attach(self, page, label=""):
        def on_console(msg):
            if msg.type == "error":
                self.console_errors.append(f"{label}: {msg.text}")

        def on_pageerror(err):
            self.page_errors.append(f"{label}: {err}")

        def on_request(req):
            url = req.url
            if url.startswith("data:") or url.startswith("blob:"):
                return
            if not url.startswith(self.base_origin):
                (self.external_requests.append(f"{label}: {url}") if ("goatcounter" not in url and "gc.zgo.at" not in url) else None)

        def on_failed(req):
            if req.url.startswith("data:"):
                return
            self.failed_requests.append(f"{label}: {req.url}")

        page.on("console", on_console); page.on("pageerror", on_pageerror)
        page.on("request", on_request); page.on("requestfailed", on_failed)


def overflow_info(page):
    return page.evaluate("""() => {
        const de = document.documentElement; const win = window.innerWidth; const offenders = [];
        document.querySelectorAll('body *').forEach(el => {
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden') return;
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > win + 1 || r.left < -1)) {
                offenders.push({tag: el.tagName, cls: el.className && String(el.className).slice(0, 60), left: Math.round(r.left), right: Math.round(r.right)});
            }
        });
        return {docScrollWidth: de.scrollWidth, innerWidth: win, offenders: offenders.slice(0, 8)};
    }""")


def hide_toast(page):
    page.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.hidden = true; }")


def static_header(page, on):
    page.evaluate("(on) => { const h = document.querySelector('.site-header'); if (h) h.style.position = on ? 'static' : ''; }", on)


def radio(page, name, value):
    loc = page.locator(f'input[name="{name}"][value="{value}"]')
    loc.evaluate("el => el.scrollIntoView({block: 'center'})")
    page.wait_for_timeout(40)
    loc.check(force=True)


def make_og_image(browser, path):
    html = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>
      * { box-sizing: border-box; margin: 0; padding: 0; }
      body { width: 1200px; height: 630px; overflow: hidden; font-family: "Noto Sans CJK KR", "Liberation Sans", sans-serif; background: #F4F6FC; }
      .wrap { position: relative; width: 100%; height: 100%; padding: 52px 70px; display: flex; flex-direction: column; justify-content: space-between;
        background: radial-gradient(620px 420px at 100% 0%, #DFE2FD, transparent 66%), radial-gradient(560px 380px at 0% 100%, #D6F3EC, transparent 66%), #F4F6FC; }
      .topline { display:flex; justify-content:space-between; font-size:16px; font-weight:800; letter-spacing:1.5px; color:#6B7492; border-top:3px solid #232A4A; border-bottom:1px solid #C9D1EA; padding:10px 0; }
      .brand { display:flex; align-items:center; gap:14px; font-weight:800; font-size:27px; color:#232A4A; margin-top:20px; }
      .brand b { color:#4451B8; }
      .mark { width:54px; height:54px; border-radius:15px; background:#5D6BD6; display:flex; align-items:center; justify-content:center; }
      .eyebrow { display:inline-block; margin-top:14px; padding:9px 18px; border-radius:999px; background:#FFFFFF; border:1px solid #CBD1F8; color:#4451B8; font-weight:800; font-size:19px; }
      h1 { font-weight:800; font-size:66px; line-height:1.14; letter-spacing:-3px; color:#232A4A; margin-top:14px; }
      h1 em { font-style:normal; color:#5D6BD6; }
      p.sub { margin-top:12px; font-size:22px; color:#3E4767; font-weight:600; }
      .chips { display:flex; gap:11px; margin-top:18px; flex-wrap:wrap; }
      .chips span { font-size:18px; font-weight:800; padding:8px 16px; border-radius:999px; border:1px solid #E1E6F4; background:#FFFFFF; color:#3E4767; }
      .chips span:nth-child(1){ background:#ECEEFD; border-color:#CBD1F8; color:#4451B8; }
      .chips span:nth-child(2){ background:#E1F6F0; border-color:#B3E5D8; color:#1F7C69; }
      .chips span:nth-child(3){ background:#E6F2FC; border-color:#BBD9F2; color:#357FBF; }
      .chips span:nth-child(4){ background:#FCF3DA; border-color:#F0DFAC; color:#B9862B; }
      .tiles { position:absolute; right:62px; top:150px; width:300px; display:grid; grid-template-columns:1fr 1fr; gap:10px; }
      .tiles div { background:#FFFFFF; border:1px solid #E1E6F4; border-radius:16px; padding:14px 15px; box-shadow:0 18px 34px -24px rgba(42,54,122,.45); }
      .tiles small { display:block; font-size:12px; font-weight:700; color:#6B7492; }
      .tiles b { display:block; font-size:25px; font-weight:800; color:#232A4A; margin-top:2px; letter-spacing:-1px; }
      .tiles div:nth-child(1) b { color:#4451B8; } .tiles div:nth-child(2) b { color:#1F7C69; } .tiles div:nth-child(3) b { color:#357FBF; } .tiles div:nth-child(4) b { color:#B9862B; }
    </style></head><body><div class="wrap">
      <div>
        <div class="topline"><span>2027 전세대출 계산기</span><span>주택도시기금 · 버팀목 전세자금</span><span>FREE TOOL</span></div>
        <div class="brand"><span class="mark"><svg width="34" height="34" viewBox="0 0 48 48"><path d="M11 24 24 12.5 37 24" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><path d="M15 23.5V35h18V23.5" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="24" cy="28.5" r="3" fill="#BDEBE2"/></svg></span>전세대출<b>계산기</b></div>
        <div class="eyebrow">신생아 특례 · 신혼 · 청년 · 일반 버팀목 한 번에 비교</div>
        <h1 style="max-width:700px">2027 전세대출,<br><em>내 조건</em>에 맞는 상품은?</h1>
        <p class="sub">자격 · 한도 · 금리 · 월 이자 · 시중은행 대비 절감액</p>
      </div>
      <div class="chips"><span>고시 2026.10.19~2027.09.30</span><span>순자산 3억 7,400만</span><span>지방 −0.2%p</span><span>무료·회원가입 없음</span></div>
      <div class="tiles"><div><small>신생아 특례</small><b>1.3~4.3%</b></div><div><small>신혼부부</small><b>1.9~3.3%</b></div><div><small>청년전용</small><b>2.2~3.3%</b></div><div><small>일반 버팀목</small><b>2.5~3.5%</b></div></div>
    </div></body></html>"""
    page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(200)
    page.screenshot(path=path)
    page.close()


# ----------------------------------------------------------------------------
# Independent Python reference model (만원 단위)
# ----------------------------------------------------------------------------
INF = 10 ** 9
PRODUCTS = {
    "newborn": {
        "incomeBands": [2000, 4000, 6000, 7500, 10000, 13000, 15000, 17000, 20000],
        "depositCols": [5000, 10000, 15000, INF],
        "rates": [[1.30, 1.40, 1.50, 1.60], [1.60, 1.70, 1.80, 1.90], [1.90, 2.00, 2.10, 2.20], [2.20, 2.30, 2.40, 2.50],
                  [2.55, 2.65, 2.75, 2.85], [2.90, 3.00, 3.10, 3.20], [3.25, 3.35, 3.45, 3.55], [3.60, 3.70, 3.80, 3.90], [4.00, 4.10, 4.20, 4.30]],
        "name": "신생아 특례 버팀목",
    },
    "newlywed": {
        "incomeBands": [2000, 4000, 6000, 7500], "depositCols": [5000, 10000, 15000, INF],
        "rates": [[1.9, 2.0, 2.1, 2.2], [2.2, 2.3, 2.4, 2.5], [2.6, 2.7, 2.8, 2.9], [3.0, 3.1, 3.2, 3.3]],
        "name": "신혼부부전용 전세자금",
    },
    "youth": {
        "incomeBands": [2000, 4000, 6000, 7500], "depositCols": [INF],
        "rates": [[2.2], [2.5], [2.9], [3.3]], "name": "청년전용 버팀목",
    },
    "general": {
        "incomeBands": [2000, 4000, 6000, 7500], "depositCols": [5000, 10000, INF],
        "rates": [[2.5, 2.6, 2.7], [2.7, 2.8, 2.9], [3.0, 3.1, 3.2], [3.3, 3.4, 3.5]], "name": "일반 버팀목",
    },
}


def band_idx(v, bands):
    for i, b in enumerate(bands):
        if v <= b:
            return i
    return -1


def ref_eval(inp):
    dep = inp.get("deposit", 0); inc = inp.get("income", 0); region = inp.get("region", "metro")
    age = inp.get("age", 30); ch = inp.get("children", 0); na = inp.get("netAsset", 0)
    nb = inp.get("isNewborn", False); nw = inp.get("isNewlywed", False); dual = inp.get("isDual", False)
    disc = inp.get("discount", 0); mr = inp.get("marketRate", 4.5)
    local = region == "local"
    out = {}
    for key, P in PRODUCTS.items():
        reasons = []
        if na > 37400:
            reasons.append("net")
        elig = not reasons
        limit = None; ratio = None
        if key == "newborn":
            lim = 20000 if dual else 13000
            if not nb: elig = False; reasons.append("birth")
            if inc > lim: elig = False; reasons.append("income")
            if dep > (50000 if not local else 40000): elig = False; reasons.append("deposit")
        elif key == "newlywed":
            if not nw: elig = False; reasons.append("newlywed")
            if inc > 7500: elig = False; reasons.append("income")
            if dep > (40000 if not local else 30000): elig = False; reasons.append("deposit")
            limit = 25000 if not local else 16000; ratio = 0.8
        elif key == "youth":
            if age < 19 or age > 34: elig = False; reasons.append("age")
            ylim = 7500 if nw else (6000 if ch >= 2 else 5000)
            if inc > ylim: elig = False; reasons.append("income")
            if dep > 30000: elig = False; reasons.append("deposit")
            limit = 12000 if (age < 25 and not nw) else 15000; ratio = 0.8
        elif key == "general":
            enh = nw or ch >= 2
            glim = 7500 if nw else (6000 if ch >= 2 else 5000)
            if inc > glim: elig = False; reasons.append("income")
            cap = (40000 if not local else 30000) if enh else (30000 if not local else 20000)
            if dep > cap: elig = False; reasons.append("deposit")
            limit = (25000 if not local else 16000) if enh else (12000 if not local else 8000)
            ratio = 0.8 if enh else 0.7
        if not elig:
            out[key] = {"eligible": False}
            continue
        if limit is None:
            limit = 24000 if key == "newborn" else (25000 if not local else 16000 if key == "newlywed" else 15000)
        if ratio is None:
            ratio = 0.8
        ri = band_idx(inc, P["incomeBands"]); ci = band_idx(dep, P["depositCols"])
        if ri < 0:
            out[key] = {"eligible": False}
            continue
        if ci < 0:
            ci = len(P["depositCols"]) - 1
        base = P["rates"][ri][ci]
        loan = min(limit, int((Decimal(dep) * Decimal(str(ratio))).quantize(Decimal("1"), rounding=ROUND_FLOOR)))
        rate = max(1.0, base - (0.2 if local else 0) - disc)
        rate = round(rate + 1e-9, 2)
        annual = int((Decimal(loan) * 10000 * Decimal(str(rate)) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        monthly = int((Decimal(loan) * 10000 * Decimal(str(rate)) / 100 / 12).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        mk = int((Decimal(loan) * 10000 * Decimal(str(mr)) / 100 / 12).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        out[key] = {"eligible": True, "loan": loan, "rate": rate, "monthly": monthly, "annual": annual, "base": base, "savingsMonthly": mk - monthly, "ri": ri, "ci": ci}
    elig = [(k, v) for k, v in out.items() if v["eligible"] and v["loan"] > 0]
    elig.sort(key=lambda kv: (kv[1]["rate"], -kv[1]["loan"], kv[1]["monthly"]))
    best = elig[0][0] if elig else None
    return {"products": out, "best": best}


BASE_CASE = {"deposit": 30000, "income": 5000, "region": "metro", "age": 30, "children": 1, "netAsset": 20000, "isNewborn": False, "isNewlywed": True, "isDual": False, "discount": 0, "marketRate": 4.5}


def pct(r):
    return ("%.2f" % r).rstrip("0").rstrip(".") + "%"


def case(**kw):
    c = dict(BASE_CASE); c.update(kw); return c


CASES = [
    case(),
    case(isNewborn=True, isNewlywed=False),
    case(isNewborn=True, isNewlywed=False, income=6000),
    case(isNewborn=True, isNewlywed=False, income=6000, discount=1.0),
    case(region="local"),
    case(discount=0.5),
    case(isNewborn=True, isNewlywed=True, isDual=True, income=18000, deposit=40000),
    case(isNewborn=True, isNewlywed=False, isDual=True, income=18000, deposit=40000),
    case(isNewborn=True, isNewlywed=False, isDual=False, income=18000),
    case(age=23, isNewlywed=False, children=0, income=3000, deposit=20000),
    case(age=35, isNewlywed=False, children=0, income=3000, deposit=20000),
    case(isNewlywed=False, children=0, income=3000, deposit=10000),
    case(isNewlywed=False, children=2, income=6000, deposit=35000),
    case(isNewlywed=False, children=2, income=6100, deposit=35000),
    case(isNewlywed=False, children=0, income=3000, deposit=31000),
    case(income=8000),
    case(netAsset=38000),
    case(isNewlywed=False, children=0, income=2000, deposit=15000, discount=1.0),
    case(isNewlywed=False, children=1, income=7500, deposit=15000),
    case(deposit=5000, income=2000, isNewlywed=True, children=0, discount=0.3, marketRate=4.2),
    case(region="local", isNewborn=True, isNewlywed=False, income=13000, deposit=40000, discount=0.2),
    case(region="local", age=28, isNewlywed=True, income=7500, deposit=30000),
    case(deposit=0, income=5000),
    case(age=19, isNewlywed=False, children=0, income=5000, deposit=30000),
    case(age=34, isNewlywed=False, children=0, income=5000, deposit=30000),
]


def main():
    started = datetime.now(KST)
    os.makedirs(PREVIEWS, exist_ok=True)
    server, base = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])

            def fetch(path):
                with urllib.request.urlopen(base + "/" + path, timeout=20) as r:
                    return r.status, r.headers.get("Content-Type", ""), r.read()

            st, ct, html_bytes = fetch("")
            html = html_bytes.decode("utf-8")
            check("static.root", "index.html HTTP 200 text/html", st == 200 and "text/html" in ct and len(html_bytes) > 20000, f"{st} {ct} {len(html_bytes)}b")
            for path, want in [("styles.css", "css"), ("app.js", "javascript"), ("config.js", "javascript"), ("robots.txt", "text/plain"), ("sitemap.xml", "xml")]:
                st, ct, body = fetch(path)
                check("static." + path, f"{path} HTTP 200 ({want})", st == 200 and want in ct, f"{st} {ct} {len(body)}b")
            check("static.nojekyll", ".nojekyll empty file", os.path.exists(os.path.join(ROOT, ".nojekyll")) and os.path.getsize(os.path.join(ROOT, ".nojekyll")) == 0)

            _, _, robots = fetch("robots.txt"); robots = robots.decode()
            check("seo.robots", "robots.txt Allow + Sitemap", "User-agent: *" in robots and "Allow: /" in robots and DEPLOY_URL + "sitemap.xml" in robots)
            _, _, sm = fetch("sitemap.xml"); smx = sm.decode()
            check("seo.sitemap", "sitemap.xml loc = deploy URL · lastmod 2026-12-21", f"<loc>{DEPLOY_URL}</loc>" in smx and "<lastmod>2026-12-21</lastmod>" in smx)

            title = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
            check("seo.title", "title: 2027 전세대출 이자·한도 비교 계산기 + 신생아 특례·신혼·청년·버팀목", all(k in title for k in ["2027", "전세대출", "신생아 특례", "버팀목"]), title)
            desc = re.search(r'<meta name="description" content="(.*?)"', html, re.S).group(1)
            check("seo.description", "description: 2027 기준·4개 상품·금리·한도·순자산 3억 7,400 반영", all(k in desc for k in ["2027", "신생아 특례", "버팀목", "한도", "3억 7,400"]), f"{len(desc)}자")
            check("seo.canonical", "canonical = deploy URL", f'<link rel="canonical" href="{DEPLOY_URL}">' in html)
            check("seo.og", "OG title/description/url/image/type/locale ko_KR", all(x in html for x in ['property="og:title"', 'property="og:description"', f'property="og:url" content="{DEPLOY_URL}"', f'property="og:image" content="{DEPLOY_URL}previews/og.png"', 'property="og:type" content="website"', 'property="og:locale" content="ko_KR"']))
            check("seo.twitter", "twitter summary_large_image card", 'name="twitter:card" content="summary_large_image"' in html and 'name="twitter:image"' in html)
            check("seo.verify_meta", "google-site-verification meta tag", '<meta name="google-site-verification" content="mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0" />' in html)
            check("seo.lang", "html lang=ko + robots index,follow", '<html lang="ko">' in html and 'name="robots" content="index, follow"' in html)

            blocks = re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html, re.S)
            lds = [json.loads(b) for b in blocks]
            faq_ld = next((x for x in lds if x.get("@type") == "FAQPage"), None)
            app_ld = next((x for x in lds if x.get("@type") == "WebApplication"), None)
            check("seo.jsonld.faq", "JSON-LD FAQPage 10문항", faq_ld is not None and len(faq_ld["mainEntity"]) == 10, f"{len(faq_ld['mainEntity']) if faq_ld else 0}")
            check("seo.jsonld.app", "JSON-LD WebApplication + 무료 offer", app_ld is not None and app_ld.get("url") == DEPLOY_URL and app_ld.get("inLanguage") == "ko")
            faq_html = html.split('id="faq"')[1].split("</section>")[0]
            vis_q = re.findall(r"<summary>(.*?)</summary>", faq_html)
            ld_q = [q["name"] for q in faq_ld["mainEntity"]] if faq_ld else []
            check("seo.faq_match", "화면 FAQ 10문항 ↔ JSON-LD 질문 완전 일치", len(vis_q) == 10 and [v.replace("&amp;", "&") for v in vis_q] == ld_q, f"{len(vis_q)} vs {len(ld_q)}")

            # ---------------- desktop ----------------
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
            tracker = ConsoleTracker(base)
            page = ctx.new_page(); tracker.attach(page, "desktop")
            page.goto(base, wait_until="load"); page.wait_for_timeout(300)

            pol = page.evaluate("() => window.JeonseLoanCalc.POLICY")
            check("policy.constants", "POLICY: 기준일 2026-12-21 · 순자산 3억 7,400 · 지방 −0.2%p · 최저 1.0%", pol["standardDate"] == "2026-12-21" and pol["netAssetLimit"] == 37400 and pol["localRateCut"] == 0.2 and pol["minRate"] == 1.0 and pol["netAssetLimit2026"] == 34500)

            # rate table DOM vs POLICY
            tbl_ok = True; tbl_detail = ""
            js_tables = page.evaluate("""() => {
                const out = {};
                for (const key of ['newborn','newlywed','youth','general']) {
                    out[key] = Array.from(document.querySelectorAll('#table-' + key + ' tbody tr')).map(tr => Array.from(tr.querySelectorAll('td')).map(td => parseFloat(td.textContent)));
                }
                return out;
            }""")
            for key, P in PRODUCTS.items():
                if js_tables.get(key) != P["rates"]:
                    tbl_ok = False; tbl_detail = f"{key}: {js_tables.get(key)} != {P['rates']}"
            check("policy.rate_tables", "금리표 4종 DOM 값 = 공식 금리표(신생아 9×4·신혼 4×4·청년 4·일반 4×3)", tbl_ok, tbl_detail)

            # engine vs python
            ok_cnt = 0
            for i, c in enumerate(CASES):
                js = page.evaluate("(c) => { const r = window.JeonseLoanCalc.evaluateAll(c); const p = {}; r.products.forEach(x => { p[x.key] = x; }); return {best: r.best ? r.best.key : null, products: p}; }", c)
                exp = ref_eval(c)
                same = js["best"] == exp["best"]
                if same:
                    for k, ev in exp["products"].items():
                        jv = js["products"][k]
                        if jv["eligible"] != ev["eligible"]:
                            same = False; break
                        if ev["eligible"]:
                            if jv["loan"] != ev["loan"] or abs(jv["rate"] - ev["rate"]) > 1e-6 or jv["monthly"] != ev["monthly"] or abs(jv["savingsMonthly"] - ev["savingsMonthly"]) > 1:
                                same = False; break
                ok_cnt += 1 if same else 0
                if not same:
                    check(f"engine.case.{i}", f"evaluateAll case {i}", False, f"js={js['best']} exp={exp['best']} case={c}")
            check("engine.cases", f"evaluateAll 독립 Python 대조 {len(CASES)}케이스", ok_cnt == len(CASES), f"{ok_cnt}/{len(CASES)}")

            # default DOM
            check("dom.default_best", "기본값(3억·5천·수도권·신혼·1자녀·순자산 2억) → 신혼부부전용 전세자금 · 2.9% · 2억 4,000만원 · 580,000원", page.inner_text("#best-name") == "신혼부부전용 전세자금" and page.inner_text("#best-rate") == "2.9%" and page.inner_text("#best-loan") == "2억 4,000만원" and page.inner_text("#best-monthly") == "580,000원", f"{page.inner_text('#best-name')} / {page.inner_text('#best-rate')} / {page.inner_text('#best-loan')} / {page.inner_text('#best-monthly')}")
            check("dom.default_badge", "배지: 최저 금리 · 2.9%", page.inner_text("#best-badge") == "최저 금리 · 2.9%", page.inner_text("#best-badge"))
            bd = page.inner_text("#breakdown").replace("\n", " ")
            check("dom.default_breakdown", "내역: 보증금 3억원 · 한도 2.5억원 → 대출 2억 4,000만원 · 자기자금 6,000만원 · 월 580,000원 · 시중 900,000원 · 절감 320,000원", all(t in bd for t in ["3억원", "2억 5,000만원", "2억 4,000만원", "6,000만원", "2.9%", "580,000원", "900,000원", "320,000원"]), bd[:260])
            check("dom.default_sub", "요약: 자격 충족 3개 · 자기자금 6,000만원 · 월 320,000원 절약", all(t in page.inner_text("#result-sub") for t in ["3개", "6,000만원", "320,000원"]), page.inner_text("#result-sub"))
            cards = page.locator("#product-list .prod-item")
            check("dom.product_count", "상품 카드 4개 렌더", cards.count() == 4, cards.count())
            elig_map = page.evaluate("() => { const o = {}; document.querySelectorAll('#product-list .prod-item').forEach(el => o[el.dataset.product] = el.dataset.eligible); return o; }")
            check("dom.product_eligibility", "기본: 신생아만 대상 아님 / 신혼·청년·일반 대상", elig_map == {"newborn": "false", "newlywed": "true", "youth": "true", "general": "true"}, str(elig_map))
            newb_txt = page.inner_text('#product-list .prod-item[data-product="newborn"]')
            check("dom.ineligible_reasons", "신생아 카드: '최근 2년 내 출산·입양 아님' 등 사유 표시", "최근 2년 내 출산·입양 아님" in newb_txt, newb_txt.replace("\n", " | ")[:140])
            gen_txt = page.inner_text('#product-list .prod-item[data-product="general"]')
            check("dom.general_card", "일반 버팀목 카드: 3.2% · 2억 4,000만원 · 640,000원 · 신혼 완화 표시", all(t in gen_txt for t in ["3.2%", "2억 4,000만원", "640,000원", "신혼·2자녀 이상 가구 완화"]), gen_txt.replace("\n", " | ")[:200])
            youth_txt = page.inner_text('#product-list .prod-item[data-product="youth"]')
            check("dom.youth_card", "청년전용 카드: 2.9% · 1억 5,000만원 · 362,500원", all(t in youth_txt for t in ["2.9%", "1억 5,000만원", "362,500원"]), youth_txt.replace("\n", " | ")[:180])
            check("dom.foot", "하단 요약: 최저 금리 신혼부부전용 전세자금 2.9% · 월 320,000원 절감", "신혼부부전용 전세자금" in page.inner_text("#product-foot") and "320,000원" in page.inner_text("#product-foot"), page.inner_text("#product-foot"))
            check("dom.highlight", "금리표 강조: 신혼 row 2(row-base) · 지방 아님 → col 3 cell-hit", page.locator('tr[data-row="newlywed-2"]').get_attribute("class").find("row-base") >= 0 and page.locator('tr[data-row="newlywed-2"] td').nth(3).get_attribute("class").find("cell-hit") >= 0, page.locator('tr[data-row="newlywed-2"]').get_attribute("class"))

            # interactions
            page.check("#is-newborn"); page.wait_for_timeout(120)
            check("dom.newborn_check", "출산 체크 → 신생아 특례 버팀목 2.2% · 2억 4,000만원 · 440,000원 (최저 금리)", page.inner_text("#best-name") == "신생아 특례 버팀목" and page.inner_text("#best-rate") == "2.2%" and page.inner_text("#best-monthly") == "440,000원", f"{page.inner_text('#best-name')} {page.inner_text('#best-rate')} {page.inner_text('#best-monthly')}")
            check("dom.newborn_breakdown", "신생아 특례: 특례금리 4년 이자 합계(참고) 21,120,000원", "특례금리 4년 이자 합계" in page.inner_text("#breakdown") and "21,120,000원" in page.inner_text("#breakdown"), page.inner_text("#breakdown").replace("\n", " | ")[-120:])
            radio(page, "region", "local"); page.wait_for_timeout(120)
            check("dom.local_region", "지방 선택 → 신생아 특례 2% (−0.2%p) · 400,000원", page.inner_text("#best-rate") == "2%" and page.inner_text("#best-monthly") == "400,000원", f"{page.inner_text('#best-rate')} / {page.inner_text('#best-monthly')}")
            page.evaluate("() => { document.querySelector('.more-options').open = true; }")
            page.fill("#discount", "0.5"); page.wait_for_timeout(120)
            check("dom.discount", "우대금리 0.5%p → 신생아 특례 1.5% · 300,000원", page.inner_text("#best-rate") == "1.5%" and page.inner_text("#best-monthly") == "300,000원", f"{page.inner_text('#best-rate')} / {page.inner_text('#best-monthly')}")
            page.fill("#net-asset", "38000"); page.wait_for_timeout(120)
            check("dom.net_asset_over", "순자산 3억 8,000만원 → 대상 상품 없음 · 4개 카드 모두 대상 아님", page.inner_text("#best-name") == "대상 상품 없음" and page.locator('#product-list .prod-item[data-eligible="false"]').count() == 4, page.inner_text("#best-name"))
            check("dom.net_asset_reason", "순자산 초과 사유 표시", "순자산 기준 초과" in page.inner_text("#product-list"))
            page.click("#calc-reset"); page.wait_for_timeout(120)
            check("dom.reset", "초기화 → 기본 신혼부부전용 2.9% 복귀", page.inner_text("#best-name") == "신혼부부전용 전세자금" and page.inner_text("#best-rate") == "2.9%" and page.input_value("#deposit") == "30000" and page.input_value("#net-asset") == "20000")
            page.click('.chip[data-deposit="20000"]'); page.wait_for_timeout(120)
            check("dom.chip_deposit", "보증금 2억 칩 → 신혼부부전용 2.9% · 대출 1억 6,000만원 · 386,667원", page.input_value("#deposit") == "20000" and page.inner_text("#best-loan") == "1억 6,000만원" and page.inner_text("#best-monthly") == "386,667원", f"{page.inner_text('#best-loan')} / {page.inner_text('#best-monthly')}")
            page.click("#calc-reset"); page.wait_for_timeout(100)

            # copy / link / query
            page.click("#copy-result"); page.wait_for_timeout(200)
            clip = page.evaluate("() => navigator.clipboard.readText()")
            check("dom.copy_result", "결과 복사 → 최저 금리·대출·월 이자·절감액 포함", all(t in clip for t in ["신혼부부전용 전세자금", "2.9%", "2억 4,000만원", "580,000원", "320,000원"]), clip[:120].replace("\n", " | "))
            hide_toast(page)
            page.fill("#deposit", "25000"); page.wait_for_timeout(120)
            page.click("#copy-link"); page.wait_for_timeout(200)
            link_clip = page.evaluate("() => navigator.clipboard.readText()")
            check("dom.copy_link", "링크 복사 → d=25000·i=5000·r=metro·nw=1 쿼리 URL", "d=25000" in link_clip and "i=5000" in link_clip and "r=metro" in link_clip and "nw=1" in link_clip, link_clip[-120:])
            hide_toast(page)
            page.goto(base + "/?d=30000&i=6000&r=local&age=28&ch=0&na=25000&nb=1&nw=0&dual=0&disc=0.2&mr=4.8", wait_until="load"); page.wait_for_timeout(250)
            exp = ref_eval({"deposit": 30000, "income": 6000, "region": "local", "age": 28, "children": 0, "netAsset": 25000, "isNewborn": True, "isNewlywed": False, "isDual": False, "discount": 0.2, "marketRate": 4.8})
            ev = exp["products"]["newborn"]
            check("dom.query_restore_values", "복원 계산값 = 독립 모델 (신생아 특례, 지방 −0.2, 우대 0.2)", page.inner_text("#best-name") == "신생아 특례 버팀목" and page.inner_text("#best-rate") == pct(ev["rate"]) and page.inner_text("#best-monthly") == f"{ev['monthly']:,}원" and page.locator("#is-newborn").is_checked() and page.locator('input[name="region"][value="local"]').is_checked(), f"{page.inner_text('#best-rate')} / {page.inner_text('#best-monthly')} exp {ev['rate']}% {ev['monthly']:,}")
            page.goto(base, wait_until="load"); page.wait_for_timeout(250)

            # ---------------- slots default (paidKit on, coupang live on) ----------------
            check("slots.paidkit_default", "기본: AI 부수익 진단기 배너 활성 · CTA = ai-income-finder · target _blank rel noopener", page.locator("#paid-kit-card").is_visible() and page.get_attribute("#paid-kit-cta", "href") == AI_FINDER_URL and page.get_attribute("#paid-kit-cta", "target") == "_blank" and page.get_attribute("#paid-kit-cta", "rel") == "noopener", page.get_attribute("#paid-kit-cta", "href"))
            cfg_src = open(os.path.join(ROOT, "config.js"), encoding="utf-8").read()
            cm_m = re.search(r"coupangMidBanner:\s*\{([\s\S]*?)\n  \}", cfg_src)
            cp_m = re.search(r"coupangBanner:\s*\{([\s\S]*?)\n  \}", cfg_src)
            cm_block = cm_m.group(1) if cm_m else ""
            cp_block = cp_m.group(1) if cp_m else ""
            check("config.coupang_mid_live", "config.js coupangMidBanner 라이브 활성(enabled:true) + 단축 링크(jD4jIQvCxg) + 공식 대가성 문구",
                  bool(cm_block) and "enabled: true" in cm_block and ("url: '" + LIVE_MID_URL + "'") in cm_block and ("disclosure: '" + OFFICIAL_DISCLOSURE + "'") in cm_block,
                  "coupangMidBanner → " + LIVE_MID_URL)
            check("config.coupang_bottom_live", "config.js coupangBanner 라이브 활성(enabled:true) + 단축 링크(jD4hXbBDxI) + 공식 대가성 문구",
                  bool(cp_block) and "enabled: true" in cp_block and ("url: '" + LIVE_BOTTOM_URL + "'") in cp_block and ("disclosure: '" + OFFICIAL_DISCLOSURE + "'") in cp_block,
                  "coupangBanner → " + LIVE_BOTTOM_URL)
            check("slots.coupang_live_mid", "기본(라이브): 중간 쿠팡 팁 카드 첫 로드부터 노출 · 단축 링크 · rel noopener sponsored · 공식 대가성 문구 · 11px 캡션",
                  page.get_attribute("#coupang-mid-slot", "data-slot-state") == "active" and page.locator("#coupang-mid-card").is_visible()
                  and page.get_attribute("#coupang-mid-card", "href") == LIVE_MID_URL and page.get_attribute("#coupang-mid-card", "target") == "_blank"
                  and page.get_attribute("#coupang-mid-card", "rel") == "noopener sponsored"
                  and page.inner_text("#coupang-mid-disclosure").strip() == OFFICIAL_DISCLOSURE
                  and page.evaluate("() => getComputedStyle(document.querySelector('#coupang-mid-disclosure')).fontSize") == "11px")
            check("slots.coupang_live_bottom", "기본(라이브): 하단 쿠팡 배너 노출 · 단축 링크 · rel noopener sponsored · 공식 대가성 문구",
                  page.get_attribute("#coupang-banner-slot", "data-slot-state") == "active" and page.locator("#coupang-banner").is_visible()
                  and page.get_attribute("#coupang-cta", "href") == LIVE_BOTTOM_URL and page.get_attribute("#coupang-cta", "rel") == "noopener sponsored"
                  and page.inner_text("#coupang-disclosure").strip() == OFFICIAL_DISCLOSURE)

            # ---------------- layout desktop ----------------
            def layout_checks(pg, label, expected_w):
                ov = overflow_info(pg)
                metrics[label + "_landing"] = ov
                check(f"layout.{label}.landing", f"{label} 초기 화면 가로 스크롤 0 ({expected_w}px)", ov["docScrollWidth"] <= expected_w and ov["innerWidth"] == expected_w and not ov["offenders"], f"scrollWidth={ov['docScrollWidth']} / inner={ov['innerWidth']} / 넘침={len(ov['offenders'])}")
                pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = true)")
                pg.wait_for_timeout(100)
                ov2 = overflow_info(pg)
                check(f"layout.{label}.faq_open", f"{label} FAQ 모두 펼침 가로 스크롤 0", ov2["docScrollWidth"] <= expected_w and not ov2["offenders"], f"scrollWidth={ov2['docScrollWidth']} / 넘침={len(ov2['offenders'])}")
                pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = false)")

            layout_checks(page, "desktop", 1280)
            page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(120)
            page.screenshot(path=os.path.join(PREVIEWS, "landing.png"))
            page.locator("#result-card").screenshot(path=os.path.join(PREVIEWS, "result.png"))
            page.locator("#product-list").screenshot(path=os.path.join(PREVIEWS, "product_list.png"))
            page.locator("#rates").scroll_into_view_if_needed(); page.wait_for_timeout(100)
            page.locator(".rates-grid").screenshot(path=os.path.join(PREVIEWS, "rates.png"))
            page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(100)

            # ---------------- mobile ----------------
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            mtracker = ConsoleTracker(base)
            mp = mctx.new_page(); mtracker.attach(mp, "mobile")
            mp.goto(base, wait_until="load"); mp.wait_for_timeout(250)
            static_header(mp, True)
            layout_checks(mp, "mobile", 390)
            check("layout.mobile.best", "모바일 기본 결과 신혼부부전용 2.9% · 580,000원", mp.inner_text("#best-name") == "신혼부부전용 전세자금" and mp.inner_text("#best-monthly") == "580,000원")
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_landing.png"))
            mp.locator("#result-card").scroll_into_view_if_needed(); mp.wait_for_timeout(120)
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_result.png"))
            ov_after = overflow_info(mp)
            check("layout.mobile.result_overflow", "모바일 결과·상품 카드 후 가로 스크롤 0", ov_after["docScrollWidth"] <= 390 and not ov_after["offenders"], f"scrollWidth={ov_after['docScrollWidth']} / 넘침={len(ov_after['offenders'])}")
            btn_h = mp.locator("#calc-submit").bounding_box()["height"]
            check("layout.mobile.tap_target", "모바일 계산 버튼 높이 44px 이상", btn_h >= 44, f"{btn_h:.0f}px")

            # ---------------- slots mock-enabled (mid + bottom) -----------------
            mock_cfg = """window.JEONSE_LOAN_CONFIG = {
              siteName: '2027 전세대출 이자·한도 비교 계산기', publisherName: '전세대출 계산기',
              siteUrl: 'https://koreansumilim.github.io/jeonse-loan-calc/',
              paidKit: { enabled: true, badge: '전세 준비하며 같이 보기', title: '월 이자 줄인 김에, 나에게 맞는 AI 부수익 루트도 1분 진단', description: '6문항 1분 진단으로 확인해 보세요.', bullets: [], priceLabel: '', priceNote: '', ctaLabel: '1분 무료 진단 해보기', url: 'https://koreansumilim.github.io/ai-income-finder/', note: '무료 · 회원가입 없음', rel: 'noopener' },
              coupangMidBanner: { enabled: true, kicker: '💡 전세 계약 전에 같이 챙기는 것', title: '전세 이사 준비물, 계약 끝나고 급하게 사지 말고 미리 챙겨 두세요', description: '이사할 집 현관·창문에 붙이는 문풍지 — 입주 전에 챙겨 두면 좋은 기본 준비물이에요.', ctaLabel: '전세 준비물 살펴보기', url: 'https://link.coupang.com/a/MOCKJEONSE1', disclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.' },
              coupangBanner: { enabled: true, badge: '쿠팡 파트너스', title: '전세 입주 전 챙기는 생활 준비물', description: '입주 청소와 정리에 도움이 되는 생활용품', imageUrl: '', ctaLabel: '쿠팡에서 보기', url: 'https://link.coupang.com/a/MOCKJEONSE2', disclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.' }
            };"""
            cctx = browser.new_context(viewport={"width": 1280, "height": 900})
            ctracker = ConsoleTracker(base)
            cp = cctx.new_page(); ctracker.attach(cp, "slots")
            cp.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript", body=mock_cfg))
            cp.goto(base, wait_until="load"); cp.wait_for_timeout(300)
            static_header(cp, True)
            check("slots.mock_mid_visible_first_load", "중간 쿠팡 팁 카드: 첫 로드부터 상시 노출(계산·입력 전) · 활성 상태", cp.locator("#coupang-mid-card").is_visible() and cp.get_attribute("#coupang-mid-slot", "data-slot-state") == "active")
            check("slots.mock_mid_link", "중간 카드 전체가 단축 URL 링크 · target _blank · rel noopener sponsored", cp.get_attribute("#coupang-mid-card", "href") == MOCK_MID_URL and cp.get_attribute("#coupang-mid-card", "target") == "_blank" and cp.get_attribute("#coupang-mid-card", "rel") == "noopener sponsored")
            check("slots.mock_mid_copy", "중간 카드: kicker·title·desc·CTA·쿠팡 파트너스 표기", all(t in cp.inner_text("#coupang-mid-card") for t in ["💡 전세 계약 전에 같이 챙기는 것", "전세 이사 준비물", "전세 준비물 살펴보기", "쿠팡 파트너스"]))
            mid_disc_size = cp.evaluate("() => getComputedStyle(document.querySelector('#coupang-mid-disclosure')).fontSize")
            mid_disc_color = cp.evaluate("() => getComputedStyle(document.querySelector('#coupang-mid-disclosure')).color")
            check("slots.mock_mid_disclosure", "대가성 문구 공식 원문 그대로 + 11px 회색 캡션", cp.inner_text("#coupang-mid-disclosure").strip() == OFFICIAL_DISCLOSURE and mid_disc_size == "11px", f"{mid_disc_size} {mid_disc_color}")
            form_box = cp.locator(".calc-form-card").bounding_box()
            mid_box = cp.locator("#coupang-mid-card").bounding_box()
            res_box = cp.locator("#result-card").bounding_box()
            check("slots.mock_mid_position", "중간 카드가 입력 폼 카드 바로 아래(첫 화면 동선) · 결과 카드와 겹치지 않음", mid_box and form_box and mid_box["y"] >= form_box["y"] + form_box["height"] - 1 and mid_box["y"] < 1500 and mid_box["x"] < res_box["x"], f"form bottom={form_box['y'] + form_box['height']:.0f} mid y={mid_box['y']:.0f} mid x={mid_box['x']:.0f} res x={res_box['x']:.0f}")
            check("slots.mock_bottom_link", "하단 쿠팡 배너: 활성 · 단축 URL · rel noopener sponsored · 공식 대가성 문구", cp.locator("#coupang-banner").is_visible() and cp.get_attribute("#coupang-cta", "href") == MOCK_BOTTOM_URL and cp.get_attribute("#coupang-cta", "rel") == "noopener sponsored" and cp.inner_text("#coupang-disclosure").strip() == OFFICIAL_DISCLOSURE)
            kit_box = cp.locator("#paid-kit-card").bounding_box()
            bot_box = cp.locator("#coupang-banner").bounding_box()
            check("slots.mock_stack", "결과 하단: AI 진단기 배너(위) → 쿠팡 배너(아래) 위아래 스택 · 겹침 없음", kit_box and bot_box and kit_box["y"] + kit_box["height"] <= bot_box["y"] + 1 and kit_box["y"] < bot_box["y"], f"kit y={kit_box['y']:.0f} h={kit_box['height']:.0f} / coupang y={bot_box['y']:.0f}")
            check("slots.mock_order", "순서: 중간 카드 → 결과·진단기 배너 → 하단 쿠팡 배너", mid_box["y"] < kit_box["y"] < bot_box["y"])
            ov_cp = overflow_info(cp)
            check("slots.mock_overflow", "배너 3종 활성 상태 데스크톱 가로 스크롤 0", ov_cp["docScrollWidth"] <= 1280 and not ov_cp["offenders"], f"scrollWidth={ov_cp['docScrollWidth']} / 넘침={len(ov_cp['offenders'])}")
            cp.locator("#coupang-mid-slot").screenshot(path=os.path.join(PREVIEWS, "coupang_mid_card.png"))
            cp.evaluate("() => window.scrollTo(0, document.body.scrollHeight)"); cp.wait_for_timeout(150)
            cp.locator(".slot-stack").screenshot(path=os.path.join(PREVIEWS, "slots_stacked.png"))

            # mobile mocked slots
            cmctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            cmtracker = ConsoleTracker(base)
            cmp_ = cmctx.new_page(); cmtracker.attach(cmp_, "slots_mobile")
            cmp_.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript", body=mock_cfg))
            cmp_.goto(base, wait_until="load"); cmp_.wait_for_timeout(250)
            static_header(cmp_, True)
            ov_cm = overflow_info(cmp_)
            check("slots.mock_mobile", "모바일: 중간 카드 첫 로드부터 노출 · 가로 스크롤 0", cmp_.locator("#coupang-mid-card").is_visible() and ov_cm["docScrollWidth"] <= 390 and not ov_cm["offenders"], f"scrollWidth={ov_cm['docScrollWidth']} / 넘침={len(ov_cm['offenders'])}")
            cmctx.close(); cctx.close()

            # ---------------- runtime ----------------
            all_console = tracker.console_errors + mtracker.console_errors + ctracker.console_errors + cmtracker.console_errors
            all_pageerr = tracker.page_errors + mtracker.page_errors + ctracker.page_errors + cmtracker.page_errors
            all_ext = tracker.external_requests + mtracker.external_requests + ctracker.external_requests + cmtracker.external_requests
            all_fail = tracker.failed_requests + mtracker.failed_requests + ctracker.failed_requests + cmtracker.failed_requests
            metrics.update({"console_errors": all_console, "page_errors": all_pageerr, "external_requests": all_ext, "failed_requests": all_fail})
            check("runtime.console", "콘솔 에러 0", len(all_console) == 0, str(all_console[:5]))
            check("runtime.pageerror", "페이지 예외 0", len(all_pageerr) == 0, str(all_pageerr[:5]))
            check("runtime.external", "외부 네트워크 요청 0", len(all_ext) == 0, str(all_ext[:5]))
            check("runtime.failed", "리소스 로드 실패 0", len(all_fail) == 0, str(all_fail[:5]))

            og_path = os.path.join(PREVIEWS, "og.png")
            make_og_image(browser, og_path)
            check("preview.og", "OG 이미지 previews/og.png 생성 (1200×630)", os.path.exists(og_path) and os.path.getsize(og_path) > 8000, f"{os.path.getsize(og_path)}b")

            mctx.close(); ctx.close(); browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()

    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed
    finished = datetime.now(KST)
    report = {"generated_at": finished.isoformat(), "today": TODAY, "deploy_url": DEPLOY_URL, "passed": passed, "failed": failed, "total": len(results), "metrics": metrics, "results": results}
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("\n" + "=" * 70)
    print(f"결과: {passed} / {len(results)} 통과 · 실패 {failed} · 소요 {(finished - started).total_seconds():.1f}s")
    if failed:
        print("실패 목록:")
        for r in results:
            if not r["ok"]:
                print(f" - {r['id']}: {r['name']} :: {r['detail']}")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
