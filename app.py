"""CareerPilot - an agentic AI job-search assistant.
CIS438 capstone · designed and built by Abdur Rehman Ahmed.

Run:  python -m streamlit run app.py
"""
import html
import os
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from careerpilot import llm as llm_cfg
from careerpilot import rag

ROOT = llm_cfg.PROJECT_DIR
FAVICON = ROOT / "assets" / "favicon.png"
st.set_page_config(page_title="CareerPilot", page_icon=str(FAVICON) if FAVICON.exists() else "🧭",
                   layout="wide", initial_sidebar_state="collapsed")

AUTHOR = "Abdur Rehman Ahmed"
LOGO = """<svg viewBox="0 0 64 64" width="{s}" height="{s}" aria-hidden="true"><defs><linearGradient id="cpg{k}" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#3b6bff"/><stop offset=".55" stop-color="#1d4ed8"/><stop offset="1" stop-color="#5b21b6"/></linearGradient></defs>
<rect width="64" height="64" rx="15" fill="url(#cpg{k})"/>
<path d="M42.8 37.4 A14 14 0 1 1 26.6 21.2" fill="none" stroke="#fff" stroke-width="4.6" stroke-linecap="round"/>
<circle cx="29" cy="35" r="3.2" fill="#fff"/>
<path d="M29 35 L46.5 17.5" fill="none" stroke="#fff" stroke-width="4.6" stroke-linecap="round"/>
<path d="M37.5 17.5 H46.5 V26.5" fill="none" stroke="#fff" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round"/></svg>"""

ICONS = {
    "score": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    "check": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/></svg>',
    "path": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19h4l3-7 3 4 2-3h4"/><circle cx="20" cy="13" r="1"/></svg>',
}

# ================================================================== styles
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea, label { font-family:'Inter',-apple-system,BlinkMacSystemFont,sans-serif !important; }
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],footer,[data-testid="stSidebar"],
[data-testid="collapsedControl"],#MainMenu,[data-testid="stStatusWidget"]{ display:none !important; }
[data-testid="stAppViewContainer"], .stApp{ background:var(--bg); transition:background .4s ease; }
.block-container{ max-width:1080px; padding-top:0 !important; padding-bottom:0; }
.stMarkdown p{ color:var(--ink2); }
.element-container:has(iframe[height="0"]){ display:none; }

@keyframes rise{ from{opacity:0; transform:translateY(22px)} to{opacity:1; transform:none} }
@keyframes fade{ from{opacity:0} to{opacity:1} }
@keyframes sheen{ 0%{background-position:0% 50%} 100%{background-position:200% 50%} }
@keyframes ring{ from{stroke-dashoffset:var(--c)} to{stroke-dashoffset:var(--o)} }

/* ---------- top bar ---------- */
.st-key-topbar{ position:sticky; top:0; z-index:1000; background:var(--glass);
  backdrop-filter:saturate(180%) blur(20px); -webkit-backdrop-filter:saturate(180%) blur(20px);
  border-bottom:1px solid var(--line); padding:10px 0; margin-bottom:0; }
.st-key-topbar [data-testid="stHorizontalBlock"]{ flex-wrap:nowrap !important; align-items:center; gap:4px; }
.st-key-topbar [data-testid="stColumn"]{ min-width:0 !important; }
.brand{ display:flex; align-items:center; gap:10px; font-weight:700; font-size:1.06rem; letter-spacing:-.02em; color:var(--ink); white-space:nowrap; }
.st-key-topbar .stButton>button{ border:none; background:transparent; color:var(--ink2); font-size:.86rem; font-weight:500;
  padding:.38rem .85rem; min-height:0; border-radius:999px; box-shadow:none; white-space:nowrap; }
.st-key-topbar .stButton>button:hover{ background:var(--grey); color:var(--ink); }
.st-key-topbar .stButton>button[kind="primary"]{ background:var(--ink); color:var(--bg); }
.st-key-topbar .stButton>button[kind="primary"] p{ color:var(--bg); }
.st-key-topbar .stButton>button p{ font-size:.86rem; white-space:nowrap !important; }

/* ---------- hero ---------- */
.hero{ text-align:center; padding:84px 0 40px; }
.hero h1{ font-size:clamp(2.8rem,7vw,5.2rem); font-weight:800; letter-spacing:-.045em; line-height:1.02; color:var(--ink);
  margin:0; padding:0; animation:rise 1s var(--ease) both; }
