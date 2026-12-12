"""Shared look and feel: palette, page header, KPI cards, status pills. Owner: Jerish."""
import streamlit as st

NAVY, JADE, SAFFRON, CRIMSON, MAUVE = "#24315E", "#1E9E78", "#E39A1B", "#C0392B", "#7A5C99"
INK, MUTED, LINE, SOFT = "#1C2233", "#6B7280", "#E3E6EE", "#F4F5F9"
RISK_COLORS = {"High": CRIMSON, "Medium": SAFFRON, "Low": JADE}
ACTION_COLORS = {"Inspect now": CRIMSON, "Schedule in window": SAFFRON, "Monitor": JADE}
ACTION_ICONS = {"Inspect now": ":material/error:", "Schedule in window": ":material/event:",
                "Monitor": ":material/check_circle:"}

_CSS = f"""
<style>
/* ---------- top bar: navy, centred menu ---------- */
header[data-testid="stHeader"] {{background: {NAVY}; height: 3.75rem; box-shadow: 0 2px 10px rgba(20,28,60,0.18);}}
[data-testid="stTopNav"] {{position: absolute; left: 50%; transform: translateX(-50%); justify-content: center;}}
[data-testid="stTopNavLink"], [data-testid="stTopNavLink"] * {{color: #E6E9F4 !important;}}
[data-testid="stTopNavLink"] {{border-radius: 8px; padding: 0.15rem 0.35rem;}}
[data-testid="stTopNavLink"]:hover {{background: rgba(255,255,255,0.10);}}
[data-testid="stTopNavLink"][aria-current="page"], [data-testid="stTopNavLink"][aria-selected="true"]
  {{background: rgba(255,255,255,0.16);}}
[data-testid="stTopNavLink"][aria-current="page"] *, [data-testid="stTopNavLink"][aria-selected="true"] * {{color: #FFFFFF !important; font-weight: 600;}}
[data-testid="stToolbar"] button, [data-testid="stToolbar"] svg, [data-testid="stToolbar"] span {{color: #E6E9F4 !important; fill: #E6E9F4;}}
[data-testid="stHeaderLogo"] {{height: 2.1rem; max-width: 260px;}}

/* ---------- page ---------- */
.block-container {{padding-top: 5.2rem; padding-bottom: 3rem; max-width: 1240px;}}
h1, h2, h3 {{color: {INK}; letter-spacing: -0.01em;}}
.page-eyebrow {{color: {MAUVE}; font-size: 0.78rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase;}}
.page-title {{font-size: 2rem; font-weight: 750; color: {NAVY}; margin: 0.1rem 0 0 0;}}
.page-sub {{color: {MUTED}; font-size: 1rem; margin: 0.4rem 0 1.4rem 0; max-width: 760px;}}

/* hero banner: the one thing to look at first */
.hero {{background: linear-gradient(115deg, {NAVY} 0%, #33427E 55%, {MAUVE} 100%); color: #fff;
        border-radius: 18px; padding: 2rem 2.2rem; margin-bottom: 1.2rem; box-shadow: 0 10px 30px rgba(36,49,94,0.20);}}
.hero .eyebrow {{font-size: 0.78rem; letter-spacing: 0.12em; text-transform: uppercase; opacity: 0.8; font-weight: 700;}}
.hero .headline {{font-size: 2.4rem; font-weight: 800; line-height: 1.15; margin: 0.4rem 0 0.4rem 0;}}
.hero .headline .num {{color: #FFD27A;}}
.hero .sub {{font-size: 1.05rem; opacity: 0.9; max-width: 820px;}}
.hero .chips {{margin-top: 1.1rem;}}
.hero .chip {{display: inline-block; background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.22);
             border-radius: 999px; padding: 0.3rem 0.8rem; margin: 0 0.4rem 0.4rem 0; font-size: 0.88rem;}}
.hero .chip b {{color: #fff;}}

/* KPI cards: tinted with their meaning colour */
.kpi {{border-radius: 14px; padding: 1.05rem 1.2rem; height: 100%; border: 1px solid {LINE};
       background: color-mix(in srgb, var(--accent, {NAVY}) 6%, #ffffff);}}
.kpi .label {{color: color-mix(in srgb, var(--accent, {NAVY}) 75%, #000); font-size: 0.78rem; font-weight: 700;
             text-transform: uppercase; letter-spacing: 0.06em;}}
.kpi .value {{font-size: 2.1rem; font-weight: 800; color: var(--accent, {INK}); line-height: 1.15; margin-top: 0.3rem;}}
.kpi .note {{color: {MUTED}; font-size: 0.86rem; margin-top: 0.35rem;}}
.kpi.accent {{border-left: 5px solid var(--accent);}}

.pill {{display: inline-block; padding: 0.22rem 0.7rem; border-radius: 999px; font-size: 0.82rem; font-weight: 700;
        color: var(--c); background: color-mix(in srgb, var(--c) 14%, #ffffff); border: 1px solid color-mix(in srgb, var(--c) 35%, #ffffff);}}
.section {{display: flex; align-items: center; gap: 0.55rem; font-size: 1.08rem; font-weight: 700; color: {NAVY};
           margin: 1.8rem 0 0.7rem 0;}}
.section::before {{content: ""; width: 4px; height: 1.1rem; border-radius: 4px; background: {MAUVE};}}
.note {{color: {MUTED}; font-size: 0.86rem;}}
.summary {{background: color-mix(in srgb, {NAVY} 5%, #ffffff); border: 1px solid {LINE}; border-left: 5px solid var(--c, {NAVY});
           border-radius: 14px; padding: 1.1rem 1.3rem; color: {INK}; line-height: 1.7; font-size: 1.02rem;}}
[data-testid="stPageLink"] a {{background: #fff; border: 1px solid {LINE}; border-radius: 10px; padding: 0.45rem 0.9rem;}}
[data-testid="stPageLink"] a:hover {{border-color: {NAVY}; background: color-mix(in srgb, {NAVY} 5%, #fff);}}
</style>
"""


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(f'<div class="page-eyebrow">{eyebrow}</div><div class="page-title">{title}</div>'
                f'<div class="page-sub">{subtitle}</div>', unsafe_allow_html=True)


