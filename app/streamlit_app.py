"""Retrospect: replay a week of recommendation logs to judge a system before it ships.

Runs from app/retrospect.json alone (written by python -m src.export_app).
Run: streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
DATA = json.loads((HERE / "retrospect.json").read_text(encoding="utf-8"))
REPOSITORY = "https://github.com/Codeatlight/Retrospect"
NAMES = {"all": "All", "men": "Men's", "women": "Women's"}
PAGES = [("home", "Home"), ("try", "Try it"), ("replay", "Replay"), ("ab", "A/B test"), ("groups", "Who it helps"), ("system", "New system"), ("data", "The data")]

STYLE = """
<style>
/* Hallmark v2.0.0 · shape: app screen · theme: night boutique (custom, by request) ·
   signature: the shop's tape rewound, then the rail you restock and replay */
/* critique: a shop after closing, on tape: plum-black ground, one tape red for replayed estimates, amber for the
   on-screen display, serif heads like a fashion label; mono only where the tape speaks (figures, timestamps) */
@import url("https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500&family=Instrument+Serif&display=swap");
:root {
  --paper: #131016; --cotton: #1c1820; --raised: #26212b; --rule: #342e3a; --control: #4d4556; --hush: #221d27;
  --ink: #f1eef3; --muted: #b3aab8; --quiet: #7f7689; --signal: #ff5a52; --signal-tint: #3b1d22; --amber: #f2b544;
  --garment: #2b2531; --night: #0c0a0e; --band: #f1eef31f; --scan: #00000059;
  --yes-bg: #12361f; --yes: #8ff0b0; --no-bg: #3d1a1d; --no: #ffb3ad; --wait-bg: #2a2430; --wait: #d9d0dd; --pick: #2a1a1f;
  --focus: #f2b544;
  --font: "Geist", ui-sans-serif, system-ui, sans-serif; --display: "Instrument Serif", Georgia, serif;
  --fig: "Geist Mono", ui-monospace, monospace;
  --edge: 1px solid var(--rule);
}
html, body {overflow-x: clip}
.stApp {background: var(--paper); color: var(--ink)}
.stApp, .stApp p, .stApp li, .stApp label, .stApp button, .stApp td, .stApp th {font-family: var(--font)}
[data-testid="stHeader"] {background: transparent}
[data-testid="stMainBlockContainer"] {max-width: 1180px; padding-top: 1.6rem; position: relative; z-index: 1}
h1 {font-family: var(--display) !important; font-size: 52px !important; font-weight: 400 !important; letter-spacing: -0.01em;
    line-height: 1.02 !important; margin: 4px 0 10px !important; padding: 0 !important; color: var(--ink) !important;
    overflow-wrap: break-word; min-width: 0}
h2 {font-family: var(--display) !important; font-size: 30px !important; font-weight: 400 !important; margin: 36px 0 6px !important;
    padding: 0 !important; color: var(--ink) !important}
h3 {font-family: var(--font) !important; font-size: 16px !important; font-weight: 600 !important; margin: 0 0 4px !important; padding: 0 !important; color: var(--ink) !important}
.lede {font-size: 18px; color: var(--ink); max-width: 60ch; margin: 0 0 8px}
.finding {font-size: 15px; color: var(--muted); max-width: 70ch; margin: 0 0 18px}
.finding b {color: var(--ink); font-weight: 500}
.wordmark {font-family: var(--display); font-size: 26px; color: var(--ink); line-height: 40px; display: flex; align-items: center; gap: 10px}
.wordmark i {width: 10px; height: 10px; border-radius: 50%; background: var(--signal); animation: blink 1.2s steps(2, start) infinite}
@keyframes blink {to {visibility: hidden}}
.stButton button {font-weight: 500; border-radius: 8px; min-height: 38px; border: 1px solid transparent; transition: transform 120ms, background-color 120ms, color 120ms}
.stButton button[kind="secondary"] {background: transparent; color: var(--muted); box-shadow: none}
.stButton button[kind="secondary"]:hover {color: var(--ink); background: var(--raised)}
.stButton button[kind="primary"] {background: var(--cotton); color: var(--ink); border-color: var(--control)}
.stButton button:active {transform: translateY(1px)}
.st-key-cta button, .st-key-cta button:hover {background: var(--signal) !important; color: var(--night) !important; border-color: var(--signal) !important; min-height: 46px; padding: 0 22px; font-weight: 600}
.st-key-cta button:hover {transform: translateY(-1px)}
.stButton button:focus-visible, .stApp a:focus-visible {outline: 2px solid var(--focus); outline-offset: 2px}
.stats {display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin: 4px 0 16px}
.stat {background: var(--cotton); border-radius: 8px; border: var(--edge); padding: 16px 18px; transition: border-color 160ms, transform 160ms}
.stat:hover, .panel:hover {border-color: var(--control)}
.stat .k {font-size: 13px; color: var(--muted)}
.stat .v {font-family: var(--fig); font-variant-numeric: tabular-nums; font-size: 28px; line-height: 1.15; margin-top: 4px; color: var(--ink)}
.stat .s {font-size: 13px; color: var(--muted); margin-top: 2px}
.panel {background: var(--cotton); border-radius: 8px; border: var(--edge); padding: 18px 20px; margin-bottom: 12px; transition: border-color 160ms}
.panel p {margin: 0 0 8px}
table.ledger {width: 100%; border-collapse: collapse; font-size: 14px}
table.ledger th {text-align: left; font-weight: 500; color: var(--muted); padding: 8px 10px; border-bottom: 1px solid var(--rule)}
table.ledger td {padding: 9px 10px; border-bottom: 1px solid var(--hush); color: var(--ink)}
table.ledger td.n, table.ledger th.n {text-align: right}
table.ledger td.n {font-family: var(--fig); font-variant-numeric: tabular-nums}
table.ledger tr.pick td {background: var(--pick)}
.pill {display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12.5px; font-weight: 500; white-space: nowrap}
.pill.yes {background: var(--yes-bg); color: var(--yes)} .pill.no {background: var(--no-bg); color: var(--no)} .pill.wait {background: var(--wait-bg); color: var(--wait)}
.foot {font-size: 13px; color: var(--muted); margin-top: 40px; padding-top: 14px; border-top: 1px solid var(--rule)}
.foot a, .stApp a {color: var(--ink); text-decoration-color: var(--signal); text-underline-offset: 3px}

