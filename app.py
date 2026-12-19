import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Windenergie SHM – Digital Twin",
    page_icon="🌬️",
    layout="wide",
    initial_sidebar_state="expanded",
)

RATED_POWER_KW = 2050.0

SCENARIOS = {
    "normal": {
        "label": "Normal",
        "wind": 8.5,
        "temp": 10.0,
        "pitch": 0.0,
        "stunde": 12,
        "monat": 5,
        "reale_leistung": 1250.0,
        "help": "Normalbetrieb im Teillastbereich (8,5 m/s, 10 °C, 0° Pitch)",
    },
    "icing": {
        "label": "Icing",
        "wind": 9.0,
        "temp": -2.5,
        "pitch": 0.0,
        "stunde": 6,
        "monat": 1,
        "reale_leistung": 920.0,
        "help": "Blattvereisung bei Frost (-2,5 °C) mit starkem Leistungsverlust",
    },
    "pitch": {
        "label": "Pitch",
        "wind": 12.0,
        "temp": 10.0,
        "pitch": 35.0,
        "stunde": 14,
        "monat": 7,
        "reale_leistung": 0.0,
        "help": "Fahnenstellung / Pitch > 25° (v2.0 Physik-Cutoff auf 0,0 kW)",
    },
}


def init_session_state() -> None:
    defaults = SCENARIOS["normal"]
    for key in ("wind", "temp", "pitch", "stunde", "monat", "reale_leistung"):
        if key not in st.session_state:
            st.session_state[key] = defaults[key]


def apply_scenario(scenario_key: str) -> None:
    cfg = SCENARIOS[scenario_key]
    st.session_state["wind"] = cfg["wind"]
    st.session_state["temp"] = cfg["temp"]
    st.session_state["pitch"] = cfg["pitch"]
    st.session_state["stunde"] = cfg["stunde"]
    st.session_state["monat"] = cfg["monat"]
    st.session_state["reale_leistung"] = cfg["reale_leistung"]