def section(title: str) -> None:
    st.markdown(f'<div class="section">{title}</div>', unsafe_allow_html=True)


def kpi(col, label: str, value: str, note: str = "", accent: str | None = None) -> None:
    cls, style = ("kpi accent", f' style="--accent:{accent}"') if accent else ("kpi", "")
    col.markdown(f'<div class="{cls}"{style}><div class="label">{label}</div><div class="value">{value}</div>'
                 f'<div class="note">{note}</div></div>', unsafe_allow_html=True)


def pill(action: str) -> str:
    return f'<span class="pill" style="--c:{ACTION_COLORS.get(action, NAVY)}">{action}</span>'


def note(text: str) -> None:
    st.markdown(f'<div class="note">{text}</div>', unsafe_allow_html=True)


ACTION_TINTS = {"Inspect now": "#FBEAE8", "Schedule in window": "#FDF2DF", "Monitor": "#E4F4EE"}
RISK_TINTS = {"High": "#FBEAE8", "Medium": "#FDF2DF", "Low": "#E4F4EE"}


def style_actions(df, column: str = "Action"):
    """Colour-coded action badges in a table (pandas Styler, supported by st.dataframe)."""
    return df.style.map(lambda v: f"color: {ACTION_COLORS.get(v, INK)}; background-color: {ACTION_TINTS.get(v, '#fff')}; "
                                  "font-weight: 700", subset=[column])


def hero(eyebrow: str, headline_html: str, sub: str, chips: list[str]) -> None:
    chip_html = "".join(f'<span class="chip">{c}</span>' for c in chips)
    st.markdown(f'<div class="hero"><div class="eyebrow">{eyebrow}</div><div class="headline">{headline_html}</div>'
                f'<div class="sub">{sub}</div><div class="chips">{chip_html}</div></div>', unsafe_allow_html=True)
