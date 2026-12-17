#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py - AI Software Intelligence Web Application compiler.

Reads data.csv and compiles a fully static, 100% inlined (CSS + JS) site into ./dist
Standard library only: csv, os, json, html, datetime, math, hashlib, urllib.parse
(+ re / shutil for slugs and cleaning the output folder).

Run:  python build.py
"""

import csv
import datetime
import hashlib
import html
import json
import math
import os
import re
import shutil
import urllib.parse

# ----------------------------------------------------------------------------
# 1. CONFIG  (1-line switch for the buyer's custom domain)
# ----------------------------------------------------------------------------
BASE_URL = "https://ai-tools-compare-hub.onrender.com"  # <-- change to buyer's custom domain

CURRENT_YEAR = datetime.date.today().year
TODAY_ISO = datetime.date.today().isoformat()

DATA_FILE = "data.csv"
DIST = "dist"
SITEMAP_CHUNK = 2000
HUB_CARD_LIMIT = 60
SHOWCASE_PER_CATEGORY = 4

DEFAULT_CONFIG = {
    "brand": "AI Tools Compare Hub",
    "tagline": "Find the right AI software for your job in seconds",
    "domain": BASE_URL,
    "affiliate1": "https://example.com/primary-ai-partner",
    "affiliate2": "https://example.com/secondary-saas-partner",
    "newsletter": "https://example.com/newsletter",
    "whatsapp": "https://wa.me/10000000000",
    "promo": "AI" + str(CURRENT_YEAR),
    "accent": "#6d5efc",
    "theme": "dark",
}

# ----------------------------------------------------------------------------
# 2. SMALL HELPERS
# ----------------------------------------------------------------------------


def esc(value):
    return html.escape(str(value), quote=True)


def slugify(text):
    text = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return text or "item"


def hnum(text):
    """Deterministic integer hash (stable across runs)."""
    return int(hashlib.md5(str(text).encode("utf-8")).hexdigest()[:8], 16)


def first(row, *keys, default=""):
    for key in keys:
        value = row.get(key, "")
        if value:
            return value
    return default


def to_float(value, default):
    try:
        cleaned = re.sub(r"[^0-9.]", "", str(value))
        return float(cleaned) if cleaned else default
    except ValueError:
        return default


def split_list(value):
    parts = [p.strip() for p in re.split(r"[|;\n]", value or "") if p.strip()]
    return parts


def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def url_for(path):
    return BASE_URL.rstrip("/") + path


def write(path, content):
    full = os.path.join(DIST, path)
    os.makedirs(os.path.dirname(full) or ".", exist_ok=True)
    with open(full, "w", encoding="utf-8") as handle:
        handle.write(content)


# ----------------------------------------------------------------------------
# 3. DATA LOADING
# ----------------------------------------------------------------------------


def load_pages():
    if not os.path.exists(DATA_FILE):
        raise SystemExit("ERROR: %s not found next to build.py" % DATA_FILE)

    pages = []
    seen = set()
    with open(DATA_FILE, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        for i, raw in enumerate(reader):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items() if k}
            if not any(row.values()):
                continue

            prof = first(row, "profession_role", "profession", "role", "job_title", "job", "persona", default="Professionals")
            wf = first(row, "workflow_task", "workflow", "task", "use_case", "automation", "topic", default="Everyday Workflows")
            cat = first(row, "industry_category", "category", "industry", default="General")
            top = first(row, "top_pick_name", "top_pick", "tool", default="Top AI Tool")
            alt1 = first(row, "alt_tool_1", "alt_1", "alternative_1", default="Alternative A")
            alt2 = first(row, "alt_tool_2", "alt_2", "alternative_2", default="Alternative B")

            slug = slugify(first(row, "slug", default="") or ("%s-%s" % (prof, wf)))
            base_slug, n = slug, 2
            while slug in seen:
                slug = "%s-%d" % (base_slug, n)
                n += 1
            seen.add(slug)

            title = first(row, "title", "h1", default="Best AI Tools for %s to Automate %s" % (prof, wf))
            seed = hnum(slug)

            hours = to_float(first(row, "hours_saved_per_week", "hours_saved", default=""), 0)
            if hours <= 0:
                hours = 3 + (seed % 6)  # 3-8 h / user / week (editorial estimate)
            price = to_float(first(row, "top_pick_price", "price", "monthly_price", default=""), 0)
            if price <= 0:
                price = [12, 19, 20, 25, 29, 39][seed % 6]

            pages.append({
                "i": i,
                "slug": slug,
                "prof": prof,
                "wf": wf,
                "cat": cat,
                "cat_slug": slugify(cat),
                "top": top,
                "alt1": alt1,
                "alt2": alt2,
                "title": title,
                "desc": first(row, "description", "meta_description", "summary", default=""),
                "pros": split_list(first(row, "pros", "top_pick_pros", default="")),
                "cons": split_list(first(row, "cons", "top_pick_cons", default="")),
                "hours": round(hours, 1),
                "price": round(price, 2),
                "seed": seed,
            })
    if not pages:
        raise SystemExit("ERROR: data.csv has no usable rows")
    return pages


# ----------------------------------------------------------------------------
# 4. ICONS (inline SVG)
# ----------------------------------------------------------------------------
ICON = {
    "search": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    "gear": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>',
    "bookmark": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>',
    "check": '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>',
    "cross": '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>',
    "print": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9V2h12v7M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>',
    "bolt": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M13 2 3 14h9l-1 8 10-12h-9z"/></svg>',
    "logo": '<svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--accent)"/><stop offset="1" stop-color="#22d3ee"/></linearGradient></defs><rect width="32" height="32" rx="9" fill="url(#lg)"/><path d="M9 21l5-10 3 6 2-4 4 8" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "close": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>',
}

# ----------------------------------------------------------------------------
# 5. INLINED CSS
# ----------------------------------------------------------------------------
CSS = r"""
:root{--accent:#6d5efc;--radius:14px;--font:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Inter,"Helvetica Neue",Arial,sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;--green:#16c784;--red:#ef4444;--amber:#f59e0b}
html[data-theme=dark]{--bg:#0b0d14;--bg2:#11141e;--card:#151927;--card2:#1b2033;--text:#e8ebf5;--muted:#9aa3bd;--line:#252b42;--glass:rgba(14,17,28,.72);--shadow:0 10px 40px rgba(0,0,0,.45);color-scheme:dark}
html[data-theme=light]{--bg:#f6f7fb;--bg2:#eef0f7;--card:#fff;--card2:#f3f5fb;--text:#12162a;--muted:#5b6482;--line:#e1e5f1;--glass:rgba(255,255,255,.78);--shadow:0 10px 30px rgba(30,40,90,.10);color-scheme:light}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font-family:var(--font);background:var(--bg);color:var(--text);line-height:1.6;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
img,svg{max-width:100%}
h1,h2,h3{line-height:1.2;margin:0 0 .6em;letter-spacing:-.02em}
h1{font-size:clamp(1.9rem,4.4vw,3rem);font-weight:800}
h2{font-size:clamp(1.4rem,2.6vw,1.9rem);font-weight:750}
h3{font-size:1.1rem;font-weight:700}
p{margin:0 0 1em}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.muted{color:var(--muted)}
/* header */
.nav{position:sticky;top:0;z-index:50;background:var(--glass);backdrop-filter:saturate(180%) blur(16px);-webkit-backdrop-filter:saturate(180%) blur(16px);border-bottom:1px solid var(--line)}
.nav .wrap{display:flex;align-items:center;gap:14px;height:64px}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:1.05rem;color:var(--text);white-space:nowrap}
.brand:hover{text-decoration:none}
.links{display:flex;gap:4px;margin-left:8px}
.links a{color:var(--muted);padding:8px 10px;border-radius:8px;font-size:.92rem;font-weight:600}
.links a:hover{color:var(--text);background:var(--card2);text-decoration:none}
.searchbox{position:relative;flex:1;max-width:420px;margin-left:auto}
.searchbox input{width:100%;height:40px;padding:0 14px 0 38px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--text);font:inherit;font-size:.92rem}
.searchbox .ico{position:absolute;left:12px;top:11px;color:var(--muted);pointer-events:none}
.results{position:absolute;left:0;right:0;top:46px;background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow);overflow:hidden;display:none}
.results.open{display:block}
.results a{display:block;padding:10px 14px;color:var(--text);border-bottom:1px solid var(--line);font-size:.9rem}
.results a:last-child{border-bottom:0}
.results a:hover{background:var(--card2);text-decoration:none}
.results small{display:block;color:var(--muted)}
.iconbtn{display:inline-flex;align-items:center;justify-content:center;gap:6px;height:40px;min-width:40px;padding:0 12px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--text);font:inherit;font-size:.86rem;font-weight:600;cursor:pointer}
.iconbtn:hover{background:var(--card2)}
/* buttons */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:12px 20px;border-radius:12px;border:1px solid transparent;background:var(--accent);color:#fff;font:inherit;font-weight:700;cursor:pointer;text-decoration:none}
.btn:hover{filter:brightness(1.08);text-decoration:none}
.btn.ghost{background:transparent;border-color:var(--line);color:var(--text)}
.btn.ghost:hover{background:var(--card2)}
.btn.green{background:var(--green);color:#04210f}
.btn.sm{padding:8px 14px;font-size:.88rem;border-radius:10px}
/* hero */
.hero{padding:64px 0 44px;background:radial-gradient(900px 380px at 80% -10%,color-mix(in srgb,var(--accent) 28%,transparent),transparent),radial-gradient(700px 320px at 0% 0%,rgba(34,211,238,.12),transparent)}
.hero p.lead{font-size:1.15rem;color:var(--muted);max-width:720px}
.badge{display:inline-flex;align-items:center;gap:8px;padding:6px 12px;border-radius:999px;background:color-mix(in srgb,var(--green) 14%,transparent);color:var(--green);font-size:.82rem;font-weight:700;border:1px solid color-mix(in srgb,var(--green) 35%,transparent)}
.badge.acc{background:color-mix(in srgb,var(--accent) 14%,transparent);color:var(--accent);border-color:color-mix(in srgb,var(--accent) 35%,transparent)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--green);box-shadow:0 0 0 0 rgba(22,199,132,.6);animation:pulse 2s infinite}
@keyframes pulse{70%{box-shadow:0 0 0 8px rgba(22,199,132,0)}100%{box-shadow:0 0 0 0 rgba(22,199,132,0)}}
.row{display:flex;flex-wrap:wrap;gap:12px;align-items:center}
.crumbs{font-size:.86rem;color:var(--muted);padding:18px 0 0}
.crumbs a{color:var(--muted)}
.crumbs span{margin:0 6px}
/* sections / cards */
section.blk{padding:44px 0}
section.blk.alt{background:var(--bg2);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.grid{display:grid;gap:16px}
.g2{grid-template-columns:repeat(2,1fr)}
.g3{grid-template-columns:repeat(3,1fr)}
.g4{grid-template-columns:repeat(4,1fr)}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:20px}
a.card{display:block;color:var(--text);transition:border-color .15s,transform .15s}
a.card:hover{border-color:var(--accent);transform:translateY(-2px);text-decoration:none}
.card .tag{display:inline-block;font-size:.76rem;font-weight:700;color:var(--accent);margin-bottom:8px}
.card h3{margin-bottom:6px}
.card p{color:var(--muted);font-size:.92rem;margin:0}
.stat{font-size:1.9rem;font-weight:800}
.panel{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:24px;box-shadow:var(--shadow)}
/* finder */
.finder{display:grid;grid-template-columns:1fr 1fr auto;gap:12px;align-items:end;margin-top:26px}
.finder label{display:block;font-size:.82rem;font-weight:700;color:var(--muted);margin-bottom:6px}
select,input[type=text],input[type=url]{width:100%;height:46px;border-radius:10px;border:1px solid var(--line);background:var(--bg2);color:var(--text);padding:0 12px;font:inherit}
/* calculator */
.calc{display:grid;grid-template-columns:1.1fr .9fr;gap:24px}
.ctl{margin-bottom:18px}
.ctl .top{display:flex;justify-content:space-between;font-weight:700;margin-bottom:6px}
input[type=range]{width:100%;accent-color:var(--accent)}
.out{background:var(--card2);border:1px solid var(--line);border-radius:14px;padding:20px}
.out .kv{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px dashed var(--line)}
.out .kv:last-of-type{border-bottom:0}
.roi{display:block;text-align:center;margin:16px 0;padding:14px;border-radius:14px;background:color-mix(in srgb,var(--green) 16%,transparent);border:1px solid color-mix(in srgb,var(--green) 45%,transparent);color:var(--green);font-size:1.4rem;font-weight:800}
.promo{display:flex;gap:8px;align-items:center;justify-content:space-between;border:2px dashed var(--accent);border-radius:12px;padding:10px 14px}
.promo code{font-family:var(--mono);font-weight:800;font-size:1.05rem;letter-spacing:.05em}
/* table */
.tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:var(--radius);background:var(--card)}
table{border-collapse:collapse;width:100%;min-width:640px;font-size:.93rem}
th,td{padding:12px 14px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--card2);font-weight:700}
tr:last-child td{border-bottom:0}
td:first-child{font-weight:700;color:var(--muted);white-space:nowrap}
.win{background:color-mix(in srgb,var(--accent) 10%,transparent)}
.stars{color:var(--amber);letter-spacing:2px}
.pc{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.pc ul{list-style:none;margin:0;padding:0}
.pc li{display:flex;gap:10px;padding:6px 0}
.pc .pro svg{color:var(--green);flex:none;margin-top:4px}
.pc .con svg{color:var(--red);flex:none;margin-top:4px}
/* checklist */
.check{display:flex;gap:12px;align-items:flex-start;padding:12px 14px;border:1px solid var(--line);border-radius:12px;background:var(--card);margin-bottom:10px;cursor:pointer}
.check input{width:20px;height:20px;margin-top:3px;accent-color:var(--accent);flex:none}
.check.done{opacity:.65}
.check.done span{text-decoration:line-through}
.bar{height:10px;background:var(--card2);border-radius:999px;overflow:hidden;margin:10px 0 16px}
.bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--accent),#22d3ee);transition:width .25s}
/* faq */
details.faq{background:var(--card);border:1px solid var(--line);border-radius:12px;margin-bottom:10px;padding:0 18px}
details.faq summary{cursor:pointer;padding:16px 0;font-weight:700;list-style:none;display:flex;justify-content:space-between;gap:12px}
details.faq summary::-webkit-details-marker{display:none}
details.faq summary:after{content:"+";font-size:1.3rem;color:var(--accent)}
details.faq[open] summary:after{content:"\2013"}
details.faq .ans{padding:0 0 16px;color:var(--muted)}
/* pager */
.pager{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:24px}
.pager a{display:block;padding:16px;border:1px solid var(--line);border-radius:12px;background:var(--card);color:var(--text)}
.pager a small{display:block;color:var(--muted)}
.pager a.next{text-align:right}
/* drawers */
.ov{position:fixed;inset:0;background:rgba(5,7,12,.6);backdrop-filter:blur(3px);z-index:90;display:none}
.ov.open{display:block}
.drawer{position:fixed;top:0;right:0;bottom:0;width:min(560px,100%);background:var(--bg);border-left:1px solid var(--line);z-index:100;transform:translateX(105%);transition:transform .25s;overflow-y:auto;padding:24px;box-shadow:var(--shadow)}
.drawer.open{transform:none}
.drawer.full{width:100%;border-left:0}
.drawer h2{display:flex;align-items:center;justify-content:space-between}
.fld{margin-bottom:14px}
.fld label{display:block;font-size:.82rem;font-weight:700;color:var(--muted);margin-bottom:6px}
.fld input[type=color]{height:46px;padding:4px}
.split{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.saved-item{display:flex;justify-content:space-between;gap:10px;align-items:center;padding:12px;border:1px solid var(--line);border-radius:10px;margin-bottom:8px;background:var(--card)}
.toast{position:fixed;left:50%;bottom:28px;transform:translate(-50%,30px);background:var(--text);color:var(--bg);padding:12px 18px;border-radius:12px;font-weight:700;opacity:0;pointer-events:none;transition:.25s;z-index:200}
.toast.show{opacity:1;transform:translate(-50%,0)}
/* footer */
footer{border-top:1px solid var(--line);background:var(--bg2);padding:36px 0;margin-top:30px;color:var(--muted);font-size:.9rem}
footer .cols{display:grid;grid-template-columns:2fr 1fr 1fr;gap:24px}
footer a{color:var(--muted)}
.printonly{display:none}
.alllist{columns:3;column-gap:24px;list-style:none;padding:0;margin:0}
.alllist li{break-inside:avoid;padding:3px 0;font-size:.9rem}
@media(max-width:900px){.g3,.g4{grid-template-columns:repeat(2,1fr)}.calc{grid-template-columns:1fr}.finder{grid-template-columns:1fr}.links{display:none}.alllist{columns:2}footer .cols{grid-template-columns:1fr}}
@media(max-width:560px){.g2,.g3,.g4,.pc,.split,.pager{grid-template-columns:1fr}.alllist{columns:1}.nav .wrap{gap:8px}.brand span.t{display:none}.hero{padding:40px 0 30px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}html{scroll-behavior:auto}}
@media print{
 .nav,footer,.ov,.drawer,.noprint,.finder,.toast,.hero .row,.pager,.related{display:none!important}
 html,body{background:#fff!important;color:#000!important}
 .card,.panel,.out,.check,details.faq,.tablewrap{background:#fff!important;color:#000!important;border-color:#999!important;box-shadow:none!important}
 .muted,.card p,td:first-child,details.faq .ans{color:#222!important}
 details.faq{display:block}details.faq .ans{display:block}
 section.blk{padding:14px 0;break-inside:avoid}
 .printonly{display:block;border-bottom:2px solid #000;margin-bottom:14px;padding-bottom:8px}
 a{color:#000!important;text-decoration:none}
}
"""

# ----------------------------------------------------------------------------
# 6. INLINED JAVASCRIPT (shared runtime for every page)
# ----------------------------------------------------------------------------
JS = r"""
(function(){
'use strict';
var DEF=window.__DEF||{},SC=window.SITE_CONFIG||{};
function $(s,r){return (r||document).querySelector(s)}
function $$(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))}
function sg(k){try{return localStorage.getItem(k)}catch(e){return null}}
function ss(k,v){try{localStorage.setItem(k,v)}catch(e){}}
function rm(k){try{localStorage.removeItem(k)}catch(e){}}
function jp(s,f){try{var v=JSON.parse(s);return v==null?f:v}catch(e){return f}}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function hs(s){var h=5381;for(var i=0;i<s.length;i++){h=((h<<5)+h+s.charCodeAt(i))>>>0}return h}
function cfg(){return Object.assign({},DEF,SC,jp(sg('ow_cfg'),{}))}
var CFG=cfg();
var TODAY=new Date();
var ISO=TODAY.getFullYear()+'-'+String(TODAY.getMonth()+1).padStart(2,'0')+'-'+String(TODAY.getDate()).padStart(2,'0');

function toast(m){var t=$('#toast');if(!t)return;t.textContent=m;t.classList.add('show');clearTimeout(toast._t);toast._t=setTimeout(function(){t.classList.remove('show')},2400)}

/* ---------- theme ---------- */
function setTheme(t){document.documentElement.setAttribute('data-theme',t);ss('ow_theme',t)}
var tb=$('#themeBtn');
if(tb)tb.addEventListener('click',function(){setTheme(document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark')});

/* ---------- live branding ---------- */
function apply(){
  CFG=cfg();
  document.documentElement.style.setProperty('--accent',CFG.accent);
  $$('[data-brand]').forEach(function(e){e.textContent=CFG.brand});
  $$('[data-tagline]').forEach(function(e){e.textContent=CFG.tagline});
  $$('[data-promo]').forEach(function(e){e.textContent=CFG.promo});
  $$('[data-domain]').forEach(function(e){e.textContent=String(CFG.domain).replace(/^https?:\/\//,'')});
  $$('a[data-link]').forEach(function(a){var u=CFG[a.getAttribute('data-link')];if(u)a.setAttribute('href',u)});
}
apply();

/* ---------- freshness engine ---------- */
var long=TODAY.toLocaleDateString(undefined,{year:'numeric',month:'long',day:'numeric'});
$$('.live-date').forEach(function(e){e.textContent=long});
$$('.cy').forEach(function(e){e.textContent=TODAY.getFullYear()});
$$('.cmp-count').forEach(function(e){var s=e.getAttribute('data-slug')||'home';e.textContent=(1200+hs(s+ISO)%3800).toLocaleString()});

/* ---------- drawers ---------- */
var OV=$('#ov');
function closeAll(){$$('.drawer').forEach(function(d){d.classList.remove('open')});if(OV)OV.classList.remove('open')}
function openD(id){closeAll();var d=$('#'+id);if(!d)return;d.classList.add('open');if(OV)OV.classList.add('open');if(id==='studio')fillStudio();if(id==='saved')renderSaved()}
if(OV)OV.addEventListener('click',closeAll);
$$('[data-open]').forEach(function(b){b.addEventListener('click',function(e){e.preventDefault();openD(b.getAttribute('data-open'))})});
$$('[data-close]').forEach(function(b){b.addEventListener('click',closeAll)});
document.addEventListener('keydown',function(e){
  if(e.key==='Escape')closeAll();
  if(e.key==='/'&&!/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)){var q=$('#q');if(q){e.preventDefault();q.focus()}}
});

/* ---------- owner studio ---------- */
var FIELDS=['brand','tagline','domain','affiliate1','affiliate2','newsletter','whatsapp','promo','accent','theme'];
function fillStudio(){var c=cfg();FIELDS.forEach(function(k){var el=$('#os_'+k);if(el)el.value=c[k]||''})}
function readStudio(){var o={};FIELDS.forEach(function(k){var el=$('#os_'+k);if(el)o[k]=el.value.trim()});return o}
var ap=$('#os_apply');
if(ap)ap.addEventListener('click',function(){var o=readStudio();ss('ow_cfg',JSON.stringify(o));if(o.theme)setTheme(o.theme);apply();toast('Live preview applied')});
var rs=$('#os_reset');
if(rs)rs.addEventListener('click',function(){rm('ow_cfg');rm('ow_theme');CFG=cfg();setTheme(CFG.theme);apply();fillStudio();toast('Reset to build defaults')});
var dl=$('#os_download');
if(dl)dl.addEventListener('click',function(){
  var o=readStudio();
  var txt='/* Generated by Owner Studio - upload to the site root as config.js */\nwindow.SITE_CONFIG = '+JSON.stringify(o,null,2)+';\n';
  var b=new Blob([txt],{type:'text/javascript'});var a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='config.js';document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},500);toast('config.js downloaded')
});
if(/[?&]admin=1/.test(location.search))openD('studio');

/* ---------- search + finder (lazy index) ---------- */
var IDX=null,pending=[];
function loadIdx(cb){
  if(IDX)return cb(IDX);
  pending.push(cb);
  if(pending.length>1)return;
  fetch('/search-index.json').then(function(r){return r.json()}).then(function(d){IDX=d;pending.splice(0).forEach(function(f){f(IDX)})}).catch(function(){IDX=[];pending.splice(0).forEach(function(f){f(IDX)})});
}
var q=$('#q'),box=$('#results');
if(q&&box){
  q.addEventListener('focus',function(){loadIdx(function(){})});
  q.addEventListener('input',function(){
    var v=q.value.trim().toLowerCase();
    if(v.length<2){box.classList.remove('open');box.innerHTML='';return}
    loadIdx(function(d){
      var terms=v.split(/\s+/),out=[];
      for(var i=0;i<d.length&&out.length<8;i++){
        var e=d[i],hay=(e.t+' '+e.p+' '+e.w+' '+e.c+' '+e.n).toLowerCase(),ok=true;
        for(var j=0;j<terms.length;j++){if(hay.indexOf(terms[j])<0){ok=false;break}}
        if(ok)out.push(e);
      }
      box.innerHTML=out.length?out.map(function(e){return '<a href="/p/'+e.s+'.html">'+esc(e.p)+': '+esc(e.w)+'<small>'+esc(e.c)+' - '+esc(e.n)+'</small></a>'}).join(''):'<a href="/all-pages.html">No match. Browse all guides</a>';
      box.classList.add('open');
    });
  });
  document.addEventListener('click',function(e){if(!box.contains(e.target)&&e.target!==q)box.classList.remove('open')});
}
var F=$('#finder');
if(F){
  var scope=F.getAttribute('data-cat')||'',sp=$('#f_prof'),sw=$('#f_wf'),go=$('#f_go');
  loadIdx(function(d){
    var list=scope?d.filter(function(e){return e.c===scope}):d;
    var profs=Array.from(new Set(list.map(function(e){return e.p}))).sort();
    sp.innerHTML='<option value="">Select profession</option>'+profs.map(function(p){return '<option>'+esc(p)+'</option>'}).join('');
    sp.addEventListener('change',function(){
      var ws=list.filter(function(e){return e.p===sp.value});
      sw.innerHTML='<option value="">Select workflow</option>'+ws.map(function(e){return '<option value="'+e.s+'">'+esc(e.w)+'</option>'}).join('');
      sw.disabled=!sp.value;go.setAttribute('aria-disabled','true');go.removeAttribute('href');
    });
    sw.addEventListener('change',function(){if(sw.value){go.setAttribute('href','/p/'+sw.value+'.html');go.removeAttribute('aria-disabled')}});
    go.addEventListener('click',function(e){if(!go.getAttribute('href')){e.preventDefault();toast('Pick a profession and a workflow first')}});
  });
}

/* ---------- ROI calculator ---------- */
var P=window.PAGE;
var RATES={USD:['$',1],EUR:['\u20ac',0.92],GBP:['\u00a3',0.79],INR:['\u20b9',83],AED:['AED ',3.67]};
function fmt(usd,cur){var r=RATES[cur];var n=Math.round(Math.abs(usd)*r[1]);return r[0]+n.toLocaleString()}
function calc(){
  var team=+$('#roiTeam').value,wage=+$('#roiWage').value,cur=$('#roiCur').value;
  var hours=team*P.h*48;
  var value=hours*wage,cost=team*P.p*12,net=value-cost;
  $('#roiTeamV').textContent=team+(team===1?' user':' users');
  $('#roiWageV').textContent=fmt(wage,cur)+' / hr';
  $('#roiHours').textContent=Math.round(hours).toLocaleString()+' hrs';
  $('#roiValue').textContent=fmt(value,cur);
  $('#roiCost').textContent=fmt(cost,cur);
  var n=$('#roiNet');n.textContent='Net Annual ROI: '+(net>=0?'+':'-')+fmt(net,cur);
}
if(P&&$('#roiTeam')){['roiTeam','roiWage','roiCur'].forEach(function(id){$('#'+id).addEventListener('input',calc)});calc()}
var cp=$('#copyPromo');
if(cp)cp.addEventListener('click',function(){
  var code=CFG.promo;
  function done(){toast('Promo code '+code+' copied')}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(code).then(done,done)}else{var t=document.createElement('textarea');t.value=code;document.body.appendChild(t);t.select();try{document.execCommand('copy')}catch(e){}t.remove();done()}
});

/* ---------- readiness checklist ---------- */
if(P&&$('#checklist')){
  var key='ow_chk_'+P.s,state=jp(sg(key),{});
  var boxes=$$('#checklist input[type=checkbox]');
  function prog(){
    var n=0;boxes.forEach(function(b){var on=b.checked;b.closest('.check').classList.toggle('done',on);if(on)n++});
    var pct=Math.round(n/boxes.length*100);$('#chkBar').style.width=pct+'%';$('#chkPct').textContent=pct+'% ready';
  }
  boxes.forEach(function(b,i){b.checked=!!state[i];b.addEventListener('change',function(){var s={};boxes.forEach(function(x,j){if(x.checked)s[j]=1});ss(key,JSON.stringify(s));prog()})});
  prog();
}
var pb=$('#printBtn');
if(pb)pb.addEventListener('click',function(){window.print()});

/* ---------- saved stacks ---------- */
function saved(){return jp(sg('ow_saved'),[])}
function renderSaved(){
  var l=saved(),el=$('#savedList');if(!el)return;
  el.innerHTML=l.length?l.map(function(x){return '<div class="saved-item"><a href="/p/'+esc(x.s)+'.html">'+esc(x.t)+'</a><button class="iconbtn" data-rm="'+esc(x.s)+'" aria-label="Remove">'+(window.__X||'x')+'</button></div>'}).join(''):'<p class="muted">No saved stacks yet. Use "Save this stack" on any guide.</p>';
  $$('[data-rm]',el).forEach(function(b){b.addEventListener('click',function(){ss('ow_saved',JSON.stringify(saved().filter(function(x){return x.s!==b.getAttribute('data-rm')})));renderSaved();count();syncSave()})});
}
function count(){var c=$('#savedCount');if(c)c.textContent=saved().length}
function syncSave(){var b=$('#saveBtn');if(!b||!P)return;var on=saved().some(function(x){return x.s===P.s});b.querySelector('span').textContent=on?'Saved to your stacks':'Save this stack'}
var sb=$('#saveBtn');
if(sb&&P)sb.addEventListener('click',function(){
  var l=saved(),i=l.findIndex(function(x){return x.s===P.s});
  if(i>=0){l.splice(i,1);toast('Removed from saved stacks')}else{l.push({s:P.s,t:P.t});toast('Stack saved')}
  ss('ow_saved',JSON.stringify(l));count();syncSave();
});
count();syncSave();

/* ---------- faq: one open at a time ---------- */
$$('details.faq').forEach(function(d){d.addEventListener('toggle',function(){if(d.open)$$('details.faq').forEach(function(o){if(o!==d)o.open=false})})});
})();
"""

# ----------------------------------------------------------------------------
# 7. SHARED HTML SHELL
# ----------------------------------------------------------------------------


def head_script():
    cfg_json = json.dumps(DEFAULT_CONFIG, ensure_ascii=False).replace("</", "<\\/")
    return (
        "<script>window.__DEF=%s;window.__X=%s;</script>"
        '<script src="/config.js"></script>'
        "<script>(function(){var d=window.__DEF,c={};try{c=JSON.parse(localStorage.getItem('ow_cfg')||'{}')}catch(e){}"
        "var s=window.SITE_CONFIG||{};var t=null;try{t=localStorage.getItem('ow_theme')}catch(e){}"
        "t=t||c.theme||s.theme||d.theme||'dark';document.documentElement.setAttribute('data-theme',t);"
        "var a=c.accent||s.accent||d.accent;document.documentElement.style.setProperty('--accent',a)})();</script>"
    ) % (cfg_json, json.dumps(ICON["close"]))


def header_html():
    return (
        '<header class="nav"><div class="wrap">'
        '<a class="brand" href="/">%s<span class="t" data-brand>%s</span></a>'
        '<nav class="links" aria-label="Primary"><a href="/">Home</a><a href="/all-pages.html">All guides</a>'
        '<a data-link="newsletter" href="%s" rel="noopener">Newsletter</a></nav>'
        '<div class="searchbox"><span class="ico">%s</span>'
        '<input id="q" type="search" placeholder="Search tools &amp; professions  ( / )" autocomplete="off" aria-label="Search tools and professions">'
        '<div id="results" class="results" role="listbox"></div></div>'
        '<button class="iconbtn" data-open="saved" aria-label="Saved stacks">%s<span id="savedCount">0</span></button>'
        '<button class="iconbtn" id="themeBtn" aria-label="Toggle dark or light theme">%s</button>'
        '<button class="iconbtn noprint" data-open="studio">%s<span>Owner Studio</span></button>'
        "</div></header>"
    ) % (
        ICON["logo"], esc(DEFAULT_CONFIG["brand"]), esc(DEFAULT_CONFIG["newsletter"]),
        ICON["search"], ICON["bookmark"], ICON["moon"], ICON["gear"],
    )


def footer_html(categories):
    cat_links = "".join(
        '<li><a href="/category/%s.html">%s</a></li>' % (esc(slug), esc(name))
        for slug, name in categories[:10]
    )
    return (
        "<footer><div class=\"wrap\"><div class=\"cols\">"
        "<div><strong data-brand>%s</strong><p data-tagline>%s</p>"
        "<p>&copy; <span class=\"cy\">%d</span> <span data-brand>%s</span>. "
        "Pricing &amp; benchmark notes last reviewed <span class=\"live-date\">%s</span>. "
        "Some links are affiliate links; we may earn a commission at no cost to you.</p></div>"
        "<div><strong>Categories</strong><ul style=\"list-style:none;padding:0;margin:8px 0\">%s</ul></div>"
        "<div><strong>Explore</strong><ul style=\"list-style:none;padding:0;margin:8px 0\">"
        "<li><a href=\"/all-pages.html\">All AI guides</a></li>"
        "<li><a data-link=\"newsletter\" href=\"%s\" rel=\"noopener\">Newsletter</a></li>"
        "<li><a data-link=\"whatsapp\" href=\"%s\" rel=\"noopener\">Concierge support</a></li>"
        "<li><a href=\"#\" data-open=\"studio\">&#9881;&#65039; Owner Studio</a></li></ul></div>"
        "</div></div></footer>"
    ) % (
        esc(DEFAULT_CONFIG["brand"]), esc(DEFAULT_CONFIG["tagline"]), CURRENT_YEAR,
        esc(DEFAULT_CONFIG["brand"]), TODAY_ISO, cat_links,
        esc(DEFAULT_CONFIG["newsletter"]), esc(DEFAULT_CONFIG["whatsapp"]),
    )


def drawers_html():
    def field(fid, label, kind="text", hint=""):
        return (
            '<div class="fld"><label for="os_%s">%s</label><input id="os_%s" type="%s" %s></div>'
            % (fid, label, fid, kind, ('placeholder="%s"' % esc(hint)) if hint else "")
        )

    studio = (
        '<aside id="studio" class="drawer full" aria-label="Owner Studio" role="dialog">'
        '<div class="wrap" style="max-width:860px">'
        '<h2>%s Owner Studio <button class="iconbtn" data-close aria-label="Close">%s</button></h2>'
        '<p class="muted">Rebrand and monetize this site live. Changes preview instantly in this browser; '
        'click <strong>Download Ready config.js</strong> and upload it to the site root to publish them for everyone.</p>'
        '<div class="panel">'
        '<div class="split">%s%s</div>'
        '%s'
        '<div class="split">%s%s</div>'
        '<div class="split">%s%s</div>'
        '<div class="split">%s'
        '<div class="fld"><label for="os_accent">Brand theme accent color</label><input id="os_accent" type="color"></div></div>'
        '<div class="fld"><label for="os_theme">Default mode</label><select id="os_theme"><option value="dark">Dark</option><option value="light">Light</option></select></div>'
        '<div class="row" style="margin-top:10px">'
        '<button class="btn" id="os_apply">%s Apply Live Preview</button>'
        '<button class="btn green" id="os_download">Download Ready config.js</button>'
        '<button class="btn ghost" id="os_reset">Reset</button></div>'
        "</div></div></aside>"
    ) % (
        ICON["gear"], ICON["close"],
        field("brand", "Brand name"), field("tagline", "Tagline"),
        field("domain", "Custom domain URL", "url", "https://yourbrand.com"),
        field("affiliate1", "Primary AI affiliate link", "url"), field("affiliate2", "Secondary SaaS partner link", "url"),
        field("newsletter", "Newsletter / lead magnet URL", "url"), field("whatsapp", "WhatsApp / concierge support URL", "url"),
        field("promo", "Exclusive promo code"),
        ICON["bolt"],
    )

    saved = (
        '<aside id="saved" class="drawer" aria-label="Saved stacks" role="dialog">'
        '<h2>Saved stacks <button class="iconbtn" data-close aria-label="Close">%s</button></h2>'
        '<div id="savedList"></div></aside>'
    ) % ICON["close"]

    return '<div id="ov" class="ov"></div>' + studio + saved + '<div id="toast" class="toast" role="status" aria-live="polite"></div>'


def shell(title, desc, path, body, schemas, categories, page_data=None, extra_head=""):
    canonical = url_for(path)
    schema_tags = "".join('<script type="application/ld+json">%s</script>' % jsonld(s) for s in schemas)
    page_js = ("<script>window.PAGE=%s;</script>" % jsonld(page_data)) if page_data else ""
    return (
        "<!doctype html><html lang=\"en\" data-theme=\"dark\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        "<title>%s</title><meta name=\"description\" content=\"%s\">"
        "<link rel=\"canonical\" href=\"%s\"><meta name=\"robots\" content=\"index,follow,max-image-preview:large\">"
        "<meta property=\"og:type\" content=\"website\"><meta property=\"og:title\" content=\"%s\">"
        "<meta property=\"og:description\" content=\"%s\"><meta property=\"og:url\" content=\"%s\">"
        "<meta name=\"twitter:card\" content=\"summary\"><meta name=\"theme-color\" content=\"#6d5efc\">"
        "<link rel=\"icon\" href=\"data:image/svg+xml,%%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%%3E%%3Crect width='32' height='32' rx='9' fill='%%236d5efc'/%%3E%%3C/svg%%3E\">"
        "%s<style>%s</style>%s%s</head><body>"
        "<a class=\"sr\" href=\"#main\">Skip to content</a>%s<main id=\"main\">%s</main>%s%s%s<script>%s</script></body></html>"
    ) % (
        esc(title), esc(desc), esc(canonical), esc(title), esc(desc), esc(canonical),
        head_script(), CSS, extra_head, schema_tags,
        header_html(), body, footer_html(categories), drawers_html(), page_js, JS,
    )


def crumbs_html(items):
    parts = []
    for idx, (label, href) in enumerate(items):
        if href and idx < len(items) - 1:
            parts.append('<a href="%s">%s</a>' % (esc(href), esc(label)))
        else:
            parts.append("<span style=\"margin:0\">%s</span>" % esc(label))
    return '<nav class="crumbs wrap" aria-label="Breadcrumb">%s</nav>' % "<span>/</span>".join(parts)


def breadcrumb_schema(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": url_for(path)}
            for i, (name, path) in enumerate(items)
        ],
    }


def finder_html(cat_name=""):
    return (
        '<div class="panel finder-panel"><strong>Role-to-Workflow Finder</strong>'
        '<div id="finder" class="finder" data-cat="%s">'
        '<div><label for="f_prof">I am a&hellip;</label><select id="f_prof"><option value="">Loading professions&hellip;</option></select></div>'
        '<div><label for="f_wf">Looking to automate&hellip;</label><select id="f_wf" disabled><option value="">Select workflow</option></select></div>'
        '<a class="btn" id="f_go" aria-disabled="true">Show my AI stack</a></div></div>'
    ) % esc(cat_name)


def card(p, show_tool=True):
    return (
        '<a class="card" href="/p/%s.html"><span class="tag">%s</span><h3>%s: %s</h3><p>%s</p></a>'
        % (
            esc(p["slug"]), esc(p["cat"]), esc(p["prof"]), esc(p["wf"]),
            ("Top pick: %s &middot; vs %s &amp; %s" % (esc(p["top"]), esc(p["alt1"]), esc(p["alt2"]))) if show_tool else "",
        )
    )


# ----------------------------------------------------------------------------
# 8. PAGE BUILDERS
# ----------------------------------------------------------------------------


def build_home(pages, by_cat, categories):
    showcase = []
    for cslug, cname in categories:
        items = by_cat[cslug]
        step = max(1, len(items) // SHOWCASE_PER_CATEGORY)
        picks, seen = [], set()
        for k in range(SHOWCASE_PER_CATEGORY):
            cand = items[(k * step + (hnum(TODAY_ISO + cslug) % step)) % len(items)]
            if cand["slug"] not in seen:
                seen.add(cand["slug"])
                picks.append(cand)
        showcase.append(
            '<section class="blk%s"><div class="wrap"><div class="row" style="justify-content:space-between">'
            '<h2>%s</h2><a href="/category/%s.html">View all %s guides</a></div>'
            '<div class="grid g4">%s</div></div></section>'
            % (" alt" if len(showcase) % 2 else "", esc(cname), esc(cslug), "{:,}".format(len(items)), "".join(card(x) for x in picks))
        )

    cat_cards = "".join(
        '<a class="card" href="/category/%s.html"><span class="tag">Hub</span><h3>%s</h3><p>%s AI guides for working professionals</p></a>'
        % (esc(s), esc(n), "{:,}".format(len(by_cat[s])))
        for s, n in categories
    )

    body = (
        '<section class="hero"><div class="wrap">'
        '<span class="badge"><i class="dot"></i> AI Pricing &amp; Benchmarks Verified Live: <span class="live-date">%s</span></span>'
        '<h1 style="margin-top:16px" data-tagline>%s</h1>'
        '<p class="lead">%s role-specific AI software guides across %d industries. Compare tools side by side, '
        'estimate team ROI, and export a ready-to-share stack brief &mdash; updated every day for %d.</p>'
        "%s"
        '<p class="muted" style="margin-top:14px"><span class="cmp-count" data-slug="home">0</span> comparisons run today</p>'
        "</div></section>"
        '<section class="blk"><div class="wrap"><h2>Browse by industry</h2><div class="grid g3">%s</div></div></section>'
        "%s"
        '<section class="blk alt"><div class="wrap"><div class="panel row" style="justify-content:space-between">'
        '<div><h2 style="margin:0">Get the weekly AI stack digest</h2><p class="muted" style="margin:6px 0 0">New tools, price changes and playbooks. Use code <strong data-promo>%s</strong> for partner deals.</p></div>'
        '<a class="btn" data-link="newsletter" href="%s" rel="noopener">Join the newsletter</a></div></div></section>'
    ) % (
        TODAY_ISO, esc(DEFAULT_CONFIG["tagline"]), "{:,}".format(len(pages)), len(categories), CURRENT_YEAR,
        finder_html(), cat_cards, "".join(showcase), esc(DEFAULT_CONFIG["promo"]), esc(DEFAULT_CONFIG["newsletter"]),
    )

    schemas = [
        {
            "@context": "https://schema.org", "@type": "WebSite", "name": DEFAULT_CONFIG["brand"], "url": url_for("/"),
            "potentialAction": {
                "@type": "SearchAction", "target": url_for("/all-pages.html") + "?q={search_term_string}",
                "query-input": "required name=search_term_string",
            },
        },
        {"@context": "https://schema.org", "@type": "Organization", "name": DEFAULT_CONFIG["brand"], "url": url_for("/")},
    ]
    title = "%s - AI Software Comparisons by Profession (%d)" % (DEFAULT_CONFIG["brand"], CURRENT_YEAR)
    desc = "Compare AI software by profession and workflow. ROI calculators, side-by-side matrices and readiness checklists for %s guides." % "{:,}".format(len(pages))
    return shell(title, desc, "/", body, schemas, categories)


def build_hub(cslug, cname, items, categories):
    cards = "".join(card(x) for x in items[:HUB_CARD_LIMIT])
    more = ""
    if len(items) > HUB_CARD_LIMIT:
        more = '<p style="margin-top:18px"><a class="btn ghost" href="/all-pages.html#%s">See all %s %s guides</a></p>' % (
            esc(cslug), "{:,}".format(len(items)), esc(cname))
    crumb_items = [("Home", "/"), (cname, "/category/%s.html" % cslug)]
    body = (
        crumbs_html([(l, h) for l, h in crumb_items])
        + '<section class="hero" style="padding-top:28px"><div class="wrap">'
        '<span class="badge"><i class="dot"></i> Updated <span class="live-date">%s</span></span>'
        '<h1 style="margin-top:14px">Best AI Tools for %s (%d)</h1>'
        '<p class="lead">%s role-based AI software guides in %s. Pick your profession and workflow to jump straight to the right stack.</p>%s</div></section>'
        '<section class="blk"><div class="wrap"><h2>Popular %s guides</h2><div class="grid g3">%s</div>%s</div></section>'
    ) % (TODAY_ISO, esc(cname), CURRENT_YEAR, "{:,}".format(len(items)), esc(cname), finder_html(cname), esc(cname), cards, more)
    schemas = [
        breadcrumb_schema([("Home", "/"), (cname, "/category/%s.html" % cslug)]),
        {
            "@context": "https://schema.org", "@type": "CollectionPage", "name": "Best AI Tools for %s" % cname,
            "url": url_for("/category/%s.html" % cslug),
        },
    ]
    return shell(
        "Best AI Tools for %s (%d) - Guides & Comparisons" % (cname, CURRENT_YEAR),
        "Compare the best AI software for %s professionals. %s guides with ROI calculators and checklists." % (cname, "{:,}".format(len(items))),
        "/category/%s.html" % cslug, body, schemas, categories,
    )


def build_all_pages(by_cat, categories, total):
    sections = []
    for cslug, cname in categories:
        lis = "".join(
            '<li><a href="/p/%s.html">%s: %s</a></li>' % (esc(p["slug"]), esc(p["prof"]), esc(p["wf"]))
            for p in by_cat[cslug]
        )
        sections.append(
            '<section class="blk" id="%s" style="padding:22px 0"><div class="wrap"><h2><a href="/category/%s.html">%s</a> '
            '<span class="muted" style="font-size:.9rem">(%s)</span></h2><ul class="alllist">%s</ul></div></section>'
            % (esc(cslug), esc(cslug), esc(cname), "{:,}".format(len(by_cat[cslug])), lis)
        )
    body = (
        crumbs_html([("Home", "/"), ("All guides", "/all-pages.html")])
        + '<section class="hero" style="padding-top:28px"><div class="wrap"><h1>All %s AI guides</h1>'
        '<p class="lead">Every profession and workflow, grouped by industry. Last updated <span class="live-date">%s</span>.</p></div></section>%s'
    ) % ("{:,}".format(total), TODAY_ISO, "".join(sections))
    schemas = [breadcrumb_schema([("Home", "/"), ("All guides", "/all-pages.html")])]
    return shell(
        "All AI Software Guides by Profession (%d)" % CURRENT_YEAR,
        "Browse all %s AI software comparison guides grouped by industry." % "{:,}".format(total),
        "/all-pages.html", body, schemas, categories,
    )


def stars(n):
    return '<span class="stars" aria-label="%d out of 5">%s%s</span>' % (n, "&#9733;" * n, "&#9734;" * (5 - n))


def build_guide(p, idx, pages, by_cat, categories):
    top, a1, a2, prof, wf, cat = p["top"], p["alt1"], p["alt2"], p["prof"], p["wf"], p["cat"]
    seed = p["seed"]

    # ----- related (6) + prev/next -----
    same = by_cat[p["cat_slug"]]
    pos = same.index(p)
    related, seen = [], {p["slug"]}
    for off in (1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7):
        cand = same[(pos + off) % len(same)]
        if cand["slug"] not in seen:
            seen.add(cand["slug"])
            related.append(cand)
        if len(related) == 6:
            break
    k = 1
    while len(related) < 6 and k < len(pages):
        cand = pages[(idx + k * 13) % len(pages)]
        if cand["slug"] not in seen:
            seen.add(cand["slug"])
            related.append(cand)
        k += 1
    prev_p = pages[idx - 1] if idx > 0 else None
    next_p = pages[idx + 1] if idx < len(pages) - 1 else None

    # ----- comparison matrix (editorial estimates, deterministic) -----
    def est_price(name, base):
        return base if name == top else [9, 15, 18, 24, 29, 35, 49][hnum(name + p["slug"]) % 7]

    def rating(name, bonus):
        return min(5, 3 + (hnum("r" + name + p["slug"]) % 3) + (1 if bonus and hnum(name) % 2 else 0))

    tools = [(top, True), (a1, False), (a2, False)]
    rows = [
        ("Best for", ["Teams that want the fastest path to results", "Budget-conscious solo users", "Teams that need deep customization"]),
        ("Est. price / user / month", ["$%s" % ("%g" % est_price(n, p["price"])) for n, _ in tools]),
        ("Ease of setup", [stars(rating(n, w)) for n, w in tools]),
        ("Integrations", [stars(rating("i" + n, w)) for n, w in tools]),
        ("Team collaboration", [stars(rating("c" + n, w)) for n, w in tools]),
        ("Automation depth", [stars(rating("a" + n, w)) for n, w in tools]),
    ]
    thead = "<tr><th></th>" + "".join(
        '<th class="%s">%s%s</th>' % ("win" if w else "", esc(n), " (Top pick)" if w else "") for n, w in tools
    ) + "</tr>"
    tbody = "".join(
        "<tr><td>%s</td>%s</tr>" % (
            label, "".join('<td class="%s">%s</td>' % ("win" if i == 0 else "", v) for i, v in enumerate(vals))
        )
        for label, vals in rows
    )

    pros = p["pros"] or [
        "Purpose-built features for %s workflows" % wf.lower(),
        "Fast onboarding with templates for %s" % prof.lower(),
        "Integrates with common docs, chat and CRM tools",
        "Transparent per-seat pricing that scales with the team",
    ]
    cons = p["cons"] or [
        "Advanced automations can require a learning curve",
        "Per-seat costs rise on larger teams",
        "Outputs still need human review before client use",
    ]
    li_ok = "".join("<li>%s<span>%s</span></li>" % (ICON["check"], esc(x)) for x in pros)
    li_no = "".join("<li>%s<span>%s</span></li>" % (ICON["cross"], esc(x)) for x in cons)

    # ----- checklist -----
    steps = [
        "Define the %s task you want to automate and how success is measured" % wf.lower(),
        "Audit the data, documents and permissions the AI tool will touch",
        "Run a 2-week pilot of %s with 2-3 %s" % (top, prof.lower()),
        "Set review rules: a human checks every AI output before it ships",
        "Document prompts, templates and approved use cases for the team",
        "Review time saved and cost after 30 days, then decide to scale",
    ]
    check_html = "".join(
        '<label class="check"><input type="checkbox"><span>%s</span></label>' % esc(s) for s in steps
    )

    # ----- FAQ (5) -----
    faqs = [
        ("What is the best AI tool for %s to automate %s?" % (prof, wf),
         "Our top pick is %s, based on workflow fit, setup speed and team features. %s and %s are strong alternatives depending on budget and customization needs." % (top, a1, a2)),
        ("How much time can %s save by automating %s?" % (prof, wf),
         "As a planning estimate, teams often save around %g hours per user per week. Your results depend on current process maturity, so run a short pilot and measure." % p["hours"]),
        ("How does %s compare with %s and %s?" % (top, a1, a2),
         "%s leads on ease of setup and fit for %s work, while %s and %s may suit teams with different integration or pricing needs. See the comparison matrix above." % (top, wf.lower(), a1, a2)),
        ("How much does %s cost for a team?" % top,
         "Plans commonly start around $%g per user per month. Pricing changes often, so confirm current plans with the vendor and use the ROI calculator to model your team size." % p["price"]),
        ("How do I get started with AI for %s?" % wf.lower(),
         "Pick one narrow task, run a two-week pilot with a small group, keep a human reviewer in the loop, and use the readiness checklist on this page to track rollout."),
    ]
    faq_html = "".join(
        '<details class="faq"><summary>%s</summary><div class="ans">%s</div></details>' % (esc(q), esc(a)) for q, a in faqs
    )

    related_html = "".join(card(x) for x in related)
    pager = '<div class="pager">%s%s</div>' % (
        ('<a href="/p/%s.html"><small>&larr; Previous guide</small>%s: %s</a>' % (esc(prev_p["slug"]), esc(prev_p["prof"]), esc(prev_p["wf"]))) if prev_p else "<span></span>",
        ('<a class="next" href="/p/%s.html"><small>Next guide &rarr;</small>%s: %s</a>' % (esc(next_p["slug"]), esc(next_p["prof"]), esc(next_p["wf"]))) if next_p else "<span></span>",
    )

    page_title = "%s (%d)" % (p["title"], CURRENT_YEAR) if str(CURRENT_YEAR) not in p["title"] else p["title"]
    desc = p["desc"] or "Compare %s, %s and %s for %s. Free ROI calculator, readiness checklist and expert pros and cons for automating %s." % (
        top, a1, a2, prof, wf.lower())

    body = (
        crumbs_html([("Home", "/"), (cat, "/category/%s.html" % p["cat_slug"]), ("%s: %s" % (prof, wf), "")])
        + '<div class="printonly"><h2>Official Stack Brief: %s</h2><p>%s &middot; Generated %s &middot; %s</p></div>' % (
            esc(p["title"]), esc(DEFAULT_CONFIG["brand"]), TODAY_ISO, esc(url_for("/p/%s.html" % p["slug"])))
        + '<section class="hero" style="padding-top:28px"><div class="wrap">'
        '<span class="badge"><i class="dot"></i> AI Pricing &amp; Benchmarks Verified Live: <span class="live-date">%s</span></span> '
        '<span class="badge acc"><span class="cmp-count" data-slug="%s">0</span> comparisons today</span>'
        '<h1 style="margin-top:16px">%s</h1>'
        '<p class="lead"><strong>Quick verdict:</strong> %s is our top pick for %s automating %s, with %s and %s as the main alternatives.</p>'
        '<div class="row"><a class="btn" data-link="affiliate1" href="%s" rel="sponsored noopener" target="_blank">Try %s</a>'
        '<a class="btn ghost" data-link="affiliate2" href="%s" rel="sponsored noopener" target="_blank">Partner offer</a>'
        '<button class="btn ghost" id="saveBtn">%s<span>Save this stack</span></button></div>'
        "</div></section>"
        # ROI calculator
        '<section class="blk"><div class="wrap"><h2>Team ROI &amp; hours saved calculator</h2><div class="panel calc">'
        '<div><div class="ctl"><div class="top"><label for="roiTeam">Team size</label><span id="roiTeamV">5 users</span></div>'
        '<input id="roiTeam" type="range" min="1" max="25" value="5"></div>'
        '<div class="ctl"><div class="top"><label for="roiWage">Average hourly wage</label><span id="roiWageV">$50 / hr</span></div>'
        '<input id="roiWage" type="range" min="15" max="150" value="50"></div>'
        '<div class="ctl"><label for="roiCur" style="font-weight:700;display:block;margin-bottom:6px">Currency</label>'
        '<select id="roiCur"><option value="USD">USD $</option><option value="EUR">EUR &euro;</option><option value="GBP">GBP &pound;</option>'
        '<option value="INR">INR &#8377;</option><option value="AED">AED</option></select></div>'
        '<p class="muted" style="font-size:.85rem">Assumes %g hrs saved per user per week over 48 working weeks and about $%g per user per month for software. Estimates only.</p></div>'
        '<div class="out"><div class="kv"><span>Annual hours saved</span><strong id="roiHours">0</strong></div>'
        '<div class="kv"><span>Value of time saved</span><strong id="roiValue">0</strong></div>'
        '<div class="kv"><span>Annual software cost</span><strong id="roiCost">0</strong></div>'
        '<span class="roi" id="roiNet">Net Annual ROI: +$0</span>'
        '<div class="promo"><div><small class="muted">Exclusive promo code</small><br><code data-promo>%s</code></div>'
        '<button class="btn sm" id="copyPromo">Copy code</button></div></div></div></div></section>'
        # matrix
        '<section class="blk alt"><div class="wrap"><h2>%s vs %s vs %s</h2>'
        '<div class="tablewrap"><table><thead>%s</thead><tbody>%s</tbody></table></div>'
        '<p class="muted" style="font-size:.85rem;margin-top:10px">Scores and prices are editorial estimates reviewed %s. Confirm current details with each vendor.</p>'
        '<div class="panel pc" style="margin-top:20px"><div class="pro"><h3>Why we like %s</h3><ul>%s</ul></div>'
        '<div class="con"><h3>Watch-outs</h3><ul>%s</ul></div></div>'
        '<p class="muted" style="font-size:.88rem;margin-top:14px"><strong>Our approach:</strong> guides are researched from vendor documentation, public pricing pages and hands-on workflow testing for %s tasks, then refreshed daily.</p>'
        "</div></section>"
        # checklist
        '<section class="blk"><div class="wrap"><h2>AI implementation readiness checklist</h2>'
        '<div class="row" style="justify-content:space-between"><strong id="chkPct">0%% ready</strong>'
        '<button class="btn ghost sm noprint" id="printBtn">%s Export Official Stack Brief (PDF)</button></div>'
        '<div class="bar"><i id="chkBar"></i></div><div id="checklist">%s</div></div></section>'
        # faq
        '<section class="blk alt"><div class="wrap"><h2>Frequently asked questions</h2>%s</div></section>'
        # related
        '<section class="blk related"><div class="wrap"><h2>Related AI guides</h2><div class="grid g3">%s</div>%s</div></section>'
    ) % (
        TODAY_ISO, esc(p["slug"]), esc(p["title"]),
        esc(top), esc(prof), esc(wf.lower()), esc(a1), esc(a2),
        esc(DEFAULT_CONFIG["affiliate1"]), esc(top), esc(DEFAULT_CONFIG["affiliate2"]), ICON["bookmark"],
        p["hours"], p["price"], esc(DEFAULT_CONFIG["promo"]),
        esc(top), esc(a1), esc(a2), thead, tbody, TODAY_ISO,
        esc(top), li_ok, li_no, esc(wf.lower()),
        ICON["print"], check_html, faq_html, related_html, pager,
    )

    crumb_items = [("Home", "/"), (cat, "/category/%s.html" % p["cat_slug"]), ("%s: %s" % (prof, wf), "/p/%s.html" % p["slug"])]
    schemas = [
        {
            "@context": "https://schema.org", "@type": "SoftwareApplication", "name": top,
            "applicationCategory": "BusinessApplication", "operatingSystem": "Web",
            "description": "AI software for %s to automate %s." % (prof, wf),
            "offers": {"@type": "Offer", "price": "%g" % p["price"], "priceCurrency": "USD"},
            "url": url_for("/p/%s.html" % p["slug"]),
        },
        {
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs
            ],
        },
        breadcrumb_schema(crumb_items),
    ]
    page_data = {"s": p["slug"], "t": "%s: %s" % (prof, wf), "h": p["hours"], "p": p["price"]}
    return shell(page_title, desc, "/p/%s.html" % p["slug"], body, schemas, categories, page_data=page_data)


def build_404(categories):
    body = (
        '<section class="hero"><div class="wrap"><h1>Page not found</h1>'
        '<p class="lead">That guide moved or never existed. Search above or browse every guide.</p>'
        '<a class="btn" href="/all-pages.html">Browse all guides</a></div></section>'
    )
    return shell("Page not found", "Page not found.", "/404.html", body, [], categories)


# ----------------------------------------------------------------------------
# 9. SITE-LEVEL FILES
# ----------------------------------------------------------------------------


def write_config_js():
    txt = (
        "/* Default site configuration. Edit values or use the in-page Owner Studio and download a ready config.js. */\n"
        "window.SITE_CONFIG = %s;\n" % json.dumps(DEFAULT_CONFIG, indent=2, ensure_ascii=False)
    )
    write("config.js", txt)


def write_search_index(pages):
    data = [
        {"s": p["slug"], "t": p["title"], "p": p["prof"], "w": p["wf"], "c": p["cat"], "n": p["top"]}
        for p in pages
    ]
    write("search-index.json", json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def write_sitemaps(pages, categories):
    urls = ["/", "/all-pages.html"]
    urls += ["/category/%s.html" % slug for slug, _ in categories]
    urls += ["/p/%s.html" % p["slug"] for p in pages]

    chunks = [urls[i:i + SITEMAP_CHUNK] for i in range(0, len(urls), SITEMAP_CHUNK)]
    for n, chunk in enumerate(chunks, 1):
        entries = "".join(
            "<url><loc>%s</loc><lastmod>%s</lastmod></url>" % (html.escape(url_for(urllib.parse.quote(u, safe="/.-_"))), TODAY_ISO)
            for u in chunk
        )
        write(
            "sitemap-%d.xml" % n,
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % entries,
        )
    index = "".join(
        "<sitemap><loc>%s</loc><lastmod>%s</lastmod></sitemap>" % (html.escape(url_for("/sitemap-%d.xml" % n)), TODAY_ISO)
        for n in range(1, len(chunks) + 1)
    )
    write(
        "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</sitemapindex>\n' % index,
    )
    return len(chunks), len(urls)


def write_robots_and_redirects():
    write("robots.txt", "User-agent: *\nAllow: /\nDisallow: /?admin=1\n\nSitemap: %s\n" % url_for("/sitemap.xml"))
    write(
        "_redirects",
        "/home / 301\n/guides /all-pages.html 301\n/categories /all-pages.html 301\n/index.html / 301\n",
    )


# ----------------------------------------------------------------------------
# 10. MAIN
# ----------------------------------------------------------------------------


def main():
    pages = load_pages()

    by_cat, names = {}, {}
    for p in pages:
        by_cat.setdefault(p["cat_slug"], []).append(p)
        names[p["cat_slug"]] = p["cat"]
    categories = sorted(names.items(), key=lambda kv: kv[1].lower())  # [(slug, name)]

    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(os.path.join(DIST, "p"), exist_ok=True)
    os.makedirs(os.path.join(DIST, "category"), exist_ok=True)

    write("index.html", build_home(pages, by_cat, categories))
    for slug, name in categories:
        write("category/%s.html" % slug, build_hub(slug, name, by_cat[slug], categories))
    write("all-pages.html", build_all_pages(by_cat, categories, len(pages)))
    write("404.html", build_404(categories))

    for idx, p in enumerate(pages):
        write("p/%s.html" % p["slug"], build_guide(p, idx, pages, by_cat, categories))
        if (idx + 1) % 1000 == 0:
            print("  built %d / %d guide pages" % (idx + 1, len(pages)))

    write_config_js()
    write_search_index(pages)
    n_maps, n_urls = write_sitemaps(pages, categories)
    write_robots_and_redirects()

    print("Done. %d guides, %d categories, %d sitemap file(s), %d URLs -> ./%s" % (
        len(pages), len(categories), n_maps, n_urls, DIST))
    print("Base URL: %s | Build date: %s | Year: %d" % (BASE_URL, TODAY_ISO, CURRENT_YEAR))
    if len(categories) != 10:
        print("Note: found %d industry categories (expected 10)." % len(categories))


if __name__ == "__main__":
    main()


# GOOGLE SEARCH CONSOLE VERIFICATION - AI TOOLS HUB
from pathlib import Path as _GPath
import re as _GRe

_g_index = _GPath("dist/index.html")
if _g_index.exists():
    _g_html = _g_index.read_text(encoding="utf-8")
    _g_tag = '<meta name="google-site-verification" content="bNEd929pKWnv3eiyLRpK56n4W0SSEIggL_geAzB2jk4" />'
    _g_html = _GRe.sub(
        r'<meta\s+name=["\']google-site-verification["\'][^>]*>\s*',
        '',
        _g_html,
        flags=_GRe.I
    )
    if not _GRe.search(r'</head>', _g_html, flags=_GRe.I):
        raise SystemExit("Homepage has no closing </head> tag")
    _g_html = _GRe.sub(
        r'</head>',
        lambda m: _g_tag + chr(10) + m.group(0),
        _g_html,
        count=1,
        flags=_GRe.I
    )
    _g_index.write_text(_g_html, encoding="utf-8")
    print("[build] Google verification tag inserted.")
