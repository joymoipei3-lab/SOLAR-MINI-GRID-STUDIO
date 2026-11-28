"""
ui.py - Visual design: CSS, hero banner, cards, system schematic, chart styling.
NOTE: HTML strings are built without blank lines or leading indentation,
because Markdown would otherwise turn them into code blocks.
"""
from html import escape

NAVY, AMBER, ORANGE, TEAL, GREY = "#0B1F3A", "#F5A524", "#E8590C", "#0E9F8E", "#6B7280"
PALETTE = [ORANGE, NAVY, AMBER, TEAL, "#7C3AED", "#DB2777", "#2563EB", "#84CC16"]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, .stApp, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: #FBF9F4; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.2rem; max-width: 1250px; }
section[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #EEE7D8; }
section[data-testid="stSidebar"] h2 { color: #0B1F3A; font-size: 1.15rem; }

.hero { position: relative; overflow: hidden; border-radius: 22px; padding: 2.4rem 2.6rem; color: #fff;
  background: radial-gradient(circle at 88% 18%, rgba(245,165,36,.65) 0, rgba(245,165,36,0) 34%),
              linear-gradient(135deg, #0B1F3A 0%, #16356B 100%);
  box-shadow: 0 12px 34px rgba(11,31,58,.22); }
.hero .sun { position:absolute; right:-40px; top:-40px; width:210px; height:210px; border-radius:50%;
  background: radial-gradient(circle, #FFD27A 0%, #F5A524 45%, rgba(232,89,12,0) 70%); opacity:.9; }
.hero h1 { color:#fff !important; font-size: 2.35rem; font-weight: 800; margin: 0; padding: 0; line-height:1.15; position:relative; }
.hero p { color: #D6E0F2; font-size: 1.02rem; margin: .6rem 0 1rem; max-width: 640px; position:relative; }
.chip { display:inline-block; padding:.25rem .75rem; border-radius:999px; background:rgba(255,255,255,.13);
  border:1px solid rgba(255,255,255,.28); font-size:.78rem; margin:.15rem .35rem .15rem 0; position:relative; }

.sec { display:flex; align-items:center; gap:.85rem; margin: 2.2rem 0 .9rem; }
.sec .num { min-width:2.2rem; height:2.2rem; border-radius:50%; color:#fff; font-weight:700;
  background: linear-gradient(135deg,#F5A524,#E8590C); display:flex; align-items:center; justify-content:center;
  box-shadow: 0 4px 10px rgba(232,89,12,.35); }
.sec h2 { margin:0; padding:0; font-size:1.5rem; color:#0B1F3A; font-weight:700; }
.sec p { margin:0; color:#6B7280; font-size:.9rem; }

.card { background:#fff; border:1px solid #EEE7D8; border-radius:16px; padding:1.05rem 1.2rem;
  box-shadow: 0 2px 12px rgba(11,31,58,.06); border-top:4px solid #F5A524; margin-bottom:.8rem; }
.card .ico { font-size:1.35rem; }
.card .lbl { font-size:.74rem; text-transform:uppercase; letter-spacing:.07em; color:#6B7280; font-weight:600; margin-top:.1rem; }
.card .val { font-size:1.7rem; font-weight:800; color:#0B1F3A; line-height:1.2; }
.card .sub { font-size:.82rem; color:#6B7280; margin-top:.1rem; }
.card.navy { border-top-color:#0B1F3A; } .card.teal { border-top-color:#0E9F8E; } .card.orange { border-top-color:#E8590C; }

.flow { display:flex; align-items:stretch; gap:.5rem; flex-wrap:wrap; justify-content:center; margin:.5rem 0 1rem; }
.node { flex:1 1 150px; background:#fff; border:1px solid #EEE7D8; border-radius:16px; padding:1rem .8rem; text-align:center;
  box-shadow: 0 2px 12px rgba(11,31,58,.06); }
.node .ico { font-size:1.8rem; } .node .t { font-weight:700; color:#0B1F3A; margin-top:.2rem; }
.node .v { font-size:1.15rem; font-weight:800; color:#E8590C; } .node .s { font-size:.78rem; color:#6B7280; }
.arrow { align-self:center; font-size:1.7rem; color:#F5A524; font-weight:800; }

.note { background:#FFF7E6; border-left:4px solid #F5A524; padding:.8rem 1rem; border-radius:8px; color:#5B4A1F; font-size:.9rem; margin:.5rem 0 1rem; }
.verdict { border-radius:14px; padding:.9rem 1.1rem; font-weight:600; margin:.4rem 0 1rem; }
.verdict.ok { background:#E7F8F4; color:#0A6B5F; border:1px solid #BFE9E1; }
.verdict.warn { background:#FFF1E6; color:#9A3B06; border:1px solid #F9D1B0; }

.stButton > button { border-radius:12px; font-weight:600; border:1px solid #E8DFC9; padding:.55rem 1.2rem; transition: all .15s; }
.stButton > button:hover { border-color:#E8590C; color:#E8590C; transform: translateY(-1px); }
.stButton > button[kind="primary"] { background: linear-gradient(135deg,#F5A524,#E8590C); border:none; color:#fff; box-shadow:0 6px 16px rgba(232,89,12,.30); }
.stButton > button[kind="primary"]:hover { color:#fff; box-shadow:0 8px 20px rgba(232,89,12,.42); }
.stTabs [data-baseweb="tab-list"] { gap:.3rem; border-bottom:1px solid #EEE7D8; }
.stTabs [data-baseweb="tab"] { border-radius:10px 10px 0 0; padding:.55rem 1rem; font-weight:600; }
div[data-testid="stDataFrame"], div[data-testid="stDataEditor"] { border-radius:12px; overflow:hidden; border:1px solid #EEE7D8; }
div[data-testid="stFileUploader"] section { border-radius:14px; border:2px dashed #F5A524; background:#FFFDF8; }
.footer { text-align:center; color:#9CA3AF; font-size:.8rem; margin:2.5rem 0 1rem; }
</style>
"""


def hero():
    chips = ["NASA POWER solar data", "Photo-based appliance detection", "Hourly reliability simulation",
             "LCOE vs diesel", "AI design explainer"]
    return ('<div class="hero"><div class="sun"></div>'
            '<h1>Solar Mini-Grid Sizing Studio</h1>'
            '<p>Photograph the appliances, pick the site, and get a complete, explained '
            'mini-grid design: sizing, reliability and cost.</p>'
            + "".join(f'<span class="chip">{escape(c)}</span>' for c in chips) + '</div>')


def section(n, title, subtitle=""):
    return (f'<div class="sec"><div class="num">{n}</div><div><h2>{escape(title)}</h2>'
            f'<p>{escape(subtitle)}</p></div></div>')


def card(icon, label, value, sub="", tone=""):
    return (f'<div class="card {tone}"><div class="ico">{icon}</div>'
            f'<div class="lbl">{escape(label)}</div><div class="val">{escape(str(value))}</div>'
            f'<div class="sub">{escape(str(sub))}</div></div>')


def note(text):
    return f'<div class="note">{text}</div>'


def verdict(ok, text):
    return f'<div class="verdict {"ok" if ok else "warn"}">{escape(text)}</div>'


def schematic(r):
    def node(ico, t, v, s):
        return (f'<div class="node"><div class="ico">{ico}</div><div class="t">{escape(t)}</div>'
                f'<div class="v">{escape(v)}</div><div class="s">{escape(s)}</div></div>')
    arrow = '<div class="arrow">&#10140;</div>'
    parts = [
        node("☀️", "PV array", f"{r['number_of_panels']} x {r['panel_rating']} W", f"{r['actual_pv_capacity'] / 1000:.2f} kWp"),
        node("🎛️", "Charge controller", f"{r['controller']:.0f} A", f"MPPT, {r['voltage']} V bus"),
        node("🔋", "Battery bank", f"{r['battery_wh'] / 1000:.1f} kWh", f"{r['battery_ah']:.0f} Ah @ {r['voltage']} V"),
        node("🔌", "Inverter", f"{r['inverter'] / 1000:.2f} kW", "continuous rating"),
        node("🏘️", "Community load", f"{r['daily_energy'] / 1000:.1f} kWh/day", f"peak {r['peak_load'] / 1000:.2f} kW"),
    ]
    return '<div class="flow">' + arrow.join(parts) + '</div>'


def style_fig(fig, height=360, legend=True):
    fig.update_layout(
        template="plotly_white", height=height,
        font=dict(family="Inter, sans-serif", size=12, color="#1F2937"),
        margin=dict(l=10, r=10, t=40, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        showlegend=legend, legend=dict(orientation="h", y=-0.18),
        title=dict(font=dict(size=15, color=NAVY)),
    )
    return fig