/* home */
.home-hero {display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: 40px; align-items: center; margin: 24px 0 8px}
.home-hero h1 {font-size: 76px !important; line-height: 0.98 !important}
.monitor {background: var(--night); border: 1px solid var(--control); border-radius: 14px; padding: 22px 24px; position: relative; overflow: hidden}
.monitor::after {content: ""; position: absolute; inset: 0; pointer-events: none;
  background: repeating-linear-gradient(0deg, var(--scan) 0 1px, transparent 1px 3px)}
.monitor .osd {display: flex; justify-content: space-between; font-family: var(--fig); font-size: 13px; color: var(--amber); margin-bottom: 18px}
.monitor .osd span:first-child {display: flex; align-items: center; gap: 8px}
.tri {display: inline-block; width: 0; height: 0; border-top: 6px solid transparent; border-bottom: 6px solid transparent; border-left: 10px solid currentColor}
.monitor .line {display: grid; grid-template-columns: 1fr auto; align-items: baseline; gap: 12px; padding: 10px 0; border-top: 1px solid var(--hush)}
.monitor .line span {color: var(--muted); font-size: 14px}
.monitor .line b {font-family: var(--fig); font-weight: 500; font-size: 26px; color: var(--ink)}
.monitor .line.hot b {color: var(--signal); font-size: 34px}
.steps {display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px}
.step {background: var(--cotton); border: var(--edge); border-radius: 8px; padding: 18px 20px; transition: border-color 160ms, transform 160ms}
.step:hover {border-color: var(--control); transform: translateY(-2px)}
.step .n {font-family: var(--fig); color: var(--amber); font-size: 13px; margin-bottom: 8px}
.step p {color: var(--muted); margin: 0; font-size: 14.5px}
[class*="st-key-find-"] {background: var(--cotton); border: var(--edge); border-radius: 8px; padding: 18px 20px 14px; transition: border-color 160ms, transform 160ms}
[class*="st-key-find-"]:hover {border-color: var(--control); transform: translateY(-2px)}
.find-v {font-family: var(--fig); font-size: 30px; color: var(--signal); line-height: 1.1; margin: 0}
.find-k {color: var(--muted); font-size: 14px; margin: 4px 0 0}

.plain {display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); gap: 32px; align-items: start}
.plain-text p {font-size: 16.5px; color: var(--muted); margin: 0 0 14px; max-width: 62ch}
.plain-text b {color: var(--ink); font-weight: 500}
.cast {display: flex; flex-direction: column; gap: 12px}
.role {background: var(--cotton); border: var(--edge); border-left: 3px solid var(--control); border-radius: 8px; padding: 14px 18px}
.role:nth-child(3) {border-left-color: var(--signal)}
.role p {color: var(--muted); margin: 0; font-size: 14.5px}
.steps.four {grid-template-columns: repeat(4, minmax(0, 1fr))}
.st-key-ctas {gap: 12px}
.st-key-cta-2 button {min-height: 46px; padding: 0 22px; border-color: var(--control) !important; color: var(--ink) !important}

/* the shop after closing: a rail of garments in the margins, swaying */
.scene {position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden}
.scene .rail {position: absolute; top: 58px; height: 4px; border-radius: 2px; background: var(--garment); width: 150px}
.scene .rail.l {left: 0} .scene .rail.r {right: 0}
.scene i {position: absolute; top: 62px; width: 74px; height: 112px; background: var(--garment); transform-origin: 50% -6px;
  -webkit-mask: var(--shape) center / contain no-repeat; mask: var(--shape) center / contain no-repeat; animation: sway 6s ease-in-out infinite alternate}
