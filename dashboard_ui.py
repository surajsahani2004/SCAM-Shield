"""Shared styling and Plotly components for SCAM-Shield."""
import plotly.graph_objects as go
import streamlit as st

CYAN = "#59dafa"
GREEN = "#44e4b5"
AMBER = "#ffc375"
MUTED = "#a9bfd6"

STYLES = """
<style>
.stMainBlockContainer {max-width: 86rem; padding-top: 3.5rem; padding-bottom: 3rem;}
[data-testid="stSidebar"] {border-right: 1px solid #263e58;}
[data-testid="stSidebarHeader"] {padding-bottom: .35rem;}
[data-testid="stSidebar"] [role="radiogroup"] {gap: .35rem;}
[data-testid="stSidebar"] label[data-baseweb="radio"] {padding: .45rem .35rem;}
[data-testid="stMetric"] {
    background: #102139; border-color: #263e58; border-radius: .75rem;
}
[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums;}
[data-testid="stMetricLabel"] p {white-space: normal;}
.shield-brand {display:flex; align-items:center; gap:.65rem; font-weight:750; font-size:1.2rem;}
.shield-mark {
    display:inline-grid; place-items:center; flex:none; width:2.25rem; height:2.55rem;
    padding-bottom:.22rem; color:#081324; font-size:1.25rem; font-weight:900;
    background:linear-gradient(145deg,#59dafa,#44e4b5);
    clip-path:polygon(50% 0,96% 17%,90% 62%,76% 81%,50% 100%,24% 81%,10% 62%,4% 17%);
}
.shield-hero {
    position:relative; overflow:hidden; padding:clamp(1.4rem, 4vw, 3.4rem);
    border:1px solid #2b526b; border-radius:1.2rem; margin-bottom:.55rem;
    background:radial-gradient(ellipse at 85% 10%,#13475a 0%,transparent 58%),
               linear-gradient(115deg,#102139,#0b1a30);
}
.shield-hero h1 {font-size:clamp(2rem,5vw,3.7rem); line-height:1.08; letter-spacing:-.045em;
    max-width:52rem; padding:.9rem 0 .55rem; position:relative;}
.shield-hero p {max-width:42rem; color:#bad0e8; margin:0; font-size:1.05rem; position:relative;}
.shield-hero .shield-brand {color:#87ecf8; position:relative;}
.shield-hero::after {
    content:""; position:absolute; inset:0 0 0 auto; width:43%; pointer-events:none;
    background-image:linear-gradient(#85deee15 1px,transparent 1px),
                     linear-gradient(90deg,#85deee15 1px,transparent 1px);
    background-size:2rem 2rem; mask-image:linear-gradient(90deg,transparent,#000);
}
@media (max-width: 640px) {
    .stMainBlockContainer {padding-left:1rem; padding-right:1rem; padding-top:2.9rem;}
    .shield-hero::after {width:70%; opacity:.55;}
    .st-key-home_kpis [data-testid="stHorizontalBlock"] {
        display:grid !important; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:.65rem;
    }
    .st-key-home_kpis [data-testid="stColumn"] {width:100%; min-width:0;}
}
</style>
"""

BRAND = '<div class="shield-brand"><span class="shield-mark" aria-hidden="true">✓</span>SCAM-Shield</div>'


def configure():
    st.set_page_config(page_title="SCAM-Shield", page_icon="🛡️", layout="wide")
    st.html(STYLES)


def hero():
    st.markdown(
        f'<div class="shield-hero">{BRAND}'
        '<h1>Student cyber-risk dashboard</h1>'
        '<p>Assess your payment habits, practise spotting UPI scams, '
        'and explore the findings from the student survey.</p></div>',
        unsafe_allow_html=True,
    )


def show_chart(fig, key, description, *, height=330):
    fig.update_layout(
        height=height, margin=dict(l=12, r=20, t=16, b=14),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e8f2ff", size=13),
        xaxis=dict(gridcolor="#263e58", automargin=True),
        yaxis=dict(gridcolor="#263e58", automargin=True),
        legend=dict(orientation="h", y=1.12),
    )
    st.plotly_chart(fig, theme=None, width="stretch", key=key, alt=description,
                    config={"displaylogo": False, "scrollZoom": False})


def probability_gauge(probability):
    high = 100 * probability
    fig = go.Figure(go.Pie(
        values=[high, 100 - high, 100], labels=["High Risk", "Low Risk", ""],
        marker_colors=[CYAN, "#263e58", "rgba(0,0,0,0)"],
        hole=0.76, sort=False, direction="clockwise", rotation=270,
        textinfo="none", showlegend=False, hoverinfo=["label", "label", "skip"],
        hovertemplate=["%{label}: %{value:.1f}%<extra></extra>"] * 2 + [None],
    ))
    fig.add_annotation(text=f"{high:.1f}%", x=0.5, y=0.56, xref="paper", yref="paper",
                       showarrow=False, font_size=31)
    show_chart(fig, "probability_gauge",
               f"Estimated probability of the CVI-defined High Risk class: {high:.1f}%.",
               height=245)


def horizontal_bars(labels, values, *, color=CYAN, axis="Respondents", percent=False):
    fig = go.Figure(go.Bar(
        x=list(values), y=list(labels), orientation="h", marker_color=color,
        hovertemplate="%{y}<br>%{x:.1f}%<extra></extra>" if percent else "%{y}<br>%{x}<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(title_text=axis, rangemode="tozero", range=[0, 100] if percent else None,
                     ticksuffix="%" if percent else None, dtick=None if percent else 1)
    return fig