.grad{ background:linear-gradient(90deg,#1d4ed8,#7c3aed,#db2777,#1d4ed8); background-size:200% auto;
  -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; animation:sheen 6s linear infinite; }
.hero p.lead{ font-size:clamp(1.05rem,2vw,1.32rem); color:var(--mute); max-width:640px; margin:20px auto 0; line-height:1.5;
  animation:rise 1s .12s var(--ease) both; }
.hero .by{ margin-top:22px; font-size:.82rem; color:var(--mute); letter-spacing:.02em; animation:fade 1.2s .35s both; }
.hero .by b{ color:var(--ink); font-weight:600; }
.page-h{ text-align:center; padding:64px 0 28px; }
.page-h h2{ font-size:clamp(2.2rem,5vw,3.4rem); font-weight:800; letter-spacing:-.04em; color:var(--ink); margin:0; padding:0; animation:rise .9s var(--ease) both; }
.page-h p{ color:var(--mute); font-size:1.08rem; margin:12px 0 0; animation:rise .9s .1s var(--ease) both; }

/* ---------- feature tiles ---------- */
.tiles{ display:grid; grid-template-columns:repeat(3,1fr); gap:16px; margin:12px 0 72px; }
.tile{ background:var(--grey); border-radius:22px; padding:26px 24px; transition:transform .35s var(--ease), box-shadow .35s var(--ease);
  animation:rise .9s var(--ease) both; }
.tile:nth-child(2){ animation-delay:.08s } .tile:nth-child(3){ animation-delay:.16s }
.tile:hover{ transform:translateY(-4px); box-shadow:0 18px 40px -20px rgba(0,0,0,.25); }
.tile .ic{ width:40px; height:40px; border-radius:12px; display:grid; place-items:center; background:var(--card); color:var(--blue); margin-bottom:16px; }
.tile b{ display:block; font-size:1.05rem; color:var(--ink); letter-spacing:-.01em; }
.tile span{ display:block; margin-top:4px; font-size:.92rem; color:var(--mute); }

/* ---------- grey band sections ---------- */
.st-key-band, .st-key-band2{ background:var(--grey); box-shadow:0 0 0 100vmax var(--grey); clip-path:inset(0 -100vmax); padding:56px 0 64px; }
.sec-h{ font-size:clamp(1.8rem,4vw,2.6rem); font-weight:800; letter-spacing:-.035em; color:var(--ink); text-align:center; margin:0 0 6px; }
.sec-p{ text-align:center; color:var(--mute); margin:0 0 30px; font-size:1rem; }

/* ---------- cards ---------- */
.st-key-c_resume,.st-key-c_job,.st-key-c_report,.st-key-c_app,.st-key-c_plan,.st-key-c_graph,.st-key-c_chat{
  background:var(--card); border-radius:22px; padding:26px 26px 22px; box-shadow:0 1px 2px rgba(0,0,0,.04), 0 12px 32px -18px rgba(0,0,0,.18);
  animation:rise .8s var(--ease) both; }
.card-k{ font-size:.75rem; font-weight:600; letter-spacing:.08em; text-transform:uppercase; color:var(--mute); }
.card-t{ font-size:1.35rem; font-weight:700; letter-spacing:-.025em; color:var(--ink); margin:2px 0 14px; }

/* ---------- widgets ---------- */
.stButton>button,.stDownloadButton>button{ border-radius:999px; font-weight:500; border:1px solid var(--line); background:var(--card); color:var(--ink);
  transition:all .2s var(--ease); }
.stButton>button:hover,.stDownloadButton>button:hover{ border-color:var(--ink); color:var(--ink); transform:translateY(-1px); }
.stButton>button p{ white-space:normal !important; line-height:1.3; }
.stButton>button[kind="primary"]{ background:var(--blue); border-color:var(--blue); color:#fff; font-weight:600; padding:.72rem 1.6rem; }
.stButton>button[kind="primary"]:hover{ background:var(--blue2); border-color:var(--blue2); color:#fff; box-shadow:0 10px 24px -10px rgba(29,78,216,.6); }
.stButton>button:disabled{ opacity:.4; transform:none; }
.stButton>button[kind="primary"]:disabled{ opacity:1; background:var(--blue-bg); border:1.5px dashed var(--blue); color:var(--blue); }
.stButton>button[kind="primary"]:disabled p{ color:var(--blue) !important; }
.st-key-run_btn button{ font-size:1.05rem; padding:.85rem 1.6rem; }
.st-key-run_btn button:not(:disabled){ box-shadow:0 12px 28px -12px rgba(29,78,216,.75); animation:pulse 2.4s ease-in-out infinite; }
@keyframes pulse{ 0%,100%{ box-shadow:0 12px 28px -12px rgba(29,78,216,.75);} 50%{ box-shadow:0 14px 36px -8px rgba(29,78,216,.95);} }
.run-hint{ text-align:center; font-size:.85rem; color:var(--mute); margin-top:8px; }
.run-hint b{ color:var(--ink); }
.ex-row{ text-align:center; font-size:.9rem; color:var(--mute); margin:-4px 0 10px; }
.ex-cap{ text-align:center; font-size:.78rem; color:var(--mute); margin-top:-6px; }
[data-testid="stPopover"] button{ background:var(--card) !important; color:var(--ink) !important; border:1px solid var(--line) !important; }
[data-testid="stPopover"] button p{ color:var(--ink) !important; }
textarea{ border-radius:14px !important; font-size:.92rem !important; line-height:1.55 !important; }
[data-testid="stFileUploaderDropzone"]{ background:var(--grey); border:1.5px dashed var(--line); border-radius:16px; }
[data-testid="stExpander"] details{ border:1px solid var(--line); border-radius:14px; background:var(--card); }
[data-testid="stPopover"] button{ border-radius:999px; }
[data-testid="stAlert"]{ border-radius:14px; }
[data-testid="stStatusWidget"], [data-testid="stExpander"] summary{ font-weight:500; }
.loaded{ display:flex; align-items:center; gap:8px; margin-top:12px; font-size:.88rem; color:var(--ink2); }
.loaded i{ width:8px; height:8px; border-radius:50%; background:var(--green); display:inline-block; }

/* ---------- report ---------- */
.rep{ display:grid; grid-template-columns:200px 1fr; gap:36px; align-items:center; }
.ringw{ position:relative; width:184px; height:184px; }
.ringw svg{ transform:rotate(-90deg); }
.ringw .arc{ animation:ring 1.6s .2s var(--ease) both; }
.ringw .num{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; }
.ringw .num b{ font-size:3.4rem; font-weight:800; letter-spacing:-.05em; color:var(--ink); line-height:1; }
.ringw .num span{ font-size:.72rem; letter-spacing:.1em; text-transform:uppercase; color:var(--mute); margin-top:6px; }
.badge{ display:inline-flex; align-items:center; gap:6px; font-size:.8rem; font-weight:600; padding:6px 12px; border-radius:999px; margin-bottom:12px; }
.badge.go{ background:var(--ok-bg); color:var(--ok); } .badge.grow{ background:var(--warn-bg); color:var(--amber); }
.role{ font-size:2rem; font-weight:800; letter-spacing:-.035em; color:var(--ink); line-height:1.1; }
.meta{ color:var(--mute); margin:6px 0 14px; font-size:.95rem; }
.verdict{ color:var(--ink2); font-size:.98rem; line-height:1.6; }
.stats{ display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin-top:26px; }
.stat{ background:var(--grey); border-radius:16px; padding:16px 18px; }
.stat b{ display:block; font-size:1.7rem; font-weight:800; letter-spacing:-.04em; color:var(--ink); }
.stat span{ font-size:.78rem; color:var(--mute); }
.lbl{ font-size:.75rem; font-weight:600; letter-spacing:.08em; text-transform:uppercase; color:var(--mute); margin:24px 0 10px; }
.chip{ display:inline-block; padding:6px 13px; margin:0 6px 8px 0; border-radius:999px; font-size:.84rem; font-weight:500; }
.chip.ok{ background:var(--ok-bg); color:var(--ok); } .chip.miss{ background:var(--bad-bg); color:var(--bad); }
.bl{ list-style:none; padding:0; margin:0; }
.bl li{ position:relative; padding:12px 0 12px 26px; border-bottom:1px solid var(--line); color:var(--ink2); line-height:1.55; font-size:.95rem; }
.bl li:last-child{ border-bottom:none; }
.bl li:before{ content:""; position:absolute; left:4px; top:20px; width:8px; height:8px; border-radius:50%; background:var(--blue); }
.plan{ display:grid; grid-template-columns:repeat(2,1fr); gap:12px; }
.pi{ background:var(--grey); border-radius:16px; padding:18px; }
.pi b{ color:var(--ink); font-size:1rem; } .pi p{ margin:6px 0 0; font-size:.88rem; color:var(--mute); line-height:1.5; }
.pi .tag{ display:inline-block; margin-top:10px; font-size:.75rem; font-weight:600; color:var(--blue); background:var(--blue-bg); padding:4px 10px; border-radius:999px; }
.trail{ display:flex; flex-wrap:wrap; gap:6px; align-items:center; justify-content:center; margin:26px 0 0; font-size:.8rem; color:var(--mute); }
.trail code{ background:var(--card); border:1px solid var(--line); border-radius:999px; padding:3px 10px; color:var(--ink2); font-size:.76rem; }

/* ---------- coach ---------- */
.empty{ text-align:center; padding:26px 0 18px; color:var(--mute); }
.empty .em-logo{ display:inline-block; margin-bottom:12px; animation:rise .8s var(--ease) both; }
.empty b{ display:block; color:var(--ink); font-size:1.15rem; margin-bottom:4px; }
.st-key-chatbox{ border:none !important; }
[data-testid="stChatMessage"]{ background:transparent; padding:6px 0; animation:rise .5s var(--ease) both; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"]{
  background:var(--blue); color:#fff; border-radius:20px 20px 6px 20px; padding:10px 16px; margin-left:auto; max-width:78%; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] p{ color:#fff; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){ flex-direction:row-reverse; justify-content:flex-start; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"]{ flex:0 1 auto !important; width:auto !important; }
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"]{ display:none; }
.typing{ display:inline-flex; gap:5px; padding:12px 16px; background:var(--grey); border-radius:20px 20px 20px 6px; }
.typing i{ width:7px; height:7px; border-radius:50%; background:var(--mute); animation:fade .9s infinite alternate; }
.typing i:nth-child(2){ animation-delay:.2s } .typing i:nth-child(3){ animation-delay:.4s }
[data-testid="stChatInput"]{ border-radius:999px !important; }

/* ---------- how ---------- */
.concepts{ display:grid; grid-template-columns:repeat(5,1fr); gap:10px; }
.cpt{ background:var(--card); border-radius:16px; padding:16px; transition:transform .3s var(--ease); }
.cpt:hover{ transform:translateY(-3px); }
.cpt b{ display:block; font-size:.92rem; color:var(--ink); } .cpt span{ font-size:.8rem; color:var(--mute); }

/* ---------- footer ---------- */
.foot{ border-top:1px solid var(--line); margin-top:80px; padding:28px 0 40px; display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap; }
.foot .l{ display:flex; align-items:center; gap:10px; font-size:.86rem; color:var(--ink2); }
.foot .l b{ color:var(--ink); }
.foot .r{ font-size:.8rem; color:var(--mute); }


/* ---------- jobs ---------- */
.st-key-c_search{ background:var(--card); border-radius:22px; padding:22px 24px 8px; box-shadow:0 1px 2px rgba(0,0,0,.04), 0 12px 32px -18px rgba(0,0,0,.18); }
.job{ background:var(--card); border:1px solid var(--line); border-radius:18px; padding:18px 20px; margin-bottom:4px;
  transition:transform .3s var(--ease), box-shadow .3s var(--ease); animation:rise .6s var(--ease) both; }
.job:hover{ transform:translateY(-2px); box-shadow:0 16px 32px -22px rgba(0,0,0,.45); }
.job .jt{ font-weight:700; font-size:1.02rem; color:var(--ink); letter-spacing:-.01em; }
.job .jc{ color:var(--ink2); font-size:.9rem; margin-top:2px; }
.job .js{ color:var(--mute); font-size:.84rem; margin-top:8px; line-height:1.5; }
.job .row{ display:flex; flex-wrap:wrap; gap:6px; margin-top:12px; align-items:center; }
.pill{ display:inline-flex; align-items:center; gap:5px; font-size:.74rem; font-weight:600; padding:4px 10px; border-radius:999px; }
.pill.src{ background:var(--grey); color:var(--ink2); }
.pill.sp{ background:var(--ok-bg); color:var(--ok); } .pill.no{ background:var(--bad-bg); color:var(--bad); } .pill.un{ background:var(--grey); color:var(--mute); }
.lnk{ font-size:.8rem; font-weight:600; color:var(--blue) !important; text-decoration:none; padding:4px 2px; }
.lnk:hover{ text-decoration:underline; }
.note{ font-size:.8rem; color:var(--mute); text-align:center; margin-top:10px; }
.counts{ display:flex; gap:10px; justify-content:center; margin:6px 0 18px; }
.trk{ display:flex; justify-content:space-between; gap:12px; align-items:center; }
.trk b{ color:var(--ink); } .trk span{ color:var(--mute); font-size:.84rem; }

/* ---------- tabs ---------- */
.stTabs [data-baseweb="tab-list"]{ gap:26px; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab-highlight"]{ background:var(--blue); }
.stTabs [data-baseweb="tab-border"]{ background:var(--line); }
/* ---------- contact ---------- */
.stTabs [data-baseweb="tab"] p, .stTabs [role="tab"] p, .stTabs [role="tab"]{ color:var(--mute) !important; font-weight:500; }
.stTabs [role="tab"][aria-selected="true"] p, .stTabs [role="tab"][aria-selected="true"]{ color:var(--blue) !important; font-weight:600; }
.stTabs [role="tab"]:hover p{ color:var(--ink) !important; }
.st-key-topbar .stButton>button[kind="primary"]{ padding:.38rem .85rem; font-weight:600; box-shadow:none; }
.stTabs [aria-selected="true"] p{ color:var(--blue) !important; font-weight:600; }
.stTabs [data-baseweb="tab"]:hover p{ color:var(--ink) !important; }
.st-key-contact{ background:var(--grey); box-shadow:0 0 0 100vmax var(--grey); clip-path:inset(0 -100vmax); padding:64px 0 28px; margin-top:80px; }
.ct{ display:grid; grid-template-columns:1fr 1.25fr; gap:40px; align-items:center; }
.ct h3{ font-size:clamp(1.9rem,4vw,2.6rem); font-weight:800; letter-spacing:-.04em; color:var(--ink); margin:0; padding:0; line-height:1.05; }
.ct .who{ margin-top:16px; color:var(--ink2); font-size:1rem; line-height:1.6; }
.ct .who b{ color:var(--ink); }
.links{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }
.cl{ display:flex; align-items:center; gap:12px; background:var(--card); border:1px solid var(--line); border-radius:16px; padding:14px 16px;
  color:var(--ink) !important; text-decoration:none !important; transition:transform .25s var(--ease), border-color .25s; }
.cl:hover{ transform:translateY(-2px); border-color:var(--blue); }
.cl .i{ width:40px; height:40px; border-radius:50%; display:grid; place-items:center; background:#fff; flex:none; overflow:hidden; box-shadow:0 0 0 1px rgba(0,0,0,.06); }
.cl .i img{ width:32px; height:32px; object-fit:contain; }
.cl b{ display:block; font-size:.92rem; } .cl span{ display:block; font-size:.76rem; color:var(--mute); overflow-wrap:anywhere; }
.legal{ display:flex; justify-content:space-between; flex-wrap:wrap; gap:10px; border-top:1px solid var(--line); margin-top:44px; padding-top:20px; font-size:.78rem; color:var(--mute); }
.legal .l{ display:flex; align-items:center; gap:8px; }
@media (max-width:640px){ .ct, .links{ grid-template-columns:1fr; } }

@media (max-width:640px){
  .tiles,.plan,.stats{ grid-template-columns:1fr; } .concepts{ grid-template-columns:repeat(2,1fr); }
  .rep{ grid-template-columns:1fr; justify-items:center; text-align:center; } .hero{ padding-top:56px; }
}
@media (max-width:900px){
  .st-key-topbar .stButton>button, .st-key-topbar .stButton>button[kind="primary"]{ padding:.32rem .45rem; }
  .st-key-topbar .stButton>button p{ font-size:.76rem; overflow:visible !important; text-overflow:clip !important; }
  .brand span.wm{ display:none; }
}
.st-key-topbar .stButton>button p, .st-key-topbar .stButton [data-testid="stMarkdownContainer"]{ overflow:visible !important; text-overflow:clip !important; }
/* phones and small tablets: the logo column no longer hogs half the bar, so the menu labels fit in full */
@media (max-width:900px){
  .st-key-topbar [data-testid="stHorizontalBlock"]{ gap:2px; overflow-x:auto; padding-block:5px; scrollbar-width:none; }
  .st-key-topbar [data-testid="stHorizontalBlock"]::-webkit-scrollbar{ display:none; }
  .st-key-topbar [data-testid="stColumn"]{ flex:0 0 auto !important; width:auto !important; min-width:0 !important; }
  .st-key-topbar [data-testid="stColumn"]:first-child{ flex:1 0 auto !important; }
  .st-key-topbar [data-testid="stElementContainer"], .st-key-topbar .stButton{ width:auto !important; }
  .st-key-topbar .stButton>button{ width:auto !important; min-height:0; padding:.36rem .55rem; }
  .st-key-topbar .stButton>button p{ font-size:.8rem; }
}
@media (max-width:380px){
  .st-key-topbar .stButton>button{ padding:.34rem .4rem !important; }
  .st-key-topbar .stButton>button p{ font-size:.72rem; }
  .brand svg{ width:26px; height:26px; }
}
/* leave room above Streamlit's own "Hosted with Streamlit" badge so the footer isn't covered */
@media (max-width:640px){ .block-container{ padding-bottom:88px !important; } }
</style>
""", unsafe_allow_html=True)

esc = html.escape
SAMPLES = ROOT / "samples"
ss = st.session_state
for k, v in {"page": "match", "resume_text": "", "resume_name": "", "job_text": "", "result": None,
             "chat": [], "pending": None, "threshold": 60, "scroll": None, "saved": [], "jobs": None,
             "dark": st.query_params.get("theme") == "dark"}.items():
    ss.setdefault(k, v)

# ------------------------------------------------------------------ light / dark theme
LIGHT = dict(bg="#ffffff", card="#ffffff", grey="#f5f5f7", glass="rgba(255,255,255,.78)", ink="#1d1d1f", ink2="#424245",
             mute="#6e6e73", line="#e5e5ea", blue="#1d4ed8", blue2="#1e40af", **{"blue-bg": "#e8eefc"}, track="#f0f0f3",
             ok="#15803d", **{"ok-bg": "#e8f7ee"}, bad="#b91c1c", **{"bad-bg": "#fdecec"}, amber="#c2410c",
             **{"warn-bg": "#fff3e8"}, green="#16a34a")
DARK = dict(bg="#000000", card="#161618", grey="#0f0f11", glass="rgba(0,0,0,.72)", ink="#f5f5f7", ink2="#d2d2d7",
            mute="#8e8e93", line="#2a2a2e", blue="#4f8cff", blue2="#2f6fe6", **{"blue-bg": "#14213d"}, track="#2a2a2e",
            ok="#4ade80", **{"ok-bg": "#0f2a1a"}, bad="#f87171", **{"bad-bg": "#2d1214"}, amber="#fb923c",
            **{"warn-bg": "#2d1a0c"}, green="#22c55e")
PAL = DARK if ss.dark else LIGHT
theme_css = ":root{" + "".join(f"--{k}:{v};" for k, v in PAL.items()) + "--ease:cubic-bezier(.2,.75,.2,1);}"
if ss.dark:  # make Streamlit's own widgets follow the dark palette
    theme_css += """
    .stMarkdown, .stMarkdown p, .stMarkdown li, label, [data-testid="stWidgetLabel"] p, .stCaption, [data-testid="stCaptionContainer"],
    [data-testid="stExpander"] summary, [data-testid="stExpander"] summary p, [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"],
    [data-testid="stThumbValue"], [data-testid="stFileUploaderDropzoneInstructions"] *, [data-testid="stFileUploaderFile"] *{ color:var(--ink2) !important; }
    .stMarkdown strong, .stMarkdown b, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3{ color:var(--ink); }
    textarea, input, [data-baseweb="textarea"], [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div,
    [data-testid="stChatInput"], [data-testid="stChatInput"] > div, [data-testid="stChatInputTextArea"]{
      background:var(--card) !important; color:var(--ink) !important; border-color:var(--line) !important; }
    textarea::placeholder, input::placeholder{ color:var(--mute) !important; }
    [data-testid="stPopoverBody"], [data-baseweb="popover"] > div, [data-baseweb="menu"], ul[role="listbox"]{ background:var(--card) !important; color:var(--ink) !important; }
    [data-baseweb="menu"] li, ul[role="listbox"] li{ color:var(--ink) !important; }
    [data-testid="stCode"] pre, [data-testid="stCode"] code, pre{ background:var(--grey) !important; color:var(--ink2) !important; }
    [data-testid="stFileUploaderDropzone"] button, [data-testid="stBaseButton-secondary"]{ background:var(--card) !important; color:var(--ink) !important; border-color:var(--line) !important; }
    [data-testid="stAlert"]{ background:var(--card) !important; } [data-testid="stAlert"] *{ color:var(--ink2) !important; }
    [data-testid="stStatusWidget"], details summary svg{ color:var(--ink2); fill:var(--ink2); }
    [data-testid="stVerticalBlockBorderWrapper"]{ border-color:var(--line); }
    """
st.markdown(f"<style>{theme_css}</style>", unsafe_allow_html=True)


def model_ready() -> bool:
    if llm_cfg.provider() in ("simonbb", "openai"):
        return bool(os.getenv("OPENAI_API_KEY")) and (llm_cfg.provider() == "openai" or bool(os.getenv("OPENAI_BASE_URL")))
    return True


READY = model_ready()
OFFLINE = "The AI model isn't connected right now. Please try again later."
LIMIT_MSG = ("This free demo has reached its usage limit for now (it runs on a personal API key). "
             "Please try again later, or contact the author for a walkthrough.")


@st.cache_resource
def _daily_counter() -> dict:
    return {"day": None, "n": 0}


def spend_ok() -> bool:
    """Count one AI run. Stops a public demo from running up the API bill.

    Limits come from SESSION_AI_LIMIT (per visitor session) and DAILY_AI_LIMIT (whole app, per UTC day).
    Set either to 0 to turn that limit off."""
    import datetime as _dt
    per_session = int(os.getenv("SESSION_AI_LIMIT", "12"))
    per_day = int(os.getenv("DAILY_AI_LIMIT", "200"))
    counter, today = _daily_counter(), _dt.datetime.now(_dt.timezone.utc).date().isoformat()
    if counter["day"] != today:
        counter["day"], counter["n"] = today, 0
    if (per_session and ss.get("ai_runs", 0) >= per_session) or (per_day and counter["n"] >= per_day):
        return False
    ss.ai_runs = ss.get("ai_runs", 0) + 1
    counter["n"] += 1
    return True


def is_transient(e: Exception) -> bool:
    """A dropped connection, a timeout or a busy service: worth one automatic retry."""
    name, text = type(e).__name__.lower(), str(e).lower()
    if "quota" in text or "insufficient" in text or "authentication" in name or "401" in text:
        return False
    return any(k in name or k in text for k in ("connect", "timeout", "timed out", "ratelimit", "rate limit", "429", "502", "503"))


def reset_llm() -> None:
    try:
        from careerpilot.llm import reset_llm as _reset
        _reset()
    except Exception:
        pass


def friendly_error(e: Exception) -> str:
    """Turn a technical error into a short, helpful message for the user."""
    name, text = type(e).__name__, str(e).lower()
    if "quota" in text or "insufficient" in text or "billing" in text:
        return "The AI service has run out of credit. Please let the site owner know."
    if name == "AuthenticationError" or "api key" in text or "401" in text:
        return "The AI service rejected the API key. Please let the site owner know."
    if name == "RateLimitError" or "rate limit" in text or "429" in text:
        return "The AI service is busy right now. Please wait a few seconds and try again."
    if "timeout" in name.lower() or "timed out" in text:
        return "The AI service took too long to answer. Please try again."
    if "connection" in name.lower() or "connect" in text:
        return "Couldn't reach the AI service. Check your connection and try again."
    return "Something went wrong on our side. Please try again in a moment."


def scroll_to(css: str):
    """Smoothly scroll the page (or a chat box) to an element after this run renders."""
    components.html(f"""<script>
    const d = window.parent.document;
    setTimeout(() => {{
      const el = d.querySelector('{css}');
      if (!el) return;
      if ('{css}'.includes('chatbox')) {{
        el.querySelectorAll('div').forEach(n => {{ if (n.scrollHeight > n.clientHeight + 4) n.scrollTop = n.scrollHeight; }});
        el.scrollIntoView({{behavior:'smooth', block:'center'}});
      }} else {{ el.scrollIntoView({{behavior:'smooth', block:'start'}}); }}
    }}, 120);
    </script>""", height=0)


def go(page):
    ss.page = page


def toggle_theme():
    ss.dark = not ss.dark
    st.query_params["theme"] = "dark" if ss.dark else "light"   # remembered on reload / shared links


# ================================================================== top bar (working navigation)
with st.container(key="topbar"):
    cols = st.columns([4.2, 1.25, 0.9, 1.0, 1.3, 0.55], vertical_alignment="center")
    cols[0].markdown(f'<div class="brand">{LOGO.format(s=30, k="n")}<span class="wm">CareerPilot</span></div>',
                     unsafe_allow_html=True)
    for col, (key, label) in zip(cols[1:5], (("match", "Job Match"), ("jobs", "Jobs"), ("coach", "Coach"),
                                             ("how", "How it works"))):
        col.button(label, key=f"nav_{key}", on_click=go, args=(key,),
                   type="primary" if ss.page == key else "secondary", width="stretch")
    cols[5].button("", key="theme_toggle", icon=":material/light_mode:" if ss.dark else ":material/dark_mode:",
                   on_click=toggle_theme, help="Switch to light mode" if ss.dark else "Switch to dark mode")


# ================================================================== JOB MATCH
STEPS = {"guardrail": "Protecting your data", "analyze_job": "Reading the job", "match": "Matching your experience",
         "write": "Writing your application", "critic": "Fact-checking every claim", "gap_plan": "Planning your next skills"}


def page_match():
    st.markdown(f"""
<div class="hero">
  <h1>Know your <span class="grad">fit.</span></h1>
  <p class="lead">Match your resume to any job. Apply with confidence, or learn exactly what’s missing.</p>
  <div class="by">Designed &amp; built by <b>{AUTHOR}</b></div>
</div>
<div class="tiles">
  <div class="tile"><div class="ic">{ICONS['score']}</div><b>Fit score</b><span>Backed by evidence from your resume.</span></div>
  <div class="tile"><div class="ic">{ICONS['check']}</div><b>Honest applications</b><span>Every claim is fact-checked.</span></div>
  <div class="tile"><div class="ic">{ICONS['path']}</div><b>Learning plan</b><span>A clear path to the skills you lack.</span></div>
</div>
""", unsafe_allow_html=True)

    with st.container(key="band"):
        st.markdown('<div class="sec-h">Try it.</div><div class="sec-p">Add your resume and a job. Get your fit score in about 20 seconds.</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="ex-row">No resume handy? Try a one-click example:</div>', unsafe_allow_html=True)
        _, e1, e2, _ = st.columns([1, 1.2, 1.2, 1])
        for col, kind, label, cap in ((e1, "good_fit", "Example: strong match", "Data Analyst Intern — should score high"),
                                      (e2, "stretch", "Example: stretch role", "Senior ML Engineer — shows skill gaps")):
            if col.button(label, key=f"ex_{kind}", width="stretch"):
                ss.resume_text, ss.resume_name = (SAMPLES / "sample_resume.txt").read_text(), "Sample resume — Jordan Lee"
                ss.job_text = ss.job_box = (SAMPLES / f"sample_job_{kind}.txt").read_text()
                ss.result = None
            col.markdown(f'<div class="ex-cap">{cap}</div>', unsafe_allow_html=True)
        st.write("")
        left, right = st.columns([1, 1.3], gap="medium")
        with left, st.container(key="c_resume"):
            st.markdown('<div class="card-k">Step 1</div><div class="card-t">Your resume</div>', unsafe_allow_html=True)
            up = st.file_uploader("Resume", type=["pdf", "docx", "txt", "md"], label_visibility="collapsed")
            if up is not None and up.name != ss.resume_name and up.name != ss.get("bad_upload"):
                try:
                    if up.size > 10 * 1024 * 1024:
                        raise ValueError("That file is larger than 10 MB. Please upload a smaller resume.")
                    text = (rag.read_text(up.getvalue(), up.name) or "").strip()
                    if len(text.split()) < 40:
                        raise ValueError("We couldn't find enough text in that file. If it's a scanned PDF, "
                                         "please upload a Word (.docx) or text version instead.")
                    ss.resume_text, ss.resume_name, ss.result, ss.bad_upload = text[:30000], up.name, None, None
                except ValueError as e:
                    ss.bad_upload = up.name
                    st.error(str(e))
                except Exception:
                    ss.bad_upload = up.name
                    st.error("We couldn't read that file. Please try a PDF, Word (.docx) or text file.")
            if ss.resume_text:
                st.markdown(f'<div class="loaded"><i></i>{esc(ss.resume_name)} · {len(ss.resume_text.split())} words</div>',
                            unsafe_allow_html=True)
        with right, st.container(key="c_job"):
            st.markdown('<div class="card-k">Step 2</div><div class="card-t">The job</div>', unsafe_allow_html=True)
            if "job_box" not in ss:
                ss.job_box = ss.job_text
            ss.job_text = st.text_area("Job", key="job_box", height=200, label_visibility="collapsed",
                                       placeholder="Paste the job description here (copy it from LinkedIn, Handshake, etc.)")

        st.write("")
        _, mid, _ = st.columns([1, 1.4, 1])
        with mid:
            a, b = st.columns([1, 2.2], vertical_alignment="center")
            with a.popover("Settings", width="stretch"):
                ss.threshold = st.slider("Apply when the fit score is at least", 40, 85, ss.threshold)
            ready = bool(ss.resume_text and ss.job_text.strip())
            run = b.button("Analyze fit  →" if ready else "Analyze fit", key="run_btn", type="primary", width="stretch",
                           disabled=not ready)
            need = [n for n, ok in (("your resume", ss.resume_text), ("a job description", ss.job_text.strip())) if not ok]
            st.markdown('<div class="run-hint">' + ("<b>Ready.</b> Click Analyze fit." if ready else
                        "Add " + " and ".join(need) + " to start.") + "</div>", unsafe_allow_html=True)

        if run:
            if not READY:
                st.warning(OFFLINE)
            elif not spend_ok():
                st.warning(LIMIT_MSG)
            else:
                from careerpilot.workflow import GRAPH
                state = {"resume_text": ss.resume_text, "job_text": ss.job_text, "threshold": ss.threshold}
                failure = None
                for attempt in range(2):  # one automatic retry after a dropped connection
                    final, path, failure = dict(state), [], None
                    try:
                        label = "Analyzing…" if attempt == 0 else "Reconnecting and trying again…"
                        with st.status(label, expanded=True) as status:
                            for update in GRAPH.stream(state, stream_mode="updates"):
                                for node, change in update.items():
                                    path.append(node)
                                    st.write(STEPS.get(node, node))
                                    final.update(change or {})
                            status.update(label="Done", state="complete", expanded=False)
                        final["path"], ss.result, ss.scroll = path, final, ".st-key-c_report"
                        break
                    except Exception as e:
                        failure = e
                        import logging
                        logging.getLogger("careerpilot").warning("analysis attempt %d failed: %s: %s | cause: %r",
                                                                 attempt + 1, type(e).__name__, str(e)[:300],
                                                                 getattr(e, "__cause__", None))
                        if attempt == 0 and is_transient(e):
                            reset_llm()
                            continue
                        break
                if failure is not None:
                    st.error(friendly_error(failure))

    r = ss.result
    if not r:
        return
    for note in r.get("guard_notes", []):
        st.info(note)
    if r.get("blocked"):
        st.warning(r["blocked"])
        return
    if not r.get("fit"):
        return
    job, fit, score = r["job"], r["fit"], int(r["score"])
    applying = bool(r.get("application"))
    c = 527.8  # 2*pi*84
    off = c * (1 - min(score, 100) / 100)
    color = "#16a34a" if applying else "#ea580c"
    badge = ('<span class="badge go">● Recommended: apply</span>' if applying
             else '<span class="badge grow">● Build these skills first</span>')
    matched = "".join(f'<span class="chip ok">{esc(m.skill)}</span>' for m in fit.matched)
    missing = "".join(f'<span class="chip miss">{esc(s)}</span>' for s in fit.missing)

    st.markdown('<div class="page-h" style="padding:64px 0 22px"><h2>Your report.</h2></div>', unsafe_allow_html=True)
    with st.container(key="c_report"):
        st.markdown(f"""
<div class="rep">
  <div class="ringw">
    <svg width="184" height="184" viewBox="0 0 184 184">
      <circle cx="92" cy="92" r="84" fill="none" stroke="var(--track)" stroke-width="12"/>
      <circle class="arc" cx="92" cy="92" r="84" fill="none" stroke="{color}" stroke-width="12" stroke-linecap="round"
        stroke-dasharray="{c}" stroke-dashoffset="{off:.1f}" style="--c:{c};--o:{off:.1f}"/>
    </svg>
    <div class="num"><b>{score}</b><span>Fit score</span></div>
  </div>
  <div>{badge}<div class="role">{esc(job.title)}</div>
    <div class="meta">{esc(job.company)} · {esc(job.seniority or "Level not stated")}</div>
    <div class="verdict">{esc(fit.verdict)}</div></div>
</div>
<div class="stats">
  <div class="stat"><b>{fit.score}</b><span>AI judgement</span></div>
  <div class="stat"><b>{r['keyword_coverage']}%</b><span>Keyword coverage</span></div>
  <div class="stat"><b>{len(fit.matched)}/{len(fit.matched) + len(fit.missing)}</b><span>Skills matched</span></div>
</div>
{'<div class="lbl">You have</div>' + matched if matched else ''}
{'<div class="lbl">Missing</div>' + missing if missing else ''}
""", unsafe_allow_html=True)
        with st.expander("Evidence from your resume"):
            for m in fit.matched:
                st.markdown(f"**{m.skill}** — {m.evidence}")

    if applying:
        app, crit = r["application"], r.get("critique")
        st.write("")
        with st.container(key="c_app"):
            st.markdown('<div class="card-k">Your application</div><div class="card-t">Tailored and fact-checked</div>',
                        unsafe_allow_html=True)
            if crit and crit.grounded:
                st.success(f"Every claim is supported by your resume · {r.get('revisions', 1)} draft(s)")
            elif crit:
                st.warning("Review before sending:\n\n" + "\n".join(f"- {i}" for i in crit.issues))
            st.markdown('<div class="lbl">Resume bullets</div><ul class="bl">'
                        + "".join(f"<li>{esc(x)}</li>" for x in app.resume_bullets) + "</ul>", unsafe_allow_html=True)
            st.markdown('<div class="lbl">Cover letter</div>', unsafe_allow_html=True)
            st.text_area("Cover letter", app.cover_letter, height=300, label_visibility="collapsed")
            st.download_button("Download cover letter", app.cover_letter,
                               file_name=f"cover_letter_{job.company.replace(' ', '_')}.txt")

    if r.get("gap_plan"):
        plan = r["gap_plan"]
        st.write("")
        with st.container(key="c_plan"):
            st.markdown('<div class="card-k">Learning plan</div><div class="card-t">Close the gap</div>', unsafe_allow_html=True)
            st.markdown('<div class="plan">' + "".join(
                f'<div class="pi"><b>{esc(i.skill)}</b><p>{esc(i.why_it_matters)}</p><p>{esc(i.how_to_learn)}</p>'
                + (f'<span class="tag">{esc(i.related_course)}</span>' if i.related_course else "") + "</div>"
                for i in plan.items) + "</div>", unsafe_allow_html=True)
            st.markdown('<div class="lbl">Next steps</div><ul class="bl">'
                        + "".join(f"<li>{esc(x)}</li>" for x in plan.next_steps) + "</ul>", unsafe_allow_html=True)

    st.write("")
    _, dl, _ = st.columns([1, 1, 1])
    try:
        data, fname, mime = report_pdf(r), "pdf", "application/pdf"
    except Exception:
        data, fname, mime = report_markdown(r), "md", "text/markdown"
    dl.download_button("Download report (PDF)" if fname == "pdf" else "Download full report", data, width="stretch",
                       icon=":material/download:", mime=mime,
                       file_name=f"CareerPilot_report_{job.company.replace(' ', '_')}.{fname}")
    st.markdown('<div class="trail">Agent path ' + " → ".join(f"<code>{esc(p)}</code>" for p in r.get("path", []))
                + "</div>", unsafe_allow_html=True)


def _pdf_fonts(pdf):
    """Use a Unicode font when the server has one; otherwise fall back to Helvetica."""
    for d in ("/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu", "/usr/share/fonts/TTF"):
        reg, bold = Path(d) / "DejaVuSans.ttf", Path(d) / "DejaVuSans-Bold.ttf"
        if reg.exists() and bold.exists():
            pdf.add_font("UI", "", str(reg)); pdf.add_font("UI", "B", str(bold))
            return "UI", (lambda t: str(t))
    swap = {"\u2014": "-", "\u2013": "-", "\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
            "\u2022": "-", "\u2192": "->", "\u2026": "...", "\u00a0": " "}
    def clean(t):
        t = str(t)
        for a, b in swap.items():
            t = t.replace(a, b)
        return t.encode("latin-1", "replace").decode("latin-1")
    return "Helvetica", clean


def report_pdf(r) -> bytes:
    """The whole analysis as a clean, printable PDF."""
    from fpdf import FPDF
    job, fit, score = r["job"], r["fit"], int(r["score"])
    applying = bool(r.get("application"))
    pdf = FPDF(format="Letter")
    pdf.set_auto_page_break(True, margin=18)
    pdf.set_margins(18, 18, 18)
    F, T = _pdf_fonts(pdf)
    pdf.add_page()
    W = pdf.w - 36
    blue, ink, mute = (29, 78, 216), (29, 29, 31), (110, 110, 115)
    accent = (22, 163, 74) if applying else (234, 88, 12)

    # header band
    pdf.set_fill_color(*blue); pdf.rect(0, 0, pdf.w, 34, "F")
    pdf.set_xy(18, 10); pdf.set_text_color(255, 255, 255); pdf.set_font(F, "B", 17)
    pdf.cell(W / 2, 8, "CareerPilot")
    pdf.set_font(F, "", 9); pdf.cell(W / 2, 8, T("Fit report \u00b7 " + __import__("datetime").date.today().strftime("%b %d, %Y")), align="R")
    pdf.set_xy(18, 19); pdf.set_font(F, "", 9); pdf.cell(W, 6, T(f"Designed & built by {AUTHOR}"))

    # title + score
    pdf.set_xy(18, 44); pdf.set_text_color(*ink); pdf.set_font(F, "B", 18)
    pdf.multi_cell(W - 42, 8, T(job.title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(F, "", 10.5); pdf.set_text_color(*mute)
    pdf.cell(W - 42, 6, T(f"{job.company} \u00b7 {job.seniority or 'Level not stated'}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*accent); pdf.set_line_width(1.4); pdf.ellipse(pdf.w - 18 - 32, 42, 32, 32)
    pdf.set_xy(pdf.w - 18 - 32, 50); pdf.set_text_color(*accent); pdf.set_font(F, "B", 20); pdf.cell(32, 9, str(score), align="C")
    pdf.set_xy(pdf.w - 18 - 32, 60); pdf.set_font(F, "", 7); pdf.set_text_color(*mute); pdf.cell(32, 4, "FIT SCORE", align="C")
    pdf.set_y(max(pdf.get_y(), 62) + 4)
    pdf.set_fill_color(*accent); pdf.set_text_color(255, 255, 255); pdf.set_font(F, "B", 9.5)
    label = "Recommended: apply" if applying else "Build these skills first"
    pdf.cell(pdf.get_string_width(label) + 10, 7, T(label), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3); pdf.set_text_color(*ink); pdf.set_font(F, "", 10.5)
    pdf.multi_cell(W, 5.6, T(fit.verdict), new_x="LMARGIN", new_y="NEXT")

    # stats row
    pdf.ln(4); stats = [(str(fit.score), "AI judgement"), (f"{r['keyword_coverage']}%", "Keyword coverage"),
                        (f"{len(fit.matched)}/{len(fit.matched) + len(fit.missing)}", "Skills matched")]
    y, cw = pdf.get_y(), (W - 8) / 3
    for i, (v, l) in enumerate(stats):
        x = 18 + i * (cw + 4)
        pdf.set_fill_color(245, 245, 247); pdf.rect(x, y, cw, 18, "F")
        pdf.set_xy(x, y + 2.5); pdf.set_font(F, "B", 14); pdf.set_text_color(*ink); pdf.cell(cw, 7, T(v), align="C")
        pdf.set_xy(x, y + 10); pdf.set_font(F, "", 8); pdf.set_text_color(*mute); pdf.cell(cw, 5, T(l), align="C")
    pdf.set_y(y + 24)

    def head(t):
        if pdf.get_y() > pdf.h - 40:
            pdf.add_page()
        pdf.ln(3); pdf.set_font(F, "B", 12.5); pdf.set_text_color(*blue)
        pdf.cell(W, 7, T(t), new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(229, 229, 234); pdf.set_line_width(.3); pdf.line(18, pdf.get_y(), 18 + W, pdf.get_y()); pdf.ln(2.5)

    def bullet(text, bold=None):
        pdf.set_text_color(*ink); pdf.set_x(20)
        if bold:
            pdf.set_font(F, "B", 10); pdf.multi_cell(W - 2, 5.4, T(f"\u2022 {bold}"), new_x="LMARGIN", new_y="NEXT")
            if text:
                pdf.set_x(24); pdf.set_font(F, "", 9.5); pdf.set_text_color(*mute)
                pdf.multi_cell(W - 6, 5, T(text), new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.set_font(F, "", 10); pdf.multi_cell(W - 2, 5.4, T(f"\u2022 {text}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    head("Skills you have")
    for m in fit.matched:
        bullet(m.evidence, bold=m.skill)
    if not fit.matched:
        bullet("None found")
    head("Missing skills")
    for x in fit.missing or ["None \u2014 great match"]:
        bullet(x)
    if applying:
        app = r["application"]
        head("Tailored resume bullets")
        for b in app.resume_bullets:
            bullet(b)
        head("Cover letter")
        pdf.set_font(F, "", 10); pdf.set_text_color(*ink)
        pdf.multi_cell(W, 5.4, T(app.cover_letter), new_x="LMARGIN", new_y="NEXT")
    if r.get("gap_plan"):
        plan = r["gap_plan"]
        head("Learning plan")
        for i in plan.items:
            extra = f"{i.why_it_matters}\nHow: {i.how_to_learn}" + (f"\nCourse: {i.related_course}" if i.related_course else "")
            bullet(extra, bold=i.skill)
        head("Next steps")
        for n, x in enumerate(plan.next_steps, 1):
            bullet(f"{n}. {x}")

    pdf.ln(6); pdf.set_font(F, "", 8); pdf.set_text_color(*mute)
    pdf.cell(W, 5, T(f"Generated by CareerPilot \u00b7 {AUTHOR}"), align="C")
    return bytes(pdf.output())


def report_markdown(r) -> str:
    """The whole analysis as a Markdown file the user can keep or share."""
    job, fit = r["job"], r["fit"]
    out = [f"# CareerPilot report: {job.title} at {job.company}", "",
           f"**Fit score:** {r['score']}/100 · AI judgement {fit.score} · keyword coverage {r['keyword_coverage']}%", "",
           f"**Verdict:** {fit.verdict}", "", "## Skills you have"]
    out += [f"- **{m.skill}**: {m.evidence}" for m in fit.matched] + ["", "## Missing skills"]
    out += [f"- {x}" for x in fit.missing] or ["- none"]
    if r.get("application"):
        app = r["application"]
        out += ["", "## Tailored resume bullets"] + [f"- {b}" for b in app.resume_bullets]
        out += ["", "## Cover letter", "", app.cover_letter]
    if r.get("gap_plan"):
        out += ["", "## Learning plan"]
        for i in r["gap_plan"].items:
            out += [f"### {i.skill}", i.why_it_matters, f"How: {i.how_to_learn}"]
            if i.related_course:
                out.append(f"Related course: {i.related_course}")
        out += ["", "## Next steps"] + [f"{n}. {x}" for n, x in enumerate(r["gap_plan"].next_steps, 1)]
    out += ["", "---", f"Generated by CareerPilot · designed & built by {AUTHOR}"]
    return "\n".join(out)


# ================================================================== JOBS (H-1B split + tracker)
@st.cache_data(ttl=3600, show_spinner=False)
def _find_jobs(role: str, location: str):
    from careerpilot.jobs import search_split
    res = search_split(role, location)
    if not (res["h1b"] or res["other"]):
        raise LookupError("no results")  # not cached, so the next search tries again
    return res


def find_jobs(role: str, location: str):
    try:
        return _find_jobs(role, location)
    except Exception:
        return {"h1b": [], "other": [], "failed": True}


DEFAULT_SEARCH = ("Data Analyst", "New York, NY")


@st.cache_resource(ttl=3000)
def prewarm_jobs():
    """Start the default job search in the background so the Jobs page opens with results."""
    import threading
    threading.Thread(target=lambda: find_jobs(*DEFAULT_SEARCH), daemon=True).start()
    return True


prewarm_jobs()


STATUSES = ["Saved", "Applied", "Interview", "Offer", "Rejected"]


def save_job(job):
    if all(j["url"] != job["url"] for j in ss.saved):
        ss.saved.append({**job, "status": "Saved"})
        st.toast(f"Saved · {job['title']}", icon=":material/bookmark_added:")


def job_card(job, i, prefix):
    pill = {"sponsor": ("sp", "● H-1B likely"), "no": ("no", "● No sponsorship"),
            "unknown": ("un", "● Sponsorship unclear")}[job["sponsorship"]]
    hist = (f'<a class="lnk" href="{esc(job["h1b_history"])}" target="_blank" rel="noopener">H-1B history ↗</a>'
            if job.get("h1b_history") else "")
    d = job.get("days_ago")
    posted = ("" if d is None else f'<span class="pill un">{"Today" if d == 0 else "1 day ago" if d == 1 else f"{d} days ago"}</span>')
    st.markdown(f"""
<div class="job">
  <div class="jt">{esc(job['title'])}</div>
  <div class="jc">{esc(job['company'] or 'Company not listed')}{' · ' + esc(job['location']) if job['location'] else ''}</div>
  <div class="js">{esc((job.get('snippet') or '')[:180])}{'…' if len(job.get('snippet') or '') > 180 else ''}</div>
  <div class="row"><span class="pill {pill[0]}">{pill[1]}</span><span class="pill src">{job['source']}</span>{posted}
    <span class="pill un">{esc(job.get('reason') or '')}</span></div>
  <div class="row"><a class="lnk" href="{esc(job['url'])}" target="_blank" rel="noopener">View posting ↗</a>{hist}</div>
</div>""", unsafe_allow_html=True)
    saved = any(j["url"] == job["url"] for j in ss.saved)
    st.button("Saved ✓" if saved else "Save to tracker", key=f"{prefix}{i}", disabled=saved,
              on_click=save_job, args=(job,), icon=None if saved else ":material/bookmark_add:")


def page_jobs():
    st.markdown('<div class="page-h"><h2>Find jobs that <span class="grad">sponsor.</span></h2>'
                '<p>Fresh roles from 80+ company career pages and 7 job sites, checked against official H-1B records.</p></div>',
                unsafe_allow_html=True)
    with st.container(key="c_search"):
        with st.form("job_search", border=False):
            a, b, c = st.columns([2, 1.5, 1], vertical_alignment="bottom")
            role = a.text_input("Role", value=ss.get("q_role", "Data Analyst"), placeholder="e.g. Data Analyst")
            loc = b.text_input("Location", value=ss.get("q_loc", "New York, NY"), placeholder="City, state or Remote")
            go_search = c.form_submit_button("Search jobs", type="primary", width="stretch")
    st.markdown('<div class="note">Recent postings from company career pages (Greenhouse, Lever, Ashby), LinkedIn, Handshake, '
                'Indeed, Glassdoor, Built In, Wellfound and ZipRecruiter, newest first. Sponsorship = the posting’s own words, or the employer’s official USCIS '
                'H-1B approvals (FY2022–23).</div>', unsafe_allow_html=True)

    if go_search and role.strip():
        ss.q_role, ss.q_loc = role, loc
        with st.spinner("Searching career pages and job sites… this takes up to 30 seconds the first time."):
            ss.jobs = find_jobs(role.strip(), loc.strip())
    elif ss.jobs is None and "q_role" not in ss:
        with st.spinner("Loading the latest Data Analyst jobs in New York…"):
            ss.jobs = find_jobs(*DEFAULT_SEARCH)

    res = ss.jobs
    st.write("")
    if res and res.get("failed"):
        st.info("The job sites didn't answer this time. Please press Search jobs again in a few seconds.")
    if res:
        allj = res["h1b"] + res["other"]
        by_src = {}
        for j in allj:
            by_src[j["source"]] = by_src.get(j["source"], 0) + 1
        st.markdown(f'<div class="note"><b>{len(allj)} jobs</b> · ' + " · ".join(f"{k} {v}" for k, v in by_src.items())
                    + "</div>", unsafe_allow_html=True)
    tabs = st.tabs([f"H-1B sponsors ({len(res['h1b']) if res else 0})", f"Unknown ({len(res['other']) if res else 0})",
                    f"My tracker ({len(ss.saved)})"])
    for tab, key in zip(tabs[:2], ("h1b", "other")):
        with tab:
            if not res:
                st.markdown('<div class="note">Search a role to see listings.</div>', unsafe_allow_html=True)
                continue
            items = res[key]
            if not items:
                st.markdown('<div class="note">Nothing here for this search. Try a broader role or another city.</div>',
                            unsafe_allow_html=True)
            cols = st.columns(2, gap="medium")
            for i, job in enumerate(items):
                with cols[i % 2]:
                    job_card(job, i, key)
    with tabs[2]:
        if not ss.saved:
            st.markdown('<div class="note">Save postings here and track them from Saved to Offer.</div>',
                        unsafe_allow_html=True)
        for i, job in enumerate(ss.saved):
            with st.container(border=True):
                t, sel, rm = st.columns([3, 1.2, 0.5], vertical_alignment="center")
                t.markdown(f'<div class="trk"><div><b>{esc(job["title"])}</b><br><span>{esc(job["company"])} · '
                           f'{job["source"]} · <a class="lnk" href="{esc(job["url"])}" target="_blank">open ↗</a></span></div></div>',
                           unsafe_allow_html=True)
                job["status"] = sel.selectbox("Status", STATUSES, index=STATUSES.index(job["status"]),
                                              key=f"st{i}_{job['url']}", label_visibility="collapsed")
                if rm.button("", key=f"rm{i}", icon=":material/delete:", help="Remove"):
                    ss.saved.pop(i)
                    st.rerun()
        if ss.saved:
            import csv, io
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(["Title", "Company", "Location", "Source", "H-1B", "Status", "URL"])
            for j in ss.saved:
                w.writerow([j["title"], j["company"], j["location"], j["source"], j["reason"], j["status"], j["url"]])
            st.download_button("Export tracker (CSV)", buf.getvalue(), file_name="CareerPilot_tracker.csv",
                               mime="text/csv", icon=":material/download:")


# ================================================================== COACH
EXAMPLES = ["Find data analyst jobs in New York that sponsor H-1B", "Research Wegmans before my interview",
            "Which of my projects best shows Python skills?", "Interview questions for a business analyst role"]


def ask(q):
    if not ss.pending:  # ignore extra clicks while an answer is in progress
        ss.pending = q


def show_steps(steps):
    if steps:
        with st.expander(f"{len(steps)} tool call{'s' if len(steps) > 1 else ''}"):
            for name, args, out in steps:
                st.markdown(f"**{name}** `{args}`")
                st.code(out, language=None)


def page_coach():
    st.markdown('<div class="page-h"><h2>Your career <span class="grad">coach.</span></h2>'
                '<p>Live job search, company research and interview prep.</p></div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([0.12, 1, 0.12])
    with mid, st.container(key="c_chat"):
        busy = bool(ss.pending)
        if not ss.chat and not busy:
            st.markdown(f'<div class="empty"><span class="em-logo">{LOGO.format(s=46, k="e")}</span>'
                        '<b>How can I help?</b>Try one of these:</div>', unsafe_allow_html=True)
            cols = st.columns(2)
            for i, ex in enumerate(EXAMPLES):
                cols[i % 2].button(ex, key=f"ex{i}", width="stretch", on_click=ask, args=(ex,))
        else:
            box = st.container(height=480, key="chatbox", border=False)
            with box:
                for msg in ss.chat:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])
                        show_steps(msg.get("steps"))
                if busy:
                    with st.chat_message("user"):
                        st.markdown(ss.pending)
                    with st.chat_message("assistant"):
                        holder = st.empty()
                        holder.markdown('<div class="typing"><i></i><i></i><i></i></div>', unsafe_allow_html=True)
            scroll_to(".st-key-chatbox")
        typed = st.chat_input("Ask anything about your job search…", disabled=busy)
        if typed:
            ask(typed)
            st.rerun()
        if busy:
            q = ss.pending
            if not READY:
                answer, steps = OFFLINE, []
            elif not spend_ok():
                answer, steps = LIMIT_MSG, []
            else:
                from careerpilot.coach import ask_coach
                try:
                    try:
                        answer, steps = ask_coach(q, ss.chat, ss.resume_text)
                    except Exception as e:
                        if not is_transient(e):
                            raise
                        reset_llm()  # dropped connection: one fresh retry
                        answer, steps = ask_coach(q, ss.chat, ss.resume_text)
                except Exception as e:
                    answer, steps = "Sorry — " + friendly_error(e)[0].lower() + friendly_error(e)[1:], []
            ss.chat += [{"role": "user", "content": q}, {"role": "assistant", "content": answer, "steps": steps}]
            ss.pending = None
            st.rerun()

        if ss.chat and not busy:
            if st.button("New conversation"):
                ss.chat = []
                st.rerun()
    if not ss.resume_text:
        st.caption("Tip: load your resume on the Job Match page so the coach can use it.")


# ================================================================== HOW IT WORKS
def page_how():
    st.markdown('<div class="page-h"><h2>Under the <span class="grad">hood.</span></h2>'
                '<p>An agent built with LangGraph, RAG, reflection and MCP.</p></div>', unsafe_allow_html=True)
    from careerpilot.workflow import GRAPH
    g = GRAPH.get_graph()
    dot = ['digraph G { rankdir=LR; bgcolor="transparent"; pad=0.25; nodesep=0.45; ranksep=0.55; '
           f'node [shape=box, style="rounded,filled", fillcolor="{PAL["grey"]}", color="{PAL["line"]}", fontcolor="{PAL["ink"]}", '
           f'fontname="Helvetica", fontsize=12, margin="0.28,0.14"]; edge [color="{PAL["mute"]}", arrowsize=0.7, penwidth=1.2]; '
           f'"__start__" [label="start", shape=circle, fillcolor="{PAL["blue"]}", color="{PAL["blue"]}", fontcolor="#ffffff", fontsize=10]; '
           f'"__end__" [label="end", shape=circle, fillcolor="{PAL["ink"]}", color="{PAL["ink"]}", fontcolor="{PAL["bg"]}", fontsize=10];']
    for e in g.edges:
        dot.append(f'"{e.source}" -> "{e.target}"' + (' [style=dashed, color="#8b5cf6"]' if e.conditional else "") + ";")
    dot.append("}")
    with st.container(key="c_graph"):
        st.markdown('<div class="card-k">Job Match workflow</div><div class="card-t">Decide, write, verify.</div>',
                    unsafe_allow_html=True)
        st.graphviz_chart("\n".join(dot), width="stretch")
        st.caption("Dashed purple arrows are decisions. Writer ↔ critic is the reflection loop.")

    st.write("")
    with st.container(key="band2"):
        st.markdown('<div class="sec-h">Built on the course.</div><div class="sec-p">CIS438 concepts, working together in one product.</div>',
                    unsafe_allow_html=True)
        items = [("Streamlit", "Web app"), ("LLM inference", "OpenAI · Ollama"), ("Structured output", "Pydantic"),
                 ("Open data", "USCIS H-1B hub"),
                 ("RAG", "Chroma + embeddings"), ("LangGraph", "Nodes · edges · loop"), ("Router", "Apply or learn"),
                 ("Reflection", "Critic rewrites"), ("ReAct agent", "Career coach"), ("MCP", "Own FastMCP server"),
                 ("Guardrails", "PII · injection")]
        st.markdown('<div class="concepts">' + "".join(f'<div class="cpt"><b>{a}</b><span>{b}</span></div>' for a, b in items)
                    + "</div>", unsafe_allow_html=True)
        st.write("")
        st.caption(f"Model: {llm_cfg.model_name()} · Knowledge base: {', '.join(rag.knowledge_sources()) or 'empty'}")
        with st.expander("Admin"):
            if st.button("Rebuild knowledge base"):
                with st.spinner("Embedding…"):
                    rag.get_knowledge_store(rebuild=True)
                st.success("Rebuilt.")


try:
    {"match": page_match, "jobs": page_jobs, "coach": page_coach, "how": page_how}.get(ss.page, page_match)()
except Exception as _e:  # Streamlit's own rerun/stop signals are not Exceptions, so they pass through
    import logging
    logging.getLogger("careerpilot").exception("page error")
    st.error("Something unexpected happened on this page. " + friendly_error(_e))
    if st.button("Reset this page", icon=":material/refresh:"):
        for k in ("result", "pending", "jobs"):
            ss[k] = None
        st.rerun()

if ss.scroll:
    scroll_to(ss.scroll)
    ss.scroll = None

# ================================================================== contact (corporate footer)
LINK_ICONS = {
    "in": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>',
    "gh": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 8l-4 4 4 4M16 8l4 4-4 4M14 5l-4 14"/></svg>',
    "web": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>',
    "mail": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/></svg>',
}
CONTACTS = [("linkedin.png", "LinkedIn", "abdur-rehman-ahmed", "https://www.linkedin.com/in/abdur-rehman-ahmed"),
            ("github.png", "GitHub", "Projects", "https://github.com/abdur-reh-man/Projects/blob/main/README.md"),
            ("portfolio.png", "Portfolio", "abdur-reh-man.github.io", "https://abdur-reh-man.github.io/Abdur-Rehman-Portfolio/"),
            ("gmail.svg", "Email", "abdurrehmanmujadad@gmail.com", "mailto:abdurrehmanmujadad@gmail.com")]
FALLBACK_ICON = {"linkedin.png": "in", "github.png": "gh", "portfolio.png": "web", "gmail.svg": "mail"}


@st.cache_data
def logo_src(name: str) -> str:
    """Embed a logo from assets/ as a data URI (falls back to a simple line icon)."""
    import base64
    path = ROOT / "assets" / name
    if not path.exists():
        return ""
    mime = "image/svg+xml" if name.endswith(".svg") else "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def contact_icon(name: str) -> str:
    src = logo_src(name)
    return f'<img src="{src}" alt="">' if src else LINK_ICONS[FALLBACK_ICON[name]]


with st.container(key="contact"):
    links = "".join(f'<a class="cl" href="{url}" target="_blank" rel="noopener"><div class="i">{contact_icon(ic)}</div>'
                    f'<div><b>{name}</b><span>{esc(sub)}</span></div></a>' for ic, name, sub, url in CONTACTS)
    st.markdown(f"""
<div class="ct">
  <div><h3>Let’s <span class="grad">connect.</span></h3>
    <div class="who"><b>{AUTHOR}</b><br>MS Business Analytics · Simon Business School, University of Rochester<br>
    Rochester, NY</div></div>
  <div class="links">{links}</div>
</div>
<div class="legal">
  <div class="l">{LOGO.format(s=18, k="f")}<span>© 2026 CareerPilot · Designed &amp; built by {AUTHOR}</span></div>
  <div>CIS438 Agentic AI · Capstone · Sponsorship data: USCIS H-1B Employer Data Hub</div>
</div>""", unsafe_allow_html=True)