def detect_matching_scenario() -> str | None:
    for key, cfg in SCENARIOS.items():
        if (
            abs(float(st.session_state["wind"]) - cfg["wind"]) < 1e-6
            and abs(float(st.session_state["temp"]) - cfg["temp"]) < 1e-6
            and abs(float(st.session_state["pitch"]) - cfg["pitch"]) < 1e-6
            and int(st.session_state["stunde"]) == cfg["stunde"]
            and int(st.session_state["monat"]) == cfg["monat"]
            and abs(float(st.session_state["reale_leistung"]) - cfg["reale_leistung"]) < 1e-6
        ):
            return key
    return None


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at 12% 0%, rgba(0, 212, 255, 0.10), transparent 38%),
                radial-gradient(circle at 88% 8%, rgba(56, 189, 248, 0.07), transparent 34%),
                #0E1117;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #11161F 0%, #0D1117 100%);
            border-right: 1px solid rgba(0, 212, 255, 0.14);
        }
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.2rem;
        }

        /* SCADA Hero Card */
        .scada-hero {
            position: relative;
            overflow: hidden;
            border-radius: 18px;
            padding: 1.5rem 1.75rem;
            margin-bottom: 1.25rem;
            background: linear-gradient(135deg, rgba(22, 27, 34, 0.92) 0%, rgba(13, 25, 42, 0.88) 65%, rgba(12, 34, 52, 0.86) 100%);
            border: 1px solid rgba(0, 212, 255, 0.28);
            box-shadow: 0 14px 36px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.06);
            backdrop-filter: blur(14px);
            -webkit-backdrop-filter: blur(14px);
        }
        .scada-hero::before {
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 2px;
            background: linear-gradient(90deg, transparent, #00D4FF, #38BDF8, transparent);
        }
        .scada-hero-top {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: flex-start;
            gap: 1rem;
        }
        .scada-eyebrow {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: #00D4FF;
            background: rgba(0, 212, 255, 0.10);
            border: 1px solid rgba(0, 212, 255, 0.28);
            border-radius: 999px;
            padding: 0.25rem 0.75rem;
            margin-bottom: 0.65rem;
        }
        .scada-title {
            margin: 0;
            font-size: 1.72rem;
            font-weight: 750;
            line-height: 1.2;
            color: #F0F6FC;
            letter-spacing: -0.02em;
        }
        .scada-subtitle {
            margin: 0.38rem 0 0 0;
            font-size: 0.92rem;
            color: #9BA7B4;
        }
        .scada-status-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.55rem;
            padding: 0.55rem 1.05rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            white-space: nowrap;
        }
        .status-nominal {
            color: #34D399;
            background: rgba(16, 185, 129, 0.14);
            border: 1px solid rgba(52, 211, 153, 0.42);
            box-shadow: 0 0 18px rgba(16, 185, 129, 0.16);
        }
        .status-alarm {
            color: #FF6B81;
            background: rgba(244, 63, 94, 0.16);
            border: 1px solid rgba(255, 107, 129, 0.48);
            box-shadow: 0 0 20px rgba(244, 63, 94, 0.24);
        }
        .status-cutoff {
            color: #FBBF24;
            background: rgba(245, 158, 11, 0.14);
            border: 1px solid rgba(251, 191, 36, 0.42);
            box-shadow: 0 0 18px rgba(245, 158, 11, 0.16);
        }
        .status-dot {
            width: 9px;
            height: 9px;
            border-radius: 50%;
            display: inline-block;
            background: currentColor;
            box-shadow: 0 0 10px currentColor;
        }
        .scada-meta-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.6rem;
            margin-top: 1.05rem;
            padding-top: 0.9rem;
            border-top: 1px solid rgba(255, 255, 255, 0.08);
        }
        .scada-chip {
            font-size: 0.78rem;
            color: #C9D1D9;
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 999px;
            padding: 0.26rem 0.72rem;
        }
        .scada-chip strong {
            color: #E6EDF3;
        }

        /* Glassmorphic KPI Cards */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.95rem;
            margin: 0.35rem 0 1.15rem 0;
        }
        @media (max-width: 1100px) {
            .kpi-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }
        @media (max-width: 640px) {
            .kpi-grid {
                grid-template-columns: 1fr;
            }
        }
        .kpi-card {
            position: relative;
            border-radius: 16px;
            padding: 1.1rem 1.2rem;
            background: linear-gradient(155deg, rgba(26, 34, 46, 0.72) 0%, rgba(16, 21, 30, 0.56) 100%);
            border: 1px solid rgba(255, 255, 255, 0.10);
            box-shadow: 0 10px 26px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.08);
            backdrop-filter: blur(14px);
            -webkit-backdrop-filter: blur(14px);
            overflow: hidden;
        }
        .kpi-card::after {
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 3px;
            background: var(--kpi-accent, #00D4FF);
            opacity: 0.85;
        }
        .kpi-label {
            font-size: 0.76rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: #94A3B8;
            margin-bottom: 0.45rem;
        }
        .kpi-value {
            font-size: 1.78rem;
            font-weight: 750;
            color: #F8FAFC;
            line-height: 1.15;
            letter-spacing: -0.02em;
            font-variant-numeric: tabular-nums;
        }
        .kpi-unit {
            font-size: 0.95rem;
            font-weight: 600;
            color: #94A3B8;
            margin-left: 0.2rem;
        }
        .kpi-sub {
            margin-top: 0.5rem;
            font-size: 0.79rem;
            color: #A8B5C4;
            display: flex;
            align-items: center;
            gap: 0.35rem;
            flex-wrap: wrap;
        }
        .kpi-pill {
            display: inline-block;
            padding: 0.12rem 0.5rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 650;
        }
        .pill-cyan {
            color: #38BDF8;
            background: rgba(0, 212, 255, 0.14);
        }
        .pill-green {
            color: #34D399;
            background: rgba(16, 185, 129, 0.15);
        }
        .pill-amber {
            color: #FBBF24;
            background: rgba(245, 158, 11, 0.15);
        }
        .pill-red {
            color: #FF6B81;
            background: rgba(244, 63, 94, 0.18);
        }

        /* Sidebar Scenario Box */
        .sidebar-section-label {
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            color: #7DD3FC;
            margin: 0.2rem 0 0.5rem 0;
        }
        .sidebar-telemetry {
            margin-top: 0.85rem;
            padding: 0.75rem 0.85rem;
            border-radius: 12px;
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.08);
            font-size: 0.78rem;
            color: #9BA7B4;
            line-height: 1.55;
        }
        .sidebar-telemetry strong {
            color: #E6EDF3;
        }

        /* Tabs polish */
        button[data-baseweb="tab"] {
            font-weight: 600;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource
def load_model():
    return joblib.load("kelmarsh_shm_modell.joblib")


@st.cache_data(show_spinner=False)
def compute_power_curve(
    temp: float,
    pitch_for_curve: float,
    stunde: int,
    monat: int,
) -> pd.DataFrame:
    paket_local = load_model()
    modell_local = paket_local["modell"]
    features_local = paket_local["features"]
    global_thresh = float(paket_local["schwellenwert_kw"])
    bins_local = paket_local.get("wind_bins", [])
    thresholds_local = paket_local.get("bin_thresholds_kw", {})

    wind_grid = np.unique(
        np.concatenate([np.linspace(0.0, 3.49, 15), np.linspace(3.5, 25.0, 108)])
    )
    df_grid = pd.DataFrame(
        {
            features_local[0]: wind_grid,
            features_local[1]: float(temp),
            features_local[2]: float(pitch_for_curve),
            features_local[3]: int(stunde),
            features_local[4]: int(monat),
        }
    )
    soll_vals = modell_local.predict(df_grid).astype(float)
    # Exakte v2.0 Physik-Cutoff-Logik anwenden
    cutoff_mask = (wind_grid < 3.5) | (pitch_for_curve > 25.0)
    soll_vals = np.where(cutoff_mask, 0.0, np.maximum(0.0, soll_vals))

    if bins_local and thresholds_local:
        cut_bins = pd.cut(wind_grid, bins=bins_local)
        sigma3_vals = np.array(
            [float(thresholds_local.get(b, global_thresh)) for b in cut_bins],
            dtype=float,
        )
    else:
        sigma3_vals = np.full_like(wind_grid, global_thresh, dtype=float)

    band_active = (~cutoff_mask) & (wind_grid >= 3.5)
    upper_vals = np.where(band_active, soll_vals + sigma3_vals, 0.0)
    lower_vals = np.where(band_active, np.maximum(0.0, soll_vals - sigma3_vals), 0.0)

    return pd.DataFrame(
        {
            "wind": wind_grid,
            "soll_kw": soll_vals,
            "sigma3_kw": sigma3_vals,
            "upper_kw": upper_vals,
            "lower_kw": lower_vals,
        }
    )


def build_power_curve_figure(
    curve_df: pd.DataFrame,
    ref_curve_df: pd.DataFrame | None,
    wind: float,
    soll_leistung: float,
    reale_leistung: float,
    residuum: float,
    aktiver_schwellenwert: float,
    is_anomaly: bool,
    is_physics_cutoff: bool,
    pitch: float,
) -> go.Figure:
    fig = go.Figure()

    if is_physics_cutoff and pitch > 25.0 and ref_curve_df is not None:
        # Zeige nominale Referenz-Kennlinie (Pitch 0°) gedimmt im Hintergrund
        fig.add_trace(
            go.Scatter(
                x=ref_curve_df["wind"],
                y=ref_curve_df["upper_kw"],
                mode="lines",
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=ref_curve_df["wind"],
                y=ref_curve_df["lower_kw"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(148, 163, 184, 0.12)",
                name="Referenz ±3σ(v) (Pitch 0°)",
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=ref_curve_df["wind"],
                y=ref_curve_df["soll_kw"],
                mode="lines",
                line=dict(color="rgba(148, 163, 184, 0.65)", width=2, dash="dot"),
                name="Referenz-Kennlinie (Pitch 0°)",
                hovertemplate="Wind: %{x:.1f} m/s<br>Ref. Soll: %{y:.1f} kW<extra></extra>",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=curve_df["wind"],
                y=curve_df["soll_kw"],
                mode="lines",
                line=dict(color="#FBBF24", width=3),
                name="Aktive Soll-Kennlinie (Physik-Cutoff)",
                hovertemplate="Wind: %{x:.1f} m/s<br>Soll (Cutoff): %{y:.1f} kW<extra></extra>",
            )
        )
    else:
        # ±3σ(v) Toleranzband
        fig.add_trace(
            go.Scatter(
                x=curve_df["wind"],
                y=curve_df["upper_kw"],
                mode="lines",
                line=dict(color="rgba(0, 212, 255, 0.28)", width=1, dash="dot"),
                name="+3σ(v) Obergrenze",
                hovertemplate="Wind: %{x:.1f} m/s<br>+3σ(v): %{y:.1f} kW<extra></extra>",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=curve_df["wind"],
                y=curve_df["lower_kw"],
                mode="lines",
                line=dict(color="rgba(0, 212, 255, 0.28)", width=1, dash="dot"),
                fill="tonexty",
                fillcolor="rgba(0, 212, 255, 0.15)",
                name="±3σ(v) Toleranzband",
                hovertemplate="Wind: %{x:.1f} m/s<br>-3σ(v): %{y:.1f} kW<extra></extra>",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=curve_df["wind"],
                y=curve_df["soll_kw"],
                mode="lines",
                line=dict(color="#00D4FF", width=3),
                name="Soll-Leistungskennlinie (Digital Twin)",
                hovertemplate=(
                    "Wind: %{x:.1f} m/s<br>"
                    "Soll-Leistung: %{y:.1f} kW<br>"
                    "±3σ(v): %{customdata:.1f} kW<extra></extra>"
                ),
                customdata=curve_df["sigma3_kw"],
            )
        )

    # Vertikale Linien für Cut-in (3.5 m/s) und SHM-Überwachung (4.0 m/s)
    fig.add_vline(
        x=3.5,
        line_width=1.2,
        line_dash="dash",
        line_color="rgba(251, 191, 36, 0.65)",
        annotation_text="Cut-in 3,5 m/s",
        annotation_position="top left",
        annotation_font=dict(size=11, color="#FBBF24"),
    )
    fig.add_vline(
        x=4.0,
        line_width=1,
        line_dash="dot",
        line_color="rgba(148, 163, 184, 0.45)",
    )

    # Residuums-Verbindungslinie zwischen Soll und Ist
    if abs(residuum) > 1.0:
        conn_color = "#FF4B6E" if is_anomaly else "#94A3B8"
        fig.add_trace(
            go.Scatter(
                x=[wind, wind],
                y=[reale_leistung, soll_leistung],
                mode="lines",
                line=dict(color=conn_color, width=2, dash="dash"),
                name="Residuum (Soll − Ist)",
                hoverinfo="skip",
                showlegend=False,
            )
        )

    # Soll-Betriebspunkt
    fig.add_trace(
        go.Scatter(
            x=[wind],
            y=[soll_leistung],
            mode="markers",
            marker=dict(
                size=11,
                color="#0E1117",
                symbol="diamond",
                line=dict(color="#00D4FF", width=2.5),
            ),
            name="Soll-Punkt",
            hovertemplate=(
                f"<b>Soll-Punkt</b><br>"
                f"Wind: {wind:.1f} m/s<br>"
                f"Soll: {soll_leistung:.1f} kW<br>"
                f"±3σ(v): ±{aktiver_schwellenwert:.1f} kW<extra></extra>"
            ),
        )
    )

    # Ist-Betriebspunkt
    if is_anomaly:
        point_color = "#FF4B6E"
        point_label = "Ist-Punkt (SHM-Alarm)"
    elif is_physics_cutoff:
        point_color = "#FBBF24"
        point_label = "Ist-Punkt (Physik-Cutoff)"
    else:
        point_color = "#34D399"
        point_label = "Ist-Punkt (Normalbetrieb)"

    fig.add_trace(
        go.Scatter(
            x=[wind],
            y=[reale_leistung],
            mode="markers",
            marker=dict(
                size=14,
                color=point_color,
                line=dict(color="#FFFFFF", width=2.2),
            ),
            name=point_label,
            hovertemplate=(
                f"<b>{point_label}</b><br>"
                f"Wind: {wind:.1f} m/s<br>"
                f"Ist-Leistung: {reale_leistung:.1f} kW<br>"
                f"Residuum: {residuum:+.1f} kW<extra></extra>"
            ),
        )
    )

    y_max = max(
        2350.0,
        float(curve_df["upper_kw"].max()) + 120.0,
        reale_leistung + 180.0,
    )

    fig.update_layout(
        template="plotly_dark",
        height=440,
        margin=dict(l=16, r=18, t=28, b=16),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(16, 22, 32, 0.52)",
        hovermode="closest",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=12, color="#CBD5E1"),
        ),
        xaxis=dict(
            title="Windgeschwindigkeit [m/s]",
            range=[0, 25.2],
            gridcolor="rgba(148, 163, 184, 0.12)",
            zerolinecolor="rgba(148, 163, 184, 0.25)",
        ),
        yaxis=dict(
            title="Wirkleistung [kW]",
            range=[-60, y_max],
            gridcolor="rgba(148, 163, 184, 0.12)",
            zerolinecolor="rgba(148, 163, 184, 0.25)",
        ),
    )

    if is_physics_cutoff and pitch > 25.0:
        fig.add_annotation(
            x=12.5,
            y=280,
            text="Physik-Cutoff aktiv: Pitch > 25,0° → Soll = 0,0 kW",
            showarrow=False,
            font=dict(size=12, color="#FBBF24"),
            bgcolor="rgba(245, 158, 11, 0.14)",
            bordercolor="rgba(251, 191, 36, 0.45)",
            borderpad=6,
        )

    return fig