.scene i.tee {--shape: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 150'%3E%3Cpath d='M48 0h4v10h-4zM50 10L8 30h84zM22 36l14-6q14 10 28 0l14 6 18 26-14 8-6-8v74H24V62l-6 8-14-8z'/%3E%3C/svg%3E")}
.scene i.dress {--shape: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 150'%3E%3Cpath d='M48 0h4v10h-4zM50 10L8 30h84zM36 32h28l-3 32 31 84H8l31-84z'/%3E%3C/svg%3E")}
.scene i.coat {--shape: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 150'%3E%3Cpath d='M48 0h4v10h-4zM50 10L8 30h84zM26 34l16-4 8 12 8-12 16 4 22 86-12 4-10-46v72H26V78l-10 46-12-4z'/%3E%3C/svg%3E")}
.scene i:nth-of-type(1) {left: 14px} .scene i:nth-of-type(2) {left: 70px; animation-delay: -2s; animation-duration: 7s}
.scene i:nth-of-type(3) {right: 70px; animation-delay: -1s} .scene i:nth-of-type(4) {right: 14px; animation-delay: -3s; animation-duration: 8s}
@keyframes sway {from {transform: rotate(-3deg)} to {transform: rotate(3deg)}}

/* opening each page: the tape rewinds through the week, then plays */
.rewind {position: fixed; inset: 0; z-index: 9999; pointer-events: none; background: var(--night);
  display: grid; place-items: center; animation: eject 0.32s 1.05s cubic-bezier(.7, 0, .3, 1) both}
.rewind::before {content: ""; position: absolute; inset: 0; background: repeating-linear-gradient(0deg, var(--scan) 0 1px, transparent 1px 3px)}
.rewind .bands {position: absolute; left: 0; right: 0; top: 0; height: 28%;
  background: linear-gradient(180deg, transparent, var(--band) 30%, transparent 45%, var(--band) 70%, transparent); animation: track 0.35s linear 3}
.rewind .osd {position: absolute; top: 28px; left: 32px; display: flex; align-items: center; gap: 10px; font-family: var(--fig); font-size: 16px; color: var(--amber)}
.rewind .osd .back {display: inline-flex}
.rewind .osd .back i {display: inline-block; width: 0; height: 0; border-top: 8px solid transparent; border-bottom: 8px solid transparent; border-right: 12px solid currentColor}
.rewind .mode {animation: fade 0.1s 0.86s both reverse}
.rewind .playing {position: absolute; top: 28px; left: 32px; display: flex; align-items: center; gap: 10px; font-family: var(--fig); font-size: 16px; color: var(--amber); animation: fade 0.1s 0.86s both}
.rewind .clock {font-family: var(--fig); font-size: 54px; color: var(--ink); height: 66px; overflow: hidden; text-align: center}
.rewind .clock div {display: flex; flex-direction: column; animation: spin 0.84s steps(6) both}
.rewind .clock b {display: block; height: 66px; line-height: 66px; font-weight: 400}
.rewind .clock small {display: block; font-size: 14px; color: var(--muted); margin-top: 8px}
@keyframes track {from {transform: translateY(-30%)} to {transform: translateY(360%)}}
@keyframes spin {from {transform: translateY(0)} to {transform: translateY(-396px)}}
@keyframes fade {from {opacity: 0} to {opacity: 1}}
@keyframes eject {to {transform: translateY(-102%); visibility: hidden}}
@media (max-width: 1440px) {.scene i, .scene .rail {opacity: 0.6}}
@media (max-width: 1320px) {.scene {display: none}}
@media (max-width: 900px) {.home-hero, .plain {grid-template-columns: minmax(0, 1fr)} .home-hero h1 {font-size: 52px !important}
  .steps, .steps.four {grid-template-columns: minmax(0, 1fr)}}
@media (max-width: 760px) {.stats {grid-template-columns: minmax(0, 1fr)} h1 {font-size: 38px !important}}
@media (prefers-reduced-motion: reduce) {.rewind {display: none} .scene i, .wordmark i {animation: none}
  .stButton button, .stat, .panel, .step, [class*="st-key-find-"] {transition: none}}
</style>
"""


# ---- helpers -----------------------------------------------------------------------------

def pct(v, d=1, sign=False):
    return f"{v * 100:+.{d}f}%" if sign else f"{v * 100:.{d}f}%"


def stats(cards):
    cells = "".join(f"<div class='stat'><div class='k'>{k}</div><div class='v'>{v}</div><div class='s'>{s}</div></div>"
                    for k, v, s in cards)
    return f"<div class='stats'>{cells}</div>"


def header(title, lede, finding):
    st.html(f"<h1>{title}</h1><p class='lede'>{lede}</p><p class='finding'>{finding}</p>")


def intervals(rows, lo_key, hi_key, mid_key, label_key, width=760, zero=0.0, ref=None, ref_label=""):
    """Dot-and-interval chart: one row per item, a real percent scale, tape red on the estimate only."""
    lo = min(min(r[lo_key] for r in rows), zero)
    hi = max(max(r[hi_key] for r in rows), zero)
    pad = (hi - lo) * 0.08
    lo, hi = lo - pad, hi + pad
    L, R, row_h, top = 230, 20, 34, 26
    H = top + row_h * len(rows) + 24
    x = lambda v: L + (width - L - R) * (v - lo) / (hi - lo)
    g = []
    step = 0.1 if hi - lo <= 1.2 else 0.25
    t = round(lo / step) * step
    while t <= hi:
        g.append(f"<line x1='{x(t):.1f}' x2='{x(t):.1f}' y1='{top - 6}' y2='{H - 22}' stroke='#342e3a'/>"
                 f"<text x='{x(t):.1f}' y='{H - 6}' text-anchor='middle' font-size='12' fill='#b3aab8'>{'0' if abs(t) < 1e-9 else format(t * 100, '+.0f')}%</text>")
        t += step
    g.append(f"<line x1='{x(zero):.1f}' x2='{x(zero):.1f}' y1='{top - 6}' y2='{H - 22}' stroke='#f1eef3' stroke-width='1.2'/>")
    if ref is not None:
        g.append(f"<line x1='{x(ref):.1f}' x2='{x(ref):.1f}' y1='{top - 6}' y2='{H - 22}' stroke='#7f7689' stroke-dasharray='4 4'/>"
                 f"<text x='{x(ref) + 4:.1f}' y='{top - 10}' font-size='12' fill='#b3aab8'>{ref_label}</text>")
    for i, r in enumerate(rows):
        y = top + row_h * i + row_h / 2
        g.append(f"<text x='0' y='{y + 4:.1f}' font-size='13.5' fill='#f1eef3'>{r[label_key]}</text>"
                 f"<line x1='{x(r[lo_key]):.1f}' x2='{x(r[hi_key]):.1f}' y1='{y:.1f}' y2='{y:.1f}' stroke='#ff5a52' stroke-width='3' stroke-linecap='round' opacity='0.45'/>"
                 f"<circle cx='{x(r[mid_key]):.1f}' cy='{y:.1f}' r='5.5' fill='#ff5a52'/>"
                 f"<text x='{width - R:.1f}' y='{y + 4:.1f}' text-anchor='end' font-size='12.5' fill='#b3aab8' font-family='Geist Mono, monospace'>{r[mid_key] * 100:+.0f}%</text>")
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {width} {H}' font-family='Geist, Segoe UI, sans-serif'>"
           f"{''.join(g)}</svg>")
    alt = "; ".join(f"{r[label_key]}: {r[mid_key] * 100:+.0f}% (95% range {r[lo_key] * 100:+.0f}% to {r[hi_key] * 100:+.0f}%)" for r in rows)
    # Streamlit's HTML sanitiser removes inline SVG, so the chart travels as an image; its alt text carries every value.
    return (f"<div class='panel'><img alt='{alt}' style='width:100%;display:block' "
            f"src='data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}'></div>")


def ledger(rows, cols, pick=None):
    head = "".join(f"<th class='{'n' if num else ''}'>{label}</th>" for label, _, num in cols)
    body = ""
    for r in rows:
        cls = " class='pick'" if pick and pick(r) else ""
        body += f"<tr{cls}>" + "".join(f"<td class='{'n' if num else ''}'>{fn(r)}</td>" for _, fn, num in cols) + "</tr>"
    return f"<div class='panel' style='overflow-x:auto'><table class='ledger'><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def decision_pill(text):
    if not text or text != text:
        return ""
    kind = "yes" if text.startswith("yes") else "no" if text.startswith("no") else "wait"
    return f"<span class='pill {kind}'>{text}</span>"


def go_to(page):
    st.session_state["page"] = page


def nav(page):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html("<div class='wordmark'><i aria-hidden='true'></i>Retrospect</div>")
        st.space("stretch")
        for key, label in PAGES:
            st.button(label, key=f"nav-{key}", on_click=go_to, args=(key,),
                      type="primary" if page == key else "secondary")


DATES = ["30 Nov", "29 Nov", "28 Nov", "27 Nov", "26 Nov", "25 Nov", "24 Nov"]


def scene():
    """The shop after closing: a short rail of garments in each margin."""
    st.html("<div class='scene' aria-hidden='true'><div class='rail l'></div><div class='rail r'></div>"
            "<i class='tee'></i><i class='dress'></i><i class='coat'></i><i class='tee'></i></div>")


def rewind(page):
    """The first time a page opens, the tape rewinds through the week and plays; not on every click inside it."""
    if st.session_state.get("shown_page") == page:
        return
    st.session_state["shown_page"] = page
    st.session_state["visits"] = st.session_state.get("visits", 0) + 1
    dates = "".join(f"<b>{d}</b>" for d in DATES)
    # The visit number changes the markup, so Streamlit plays the animation again instead of keeping the finished one
    st.html(f"<div class='rewind' data-visit='{st.session_state['visits']}' aria-hidden='true'><div class='bands'></div>"
            "<div class='osd mode'><span class='back'><i></i><i></i></span>Rewind</div>"
            "<div class='playing'><span class='tri'></span>Play</div>"
            f"<div class='clock'><div>{dates}</div><small>2019, ZOZOTOWN</small></div></div>")


def footer():
    st.html(f"<div class='foot'>Data: the <a href='https://research.zozo.com/data.html' target='_blank' rel='noopener'>Open Bandit Dataset</a> "
            "by ZOZO, Inc., licensed CC BY 4.0, from Saito, Aihara, Matsutani and Narita (NeurIPS 2021). "
            f"A portfolio project, not affiliated with ZOZO. <a href='{REPOSITORY}' target='_blank' rel='noopener'>Code on GitHub</a></div>")


def mean_error(table, est):
    rows = [r for r in table if r["estimator"] == est]
    return sum(abs(r["error"]) for r in rows) / len(rows)


# ---- pages ---------------------------------------------------------------------------------

def page_home():
    fin = DATA.get("final_test") or DATA["ope_dev"]
    dr_dev = mean_error(DATA["ope_dev"], "Doubly robust")
    dr_fin = mean_error(fin, "Doubly robust")
    naive = mean_error(fin, "Naive (Random's own rate)")
    st.html(f"""
    <section class="home-hero">
      <div>
        <h1>What if last week went differently?</h1>
        <p class="lede">Judge a new recommender from last week’s logs, before customers see it.</p>
      </div>
      <div class="monitor" role="img" aria-label="Replay error {pct(dr_dev)} on development days and {pct(dr_fin)} on the final test, against {pct(naive, 0)} for assuming nothing changes">
        <div class="osd"><span><span class="tri"></span>Play</span><span>24 to 30 Nov 2019</span></div>
        <div class="line hot"><span>Replay error, days 1 to 4</span><b>{pct(dr_dev)}</b></div>
        <div class="line"><span>Replay error, final days, scored once</span><b>{pct(dr_fin)}</b></div>
        <div class="line"><span>Error if you assume nothing changes</span><b>{pct(naive, 0)}</b></div>
      </div>
    </section>""")
    with st.container(horizontal=True, key="ctas"):
        st.button("Try it yourself", key="cta", on_click=go_to, args=("try",))
        st.button("Rewind the week", key="cta-2", on_click=go_to, args=("replay",))
    st.html("""
    <h2>In plain words</h2>
    <div class="plain">
      <div class="plain-text">
        <p>Online shops use <b>recommenders</b>: the systems that pick which items you see. When a team builds a new one,
          the usual test is to show it to real customers for a few weeks and count clicks. That is slow, and a bad
          recommender costs real sales while it runs.</p>
        <p>Retrospect asks a faster question: <b>if the new recommender had been in charge last week, how many clicks would
          it have got?</b> It answers from last week’s logs alone, so no customer ever sees a bad version.</p>
        <p>The data comes from ZOZOTOWN, a Japanese fashion shop that ran two recommenders side by side for a week in 2019.
          Because both really ran, every answer here can be checked against what actually happened.</p>
      </div>
      <div class="cast">
        <div class="role"><h3>Random</h3><p>Picked items at random for 1 in 10 visitors. Fair to every item, so its logs are
          the evidence.</p></div>
        <div class="role"><h3>BTS</h3><p>A learning recommender, on the other 9 in 10. It really ran, so its real click rate is
          the answer key.</p></div>
        <div class="role"><h3>A new idea</h3><p>Any recommender you want to judge. Retrospect replays it on Random’s logs
          before anyone sees it.</p></div>
      </div>
    </div>""")
    st.html("<h2>Why it matters</h2><p class='finding'>Recommenders decide much of what a shop sells. A replay that can be trusted "
            "lets a team throw out weak ideas in minutes instead of weeks, and only spend real customers on the ideas that "
            "might win. The catch is trust, so every result here comes with an honest range and a check against the truth.</p>")
    st.html("<h2>Who could use it</h2><div class='steps four'>"
            "<div class='step'><h3>Product teams</h3><p>Decide which recommender earns a live test.</p></div>"
            "<div class='step'><h3>Data scientists</h3><p>See how replay estimators behave when the truth is known.</p></div>"
            "<div class='step'><h3>Merchandisers</h3><p>See which kinds of shoppers a recommender helps or hurts.</p></div>"
            "<div class='step'><h3>Experiment owners</h3><p>See why checking an A/B test early gives false wins.</p></div>"
            "</div>")
    st.html("<h2>How the replay works</h2>")
    st.html("<div class='steps'>"
            "<div class='step'><div class='n'>1</div><h3>Random shows what is good</h3><p>Random picked items at random, so its logs "
            "give every item a fair click rate.</p></div>"
            "<div class='step'><div class='n'>2</div><h3>The new system shows its habits</h3><p>How often it would show each item, "
            "in each slot and hour. Its choices only, never its clicks.</p></div>"
            "<div class='step'><div class='n'>3</div><h3>Combine, then check</h3><p>Weight each click by those habits and add them up. "
            "BTS really ran, so the answer can be checked.</p></div></div>")
    st.html("<h2>What the week showed</h2>")
    lift = {r["campaign"]: r["lift"] for r in DATA["ab_lift"]}
    worst = min(DATA["segments"], key=lambda r: r["lift"])
    finds = [("ab", pct(lift["all"], 0, True), "more clicks for BTS than Random, all campaign"),
             ("groups", pct(worst["lift"], 0, True), f"clicks for one group of users ({pct(worst['traffic_share'], 0)} of traffic)"),
             ("system", "Not yet", "for both new systems: the ranges cross zero"),
             ("data", "1 bug", "users encoded differently in each arm, found and fixed")]
    cols = st.columns(4)
    for col, (key, value, text) in zip(cols, finds):
        with col, st.container(key=f"find-{key}"):
            st.html(f"<p class='find-v'>{value}</p><p class='find-k'>{text}</p>")
            st.button(dict(PAGES)[key], key=f"go-{key}", on_click=go_to, args=(key,))


def page_try():
    header("Build your own salesperson",
           "Every hanger is a real item from the shop. Choose how often your recommender shows each one, and Random’s logs "
           "replay how many clicks it would have got.",
           "Start with <b>Copies BTS</b>: the replay lands within a few percent of what BTS really got, using Random’s logs alone. "
           "Then push your own picks and watch the range widen as fewer logged rows look like your choices.")
    shop = (HERE / "shop.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(DATA["shop"]))
    st.iframe(shop, alt="Build your own salesperson: choose how often each item is shown and see the replayed click rate")
    st.html("<h2>What this simple version leaves out</h2><p class='finding'>This toy treats the whole week as one block. The real "
            "replay on the next page also accounts for which of the three slots an item sat in, how BTS changed hour by hour, "
            "and adds a click model to fill gaps (doubly robust). That is how it gets to 1% on the development days.</p>")


def page_replay():
    dev = DATA["ope_dev"]
    fin = DATA.get("final_test")
    dr_dev, naive_dev = mean_error(dev, "Doubly robust"), mean_error(dev, "Naive (Random's own rate)")
    if fin:
        dr_fin, naive_fin = mean_error(fin, "Doubly robust"), mean_error(fin, "Naive (Random's own rate)")
        covered = sum(r["covers_truth"] for r in fin if r["estimator"] == "Doubly robust")
        finding = (f"Assuming nothing changes misses BTS’s click rate by {pct(naive_fin, 0)}. Replaying Random’s logs cut that to "
                   f"<b>{pct(dr_dev)}</b> on the development days and <b>{pct(dr_fin)}</b> on the final test, scored once, "
                   f"where doubly robust’s range still held the real rate in {covered} of 3 campaigns.")
    else:
        finding = (f"From Random’s logs alone, doubly robust estimated BTS’s click rate within <b>{pct(dr_dev)}</b> on average. "
                   f"Assuming nothing changes would have been off by {pct(naive_dev)}.")
    header("Rewind last week",
           "If the other recommender had been in charge last week, how many clicks would it have got? "
           "Retrospect answers from old logs, then checks against what really happened.",
           finding)
    cards = [("Doubly robust error, development days", pct(dr_dev), "average over 3 campaigns, days 1-4"),
             ("Doubly robust error, final test", pct(dr_fin) if fin else "after day 7", "days 5-7, scored once" if fin else "runs once, at the end"),
             ("Logs replayed", f"{DATA['total_rows'] / 1e6:.1f}M", "impressions over 7 days, 3 campaigns")]
    tape = (HERE / "tape.html").read_text(encoding="utf-8").replace(
        "__DATA__", json.dumps({"campaigns": DATA["campaigns"], "replay": DATA["replay"]}))
    st.iframe(tape, alt="Replay tape: scrub through the hours and compare the replayed estimate with BTS’s real click rate")
    st.html(stats(cards))
    st.html("<h2>How the replay works</h2>")
    st.html("<div class='panel'><p>ZOZOTOWN, a Japanese fashion shop, ran two recommenders side by side for a week in 2019: "
            "<b>Random</b>, which picked items at random, on 10% of traffic, and <b>BTS</b> (Bernoulli Thompson Sampling), "
            "which learned which items get clicked, on 90%.</p>"
            "<p>Random’s logs only show clicks on items Random chose. To estimate BTS, every logged click is reweighted by how much "
            "more often BTS would have shown that item: an item BTS showed 8 times as often counts 8 times. That is IPS. "
            "Doubly robust adds a click model and uses the weights only to correct the model’s mistakes.</p>"
            "<p>Because BTS really ran, its true click rate is known, so every estimate can be checked. Most projects never get to check.</p></div>")
    if fin:
        dm_miss = sum(not r["covers_truth"] for r in fin if r["estimator"] in ("Direct method", "Switch-DR"))
        dm_err = (mean_error(fin, "Direct method") + mean_error(fin, "Switch-DR")) / 2
        st.html("<h2>Final test: days 5 to 7, scored once</h2>"
                f"<p class='finding'>Three new days were harder. The weighted estimators aimed high in the All and Women’s campaigns, "
                f"but their ranges stayed wide enough to hold the truth. Leaning on the click model came closer on average ({pct(dm_err)}), "
                f"yet its narrow ranges missed the real rate {dm_miss} times out of 6. <b>A wide, honest range beats a narrow, wrong one</b> "
                "when the decision is whether to ship.</p>")
        rows = [r for r in fin]
        st.html(ledger(rows, [
            ("Campaign", lambda r: NAMES[r["campaign"]], False),
            ("Estimator", lambda r: r["estimator"], False),
            ("Estimate", lambda r: pct(r["estimate"], 3), True),
            ("BTS for real", lambda r: pct(r["truth"], 3), True),
            ("Off by", lambda r: pct(r["error"], 1, True), True),
            ("Range covers truth", lambda r: "yes" if r["covers_truth"] else "no", False),
        ], pick=lambda r: r["estimator"] == "Doubly robust"))


def page_ab():
    lift = DATA["ab_lift"]
    header("The A/B test, done properly",
           "Before replaying anything: did BTS really beat Random? Random assignment makes this a clean causal test.",
           f"BTS got <b>{pct(min(r['lift'] for r in lift), 0)} to {pct(max(r['lift'] for r in lift), 0)} more clicks</b> in every campaign. "
           "Treating every impression as independent makes the intervals up to twice too narrow.")
    st.html(stats([(f"{NAMES[r['campaign']]} campaign", pct(r["lift"], 0, True),
                    f"95% range {pct(r['lift_low'], 0, True)} to {pct(r['lift_high'], 0, True)}") for r in lift]))
    st.html("<h2>Honest intervals</h2><p class='finding'>Impressions from the same kind of user move together, so the interval groups "
            "them by user type. Each campaign appears twice: grouped by user, then naive.</p>")
    rows = []
    for r in lift:
        rows.append({"label": f"{NAMES[r['campaign']]}, grouped by user", "lo": r["lift_low"], "hi": r["lift_high"], "mid": r["lift"]})
        rows.append({"label": f"{NAMES[r['campaign']]}, naive", "lo": r["lift_low_naive"], "hi": r["lift_high_naive"], "mid": r["lift"]})
    st.html(intervals(rows, "lo", "hi", "mid", "label"))
    st.html("<h2>Why you shouldn’t peek</h2><p class='finding'>A test with no real difference should show a false win 5% of the time. "
            "Check every day and stop at the first win, and that rate triples.</p>")
    peek = (HERE / "peek.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(DATA["peek"]))
    st.iframe(peek, alt="Peeking bench: simulate 400 A/A tests and count false wins")


def page_groups():
    seg = DATA["segments"]
    worst = min(seg, key=lambda r: r["lift"])
    header("Who BTS helps, and who it hurts",
           "Users are grouped by their four profile fields and click history. Assignment was random, so each group's lift is causal.",
           f"For <b>{worst['group']}</b> users ({pct(worst['traffic_share'], 0)} of traffic), BTS <b>lowered clicks by "
           f"{pct(-worst['lift'], 0)}</b>. Random’s picks served this group better on most days.")
    rows = [{"label": f"{r['group']} ({pct(r['traffic_share'], 0)})", "lo": r["lift_low"], "hi": r["lift_high"], "mid": r["lift"]} for r in seg]
    st.html(intervals(rows, "lo", "hi", "mid", "label"))
    st.html("<h2>Does it hold every day?</h2>")
    daily = DATA["segment_daily"]
    days = sorted({r["d"] for r in daily})
    groups = [r["group"] for r in seg]
    lookup = {(r["grp"], r["d"]): r["bts"] / r["rnd"] - 1 for r in daily}
    cols = [("Day", lambda d: f"{int(d[8:10])} Nov", False)] + [
        (g, (lambda d, g=g: pct(lookup[(g, d)], 0, True)), True) for g in groups]
    st.html(ledger(days, cols))
    st.html("<p class='finding'>Groups are named by their most common field values (A1, B1 and so on are codes for hashed values, "
            "ranked by traffic). The grouping is loose (silhouette 0.11), so read the groups as broad kinds of user.</p>")


def page_system():
    pol = DATA.get("final_policies")
    chosen = [r for r in (pol or []) if r["chosen"]]
    shipped = [r for r in chosen if str(r["decision"]).startswith("yes")]
    verdict = ("Release only if the estimators agree, enough rows are usable, and the new system beats BTS "
               "<b>even at the low end</b> of its interval.")
    if chosen:
        verdict += (f" On days 5 to 7, scored once, <b>{len(shipped)} of {len(chosen)}</b> campaigns cleared that bar"
                    + (": every range still crosses zero, so the honest next step is a small live test." if not shipped else "."))
    header("Should we release a new system?",
           "Two click models (LightGBM and a small neural net) became new recommenders. Replay judged them before any user saw them.",
           verdict)
    if not pol:
        st.html("<div class='panel'><p>The final judgement runs once, at the end. Development results are in reports/policy_dev.md.</p></div>")
        return
    cards = []
    for r in chosen:
        cards.append((f"{NAMES[r['campaign']]}: {r['system']}", pct(r["lift_vs_bts"], 0, True),
                      f"range {pct(r['lift_low'], 0, True)} to {pct(r['lift_high'], 0, True)}"))
    st.html(stats(cards))
    st.html("<h2>The verdict, by campaign</h2>")
    for r in chosen:
        st.html(f"<div class='panel'><p><b>{NAMES[r['campaign']]} campaign.</b> {r['system']}: estimated lift over BTS "
                f"{pct(r['lift_vs_bts'], 1, True)}, 95% range {pct(r['lift_low'], 1, True)} to {pct(r['lift_high'], 1, True)}, "
                f"{pct(r['effective_rows'], 0)} of rows effectively usable.</p>{decision_pill(r['decision'])}</div>")
    st.html("<h2>Every system, days 5 to 7</h2><p class='finding'>Greedy systems always pick the model’s favourite, so only the "
            "rows where Random happened to show the same item can judge them: 1 in 80 in the All campaign, 1 in 34 for Men’s "
            "and 1 in 46 for Women’s. Softer systems keep more rows usable.</p>")
    camp = st.segmented_control("Campaign", DATA["campaigns"], default="all", format_func=NAMES.get, key="sys-camp")
    rows = [r for r in pol if r["campaign"] == (camp or "all")]
    st.html(ledger(rows, [
        ("System", lambda r: r["system"], False),
        ("Doubly robust", lambda r: pct(r["DR"], 3), True),
        ("Lift over BTS", lambda r: pct(r["lift_vs_bts"], 0, True) if "BTS" not in r["system"] else "baseline", True),
        ("Range", lambda r: f"{pct(r['lift_low'], 0, True)} to {pct(r['lift_high'], 0, True)}" if "BTS" not in r["system"] else "baseline", True),
        ("Usable rows", lambda r: pct(r["effective_rows"], 0), True),
        ("Decision", lambda r: decision_pill(r["decision"]), False),
    ], pick=lambda r: r["chosen"]))


def page_data():
    logs = DATA["logs"]
    header("The data, and a bug in it",
           "26.9 million impressions from ZOZOTOWN, 24 to 30 November 2019, checked with SQL in DuckDB before any analysis.",
           "In every campaign, one large group of users was <b>encoded differently in each arm</b>. Left alone, it fakes a difference between the systems.")
    st.html(ledger(logs, [
        ("Campaign", lambda r: NAMES[r["campaign"]], False),
        ("System", lambda r: "BTS" if r["policy"] == "bts" else "Random", False),
        ("Impressions", lambda r: f"{r['rows']:,}", True),
        ("In the paper", lambda r: f"{r['paper_rows']:,}", True),
        ("Click rate", lambda r: pct(r["ctr"], 2), True),
        ("Items", lambda r: str(r["items"]), True),
    ]))
    st.html("<h2>The hidden encoding problem</h2>")
    st.html("<div class='panel'><p>Users are described by four hashed fields. With random assignment, every kind of user should appear in "
            "both arms. One large kind appeared only in Random, and a different one, with the same share of traffic, only in BTS. "
            "Their traffic shares match to a fraction of a percent: the same users, encoded differently in each arm’s export.</p>"
            "<p>It surfaced because adjusting the A/B test for user type moved the lift by a third, which random assignment should never allow. "
            "Retrospect gives both spellings one label, <i>unknown</i>; after that the adjustment moves the lift by under 1%.</p></div>")
    us = DATA["unknown_share"]
    st.html(ledger([c for c in DATA["campaigns"]], [
        ("Campaign", lambda c: NAMES[c], False),
        ("Unknown users in BTS", lambda c: pct(next(r["unknown_share"] for r in us if r["campaign"] == c and r["policy"] == "bts"), 1), True),
        ("Unknown users in Random", lambda c: pct(next(r["unknown_share"] for r in us if r["campaign"] == c and r["policy"] == "random"), 1), True),
    ]))


# ---- app -----------------------------------------------------------------------------------

st.set_page_config(page_title="Retrospect", layout="wide")
st.html(STYLE)
if "page" not in st.session_state:  # a link like ?page=replay opens that page first
    asked = st.query_params.get("page", "home")
    st.session_state["page"] = asked if asked in dict(PAGES) else "home"
page = st.session_state["page"]
scene()
rewind(page)
nav(page)
{"home": page_home, "try": page_try, "replay": page_replay, "ab": page_ab, "groups": page_groups, "system": page_system, "data": page_data}[page]()
footer()