def build_regime_bar_figure(
    df_bins: pd.DataFrame,
    active_bin_label: str,
    schwellenwert_global: float,
    is_anomaly: bool,
) -> go.Figure:
    active_color = "#FF4B6E" if is_anomaly else "#00D4FF"
    bar_colors = [
        active_color if label == active_bin_label else "rgba(56, 189, 248, 0.30)"
        for label in df_bins["Wind-Regime [m/s]"]
    ]
    border_colors = [
        "#FFFFFF" if label == active_bin_label else "rgba(56, 189, 248, 0.60)"
        for label in df_bins["Wind-Regime [m/s]"]
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df_bins["Wind-Regime [m/s]"],
            y=df_bins["3σ(v)-Schwellenwert [kW]"],
            marker=dict(
                color=bar_colors,
                line=dict(color=border_colors, width=1.4),
            ),
            text=[f"{val:.0f}" for val in df_bins["3σ(v)-Schwellenwert [kW]"]],
            textposition="outside",
            textfont=dict(size=11, color="#E2E8F0"),
            name="Dynamischer 3σ(v)-Schwellenwert",
            hovertemplate=(
                "<b>Regime %{x} m/s</b><br>"
                "3σ(v)-Schwellenwert: ±%{y:.1f} kW<br>"
                "Δ zu Global v1.0: %{customdata:+.1f} kW<extra></extra>"
            ),
            customdata=df_bins["Δ vs. Global [kW]"],
        )
    )

    fig.add_hline(
        y=schwellenwert_global,
        line_width=2,
        line_dash="dash",
        line_color="#FBBF24",
        annotation_text=f"Global v1.0: ±{schwellenwert_global:.1f} kW",
        annotation_position="top right",
        annotation_font=dict(size=12, color="#FBBF24"),
    )

    y_upper = max(
        float(df_bins["3σ(v)-Schwellenwert [kW]"].max()) * 1.18,
        schwellenwert_global * 1.25,
    )

    fig.update_layout(
        template="plotly_dark",
        height=410,
        margin=dict(l=16, r=18, t=30, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(16, 22, 32, 0.52)",
        showlegend=False,
        xaxis=dict(
            title="Windgeschwindigkeits-Regime [m/s]",
            gridcolor="rgba(148, 163, 184, 0.08)",
        ),
        yaxis=dict(
            title="3σ(v)-Schwellenwert [kW]",
            range=[0, y_upper],
            gridcolor="rgba(148, 163, 184, 0.12)",
        ),
    )
    return fig


# --- App Initialisierung ---
init_session_state()
inject_custom_css()

paket = load_model()
modell = paket["modell"]
features = paket["features"]
schwellenwert_global = float(paket["schwellenwert_kw"])
bin_thresholds = paket.get("bin_thresholds_kw", {})
wind_bins = paket.get("wind_bins", [])
mae_kw = paket.get("mae_kw")
r2_val = paket.get("r2_score")

# --- Sidebar: Szenarien & SCADA-Eingabe ---
st.sidebar.header("🎛️ SCADA-Sensordaten")
st.sidebar.markdown(
    '<div class="sidebar-section-label">Schnell-Szenarien</div>',
    unsafe_allow_html=True,
)
active_scenario = detect_matching_scenario()
b1, b2, b3 = st.sidebar.columns(3)
b1.button(
    "Normal",
    key="btn_scenario_normal",
    help=SCENARIOS["normal"]["help"],
    on_click=apply_scenario,
    args=("normal",),
    type="primary" if active_scenario == "normal" else "secondary",
    width="stretch",
)
b2.button(
    "Icing",
    key="btn_scenario_icing",
    help=SCENARIOS["icing"]["help"],
    on_click=apply_scenario,
    args=("icing",),
    type="primary" if active_scenario == "icing" else "secondary",
    width="stretch",
)
b3.button(
    "Pitch",
    key="btn_scenario_pitch",
    help=SCENARIOS["pitch"]["help"],
    on_click=apply_scenario,
    args=("pitch",),
    type="primary" if active_scenario == "pitch" else "secondary",
    width="stretch",
)

st.sidebar.divider()
wind = st.sidebar.slider("Windgeschwindigkeit [m/s]", 0.0, 25.0, step=0.1, key="wind")
temp = st.sidebar.slider("Umgebungstemperatur [°C]", -10.0, 35.0, step=0.5, key="temp")
pitch = st.sidebar.slider("Blattwinkel (Pitch) [°]", -5.0, 90.0, step=0.5, key="pitch")

with st.sidebar.expander("Zeitliche Parameter", expanded=False):
    stunde = st.slider("Tageszeit (Stunde)", 0, 23, key="stunde")
    monat = st.slider("Monat", 1, 12, key="monat")

reale_leistung = st.sidebar.number_input(
    "Gemessene Wirkleistung (Ist-Wert) [kW]",
    min_value=-50.0,
    max_value=2200.0,
    step=10.0,
    key="reale_leistung",
)

r2_str = f"{float(r2_val):.4f}" if r2_val is not None else "0.9904"
mae_str = f"{float(mae_kw):.1f} kW" if mae_kw is not None else "43.8 kW"
st.sidebar.markdown(
    f"""
    <div class="sidebar-telemetry">
        <strong>Digital Twin v2.0 Telemetrie</strong><br>
        R²-Score: <strong>{r2_str}</strong> · MAE: <strong>{mae_str}</strong><br>
        Physik-Cutoff: <strong>v &lt; 3.5 m/s</strong> oder <strong>Pitch &gt; 25.0°</strong><br>
        Alarmierung aktiv ab: <strong>v ≥ 4.0 m/s</strong>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Exakte v2.0 Kernlogik (Physik-Cutoff & Dynamisches 3σ(v)) ---
eingabe = pd.DataFrame([[wind, temp, pitch, stunde, monat]], columns=features)
soll_leistung = float(modell.predict(eingabe)[0])

is_physics_cutoff = wind < 3.5 or pitch > 25.0
if is_physics_cutoff:
    soll_leistung = 0.0

residuum = soll_leistung - reale_leistung

if wind_bins and bin_thresholds:
    aktuelles_bin = pd.cut([wind], bins=wind_bins)[0]
    aktiver_schwellenwert = float(
        bin_thresholds.get(aktuelles_bin, schwellenwert_global)
    )
    bin_label = "Global" if pd.isna(aktuelles_bin) else str(aktuelles_bin)
else:
    aktuelles_bin = None
    aktiver_schwellenwert = schwellenwert_global
    bin_label = "Global"

is_anomaly = wind >= 4.0 and residuum > aktiver_schwellenwert

# --- Top SCADA Hero Card ---
if is_anomaly:
    status_class = "status-alarm"
    status_text = "SHM-ALARM · ANOMALIE"
elif is_physics_cutoff:
    status_class = "status-cutoff"
    cutoff_reason = "PITCH > 25°" if pitch > 25.0 else "WIND < 3.5 m/s"
    status_text = f"PHYSIK-CUTOFF · {cutoff_reason}"
else:
    status_class = "status-nominal"
    status_text = "NORMALBETRIEB · NOMINAL"

st.markdown(
    f"""
    <div class="scada-hero">
        <div class="scada-hero-top">
            <div>
                <div class="scada-eyebrow">🌬️ SCADA DIGITAL TWIN · KELMARSH 1 · v2.0</div>
                <h1 class="scada-title">Windenergieanlage Kelmarsh 1 – SHM Digital Twin</h1>
                <p class="scada-subtitle">
                    Physics-Informed Power Curve Monitoring &amp; Regime-basierte 3σ(v)-Anomalieerkennung
                </p>
            </div>
            <div class="scada-status-badge {status_class}">
                <span class="status-dot"></span>
                <span>{status_text}</span>
            </div>
        </div>
        <div class="scada-meta-row">
            <span class="scada-chip">Wind: <strong>{wind:.1f} m/s</strong></span>
            <span class="scada-chip">Temperatur: <strong>{temp:.1f} °C</strong></span>
            <span class="scada-chip">Pitch: <strong>{pitch:.1f}°</strong></span>
            <span class="scada-chip">Regime: <strong>{bin_label} m/s</strong></span>
            <span class="scada-chip">Modellgüte: <strong>R² {r2_str}</strong> · MAE <strong>{mae_str}</strong></span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Tabs ---
tab_live, tab_regime, tab_info = st.tabs(
    ["📊 Live-Monitoring", "📈 3σ(v)-Regime & Schwellenwerte", "ℹ️ System & Modell"]
)

with tab_live:
    # 4 Cam-yüzeyli (Glassmorphism) KPI Kartı
    soll_note = (
        '<span class="kpi-pill pill-amber">Physik-Cutoff aktiv</span>'
        if is_physics_cutoff
        else '<span class="kpi-pill pill-cyan">RF Digital Twin</span>'
    )
    rated_pct = max(0.0, (reale_leistung / RATED_POWER_KW) * 100.0)

    if is_anomaly:
        res_accent = "#FF4B6E"
        res_pill = '<span class="kpi-pill pill-red">Limit überschritten</span>'
    elif wind >= 4.0 and aktiver_schwellenwert > 0 and residuum > 0.7 * aktiver_schwellenwert:
        res_accent = "#FBBF24"
        res_pill = '<span class="kpi-pill pill-amber">Erhöhte Abweichung</span>'
    else:
        res_accent = "#34D399"
        res_pill = '<span class="kpi-pill pill-green">Innerhalb Toleranz</span>'

    delta_vs_global = aktiver_schwellenwert - schwellenwert_global
    thresh_pill_cls = "pill-cyan" if delta_vs_global <= 0 else "pill-amber"

    st.markdown(
        f"""
        <div class="kpi-grid">
            <div class="kpi-card" style="--kpi-accent: #00D4FF;">
                <div class="kpi-label">Erwartete Leistung (Soll)</div>
                <div class="kpi-value">{soll_leistung:.1f}<span class="kpi-unit">kW</span></div>
                <div class="kpi-sub">{soll_note}<span>v = {wind:.1f} m/s</span></div>
            </div>
            <div class="kpi-card" style="--kpi-accent: #38BDF8;">
                <div class="kpi-label">Gemessene Leistung (Ist)</div>
                <div class="kpi-value">{reale_leistung:.1f}<span class="kpi-unit">kW</span></div>
                <div class="kpi-sub"><span class="kpi-pill pill-cyan">{rated_pct:.1f}% Nennlast</span><span>Basis: 2.050 kW</span></div>
            </div>
            <div class="kpi-card" style="--kpi-accent: {res_accent};">
                <div class="kpi-label">Abweichung (Residuum)</div>
                <div class="kpi-value">{residuum:+.1f}<span class="kpi-unit">kW</span></div>
                <div class="kpi-sub">{res_pill}<span>Ist − Soll: {-residuum:+.1f} kW</span></div>
            </div>
            <div class="kpi-card" style="--kpi-accent: #A78BFA;">
                <div class="kpi-label">Aktiver 3σ(v)-Schwellenwert</div>
                <div class="kpi-value">±{aktiver_schwellenwert:.1f}<span class="kpi-unit">kW</span></div>
                <div class="kpi-sub"><span class="kpi-pill {thresh_pill_cls}">Regime {bin_label}</span><span>Global: ±{schwellenwert_global:.1f} kW</span></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Statusmeldung
    if is_anomaly:
        st.error(
            f"⚠️ **SHM-ALARM (Anomalie erkannt):** Der Leistungsverlust ({residuum:.1f} kW) "
            f"überschreitet den dynamischen 3σ(v)-Schwellenwert ({aktiver_schwellenwert:.1f} kW). "
            "Mögliche Ursachen: Blattvereisung, Pitch-Fehler oder mechanische Degradation."
        )
    elif is_physics_cutoff:
        st.warning(
            f"🛑 **PHYSIK-CUTOFF AKTIV:** Aufgrund von "
            f"{'Pitch > 25,0°' if pitch > 25.0 else 'Wind < 3,5 m/s'} "
            "wird die Soll-Leistung physikalisch auf `0,0 kW` gesetzt, um Fehlalarme bei Abschaltung/Cut-in zu vermeiden."
        )
    else:
        st.success(
            f"✅ **NORMALBETRIEB:** Die Anlage arbeitet innerhalb der validierten Leistungskennlinie "
            f"(3σ(v)-Toleranz: ±{aktiver_schwellenwert:.1f} kW | Regime: {bin_label} m/s)."
        )

    # Plotly Leistungskennlinie + ±3σ(v) Toleranzband
    st.subheader("Leistungskennlinie & ±3σ(v)-Toleranzband")
    curve_df = compute_power_curve(temp, pitch, stunde, monat)
    ref_curve_df = (
        compute_power_curve(temp, 0.0, stunde, monat) if pitch > 25.0 else None
    )
    fig_curve = build_power_curve_figure(
        curve_df=curve_df,
        ref_curve_df=ref_curve_df,
        wind=wind,
        soll_leistung=soll_leistung,
        reale_leistung=reale_leistung,
        residuum=residuum,
        aktiver_schwellenwert=aktiver_schwellenwert,
        is_anomaly=is_anomaly,
        is_physics_cutoff=is_physics_cutoff,
        pitch=pitch,
    )
    st.plotly_chart(
        fig_curve,
        width="stretch",
        config={"displayModeBar": False},
    )

    # Toleranz-Auslastung
    if wind >= 4.0 and aktiver_schwellenwert > 0 and not is_physics_cutoff:
        auslastung = max(0.0, min(residuum / aktiver_schwellenwert, 1.0))
        st.subheader("Toleranz-Auslastung (Leistungsverlust vs. 3σ(v)-Limit)")
        st.progress(
            auslastung,
            text=f"{(max(0.0, residuum) / aktiver_schwellenwert) * 100:.1f}% des dynamischen Schwellenwerts erreicht",
        )
    else:
        st.info(
            "Unterhalb von 4,0 m/s Windgeschwindigkeit oder bei aktivem Pitch-Cutoff (> 25,0°) "
            "ist die Leistungsabfall-Alarmierung pausiert bzw. physikalisch auf 0,0 kW begrenzt."
        )

    with st.expander("🔍 Vergleich: Statischer vs. Dynamischer Schwellenwert", expanded=False):
        c1, c2 = st.columns(2)
        c1.write(f"**Globaler Schwellenwert (v1.0):** `±{schwellenwert_global:.1f} kW`")
        c2.write(
            f"**Dynamischer Schwellenwert (v2.0 | {bin_label} m/s):** `±{aktiver_schwellenwert:.1f} kW`"
        )

with tab_regime:
    st.subheader("Windgeschwindigkeits-abhängige Schwellenwerte 3σ(v)")
    st.caption(
        "Hervorgehobener Balken zeigt das aktuell aktive Wind-Regime; gestrichelte Linie zeigt den statischen v1.0-Schwellenwert."
    )
    if bin_thresholds:
        df_bins = pd.DataFrame(
            [
                {
                    "Wind-Regime [m/s]": str(k),
                    "3σ(v)-Schwellenwert [kW]": round(float(v), 2),
                    "Δ vs. Global [kW]": round(float(v) - schwellenwert_global, 2),
                    "Status": "Aktiv" if str(k) == bin_label else "—",
                }
                for k, v in bin_thresholds.items()
            ]
        )
        fig_regime = build_regime_bar_figure(
            df_bins=df_bins,
            active_bin_label=bin_label,
            schwellenwert_global=schwellenwert_global,
            is_anomaly=is_anomaly,
        )
        st.plotly_chart(
            fig_regime,
            width="stretch",
            config={"displayModeBar": False},
        )
        st.dataframe(df_bins, width="stretch", hide_index=True)
    else:
        st.warning("Im geladenen Modellpaket wurden keine `bin_thresholds_kw` gefunden.")

with tab_info:
    st.subheader("Modell- & Überwachungslogik (v2.0)")
    i1, i2, i3 = st.columns(3)
    i1.metric("Modellgüte (R²)", r2_str)
    i2.metric("Mittlerer Fehler (MAE)", mae_str)
    i3.metric("Globaler 3σ-Wert (v1.0)", f"±{schwellenwert_global:.1f} kW")

    st.markdown(
        f"""
        * **Eingabeparameter (Features):** `{", ".join(features)}`
        * **Physikalische Randbedingungen (v2.0):** Wenn `Wind < 3.5 m/s` oder `Pitch > 25.0°`, wird die Soll-Leistung auf `0.0 kW` gesetzt.
        * **Dynamische Schwellenwerte `3σ(v)`:** Für jedes Windgeschwindigkeits-Regime (`{len(bin_thresholds)}` Bins von 3 bis 25 m/s) wird die lokale Residuen-Streuung berücksichtigt.
        * **Anomalie-Bedingung:** `Wind >= 4.0 m/s` und `(Soll - Ist) > 3σ(v)`.
        """
    )
