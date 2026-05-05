import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# =========================
# CONFIG
# =========================
st.set_page_config(
    page_title="ACL Return-to-Play Check",
    page_icon="🦵",
    layout="wide"
)

RISK_THRESHOLD = 3500

PHASES = [
    "Walk",
    "Training",
    "High Intensity",
    "Fatigue",
    "Critical Move"
]

REFERENCE_LOADS = np.array([850, 1900, 4100, 3100, 4800])


# =========================
# STYLE
# =========================
st.markdown("""
<style>
.main {
    background-color: #f7f9fc;
}

.block-container {
    padding-top: 2rem;
}

.hero {
    padding: 28px;
    border-radius: 22px;
    background: linear-gradient(135deg, #111827 0%, #1f2937 100%);
    color: white;
    margin-bottom: 24px;
}

.hero h1 {
    font-size: 42px;
    margin-bottom: 8px;
}

.hero p {
    font-size: 18px;
    color: #d1d5db;
}

.card {
    padding: 22px;
    border-radius: 20px;
    background-color: white;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
    border: 1px solid #e5e7eb;
    margin-bottom: 18px;
}

.status-red {
    padding: 24px;
    border-radius: 20px;
    background-color: #fee2e2;
    border: 2px solid #ef4444;
    color: #991b1b;
    font-size: 28px;
    font-weight: 800;
    text-align: center;
}

.status-orange {
    padding: 24px;
    border-radius: 20px;
    background-color: #ffedd5;
    border: 2px solid #f97316;
    color: #9a3412;
    font-size: 28px;
    font-weight: 800;
    text-align: center;
}

.status-yellow {
    padding: 24px;
    border-radius: 20px;
    background-color: #fef9c3;
    border: 2px solid #eab308;
    color: #854d0e;
    font-size: 28px;
    font-weight: 800;
    text-align: center;
}

.status-green {
    padding: 24px;
    border-radius: 20px;
    background-color: #dcfce7;
    border: 2px solid #22c55e;
    color: #166534;
    font-size: 28px;
    font-weight: 800;
    text-align: center;
}

.small-label {
    color: #6b7280;
    font-size: 14px;
}

.big-number {
    font-size: 34px;
    font-weight: 800;
    color: #111827;
}

.recommendation {
    padding: 14px 16px;
    border-radius: 14px;
    background-color: #f3f4f6;
    margin-bottom: 10px;
    border-left: 5px solid #111827;
}
</style>
""", unsafe_allow_html=True)


# =========================
# FUNCTIONS
# =========================
def calculate_acl_load(weight, height, intensity, fatigue, surface_factor):
    leg_length_factor = (height / 1.75) ** 1.8
    body_force = weight * 9.81
    base_force = body_force * leg_length_factor * 0.48

    multipliers = np.array([1.8, 3.8, 8.2, 6.1, 9.5])

    intensity_factor = intensity / 100
    fatigue_factor = 1 + (fatigue / 100) * 0.35

    loads = base_force * multipliers * intensity_factor * fatigue_factor * surface_factor
    return loads


def classify_risk(max_force):
    if max_force >= 4500:
        return "NICHT FREIGABEFÄHIG", "red", "KRITISCH"
    elif max_force >= 3500:
        return "NUR EINGESCHRÄNKT FREIGABEFÄHIG", "orange", "HOCH"
    elif max_force >= 2800:
        return "KONTROLLIERTE FREIGABE MÖGLICH", "yellow", "MODERAT"
    else:
        return "FREIGABE MÖGLICH", "green", "NIEDRIG"


def get_recommendations(risk_category, max_phase):
    if risk_category == "KRITISCH":
        return [
            "Kein Return-to-Play unter aktuellen Bedingungen.",
            f"Höchste Belastung tritt bei '{max_phase}' auf.",
            "High-Intensity-, Sprung- und Cutting-Bewegungen vermeiden.",
            "Hamstring-dominantes Krafttraining priorisieren.",
            "Re-Test nach 7–14 Tagen durchführen."
        ]

    if risk_category == "HOCH":
        return [
            "Return-to-Play nur eingeschränkt freigeben.",
            f"Belastungsspitze bei '{max_phase}' genau beobachten.",
            "Sprung- und Richtungswechselvolumen reduzieren.",
            "Landemechanik und neuromuskuläre Kontrolle trainieren.",
            "Vor voller Spielfreigabe erneut testen."
        ]

    if risk_category == "MODERAT":
        return [
            "Kontrollierte Freigabe möglich.",
            "Trainingsintensität progressiv steigern.",
            "Technik bei Landungen und Richtungswechseln überwachen.",
            "Bei Ermüdung Belastung reduzieren."
        ]

    return [
        "Return-to-Play aus biomechanischer Sicht möglich.",
        "Belastung progressiv steigern.",
        "Monitoring bei hoher Intensität weiterführen.",
        "Regelmäßige Re-Tests empfohlen."
    ]


# =========================
# SIDEBAR
# =========================
st.sidebar.title("🧍 Athletendaten")

athlete_name = st.sidebar.text_input("Name", "Athlet 001")
weight = st.sidebar.slider("Gewicht", 50, 130, 85, help="Körpergewicht in kg")
height = st.sidebar.slider("Körpergröße", 1.55, 2.15, 1.80, help="Körpergröße in Metern")

st.sidebar.divider()
st.sidebar.title("🏃 Testbedingungen")

movement = st.sidebar.selectbox(
    "Szenario",
    ["Return-to-Play Test", "Jump Landing", "Sprint Load", "Cutting Movement"]
)

intensity = st.sidebar.slider("Intensität (%)", 40, 120, 90)
fatigue = st.sidebar.slider("Ermüdung (%)", 0, 100, 30)

surface = st.sidebar.selectbox(
    "Untergrund",
    ["Halle", "Rasen", "Kunstrasen", "Hartplatz"]
)

surface_map = {
    "Halle": 1.00,
    "Rasen": 1.05,
    "Kunstrasen": 1.12,
    "Hartplatz": 1.18
}

surface_factor = surface_map[surface]


# =========================
# CALCULATION
# =========================
acl_loads = calculate_acl_load(
    weight=weight,
    height=height,
    intensity=intensity,
    fatigue=fatigue,
    surface_factor=surface_factor
)

max_force = int(np.max(acl_loads))
max_phase = PHASES[int(np.argmax(acl_loads))]

status_text, color, risk_category = classify_risk(max_force)
recommendations = get_recommendations(risk_category, max_phase)

difference_to_threshold = max_force - RISK_THRESHOLD


# =========================
# HERO
# =========================
st.markdown("""
<div class="hero">
    <h1>ACL Return-to-Play Risk Check</h1>
    <p>Biomechanische Entscheidungshilfe für Knie-Reha, Belastungssteuerung und Sportfreigabe.</p>
</div>
""", unsafe_allow_html=True)


# =========================
# STATUS
# =========================
st.markdown(f"""
<div class="status-{color}">
    {status_text}
</div>
""", unsafe_allow_html=True)

st.write("")


# =========================
# KPI CARDS
# =========================
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

with kpi1:
    st.markdown(f"""
    <div class="card">
        <div class="small-label">Athlet</div>
        <div class="big-number">{athlete_name}</div>
    </div>
    """, unsafe_allow_html=True)

with kpi2:
    st.markdown(f"""
    <div class="card">
        <div class="small-label">Peak ACL Load</div>
        <div class="big-number">{max_force} N</div>
    </div>
    """, unsafe_allow_html=True)

with kpi3:
    st.markdown(f"""
    <div class="card">
        <div class="small-label">Risikostufe</div>
        <div class="big-number">{risk_category}</div>
    </div>
    """, unsafe_allow_html=True)

with kpi4:
    st.markdown(f"""
    <div class="card">
        <div class="small-label">Kritische Phase</div>
        <div class="big-number">{max_phase}</div>
    </div>
    """, unsafe_allow_html=True)


# =========================
# MAIN LAYOUT
# =========================
left, right = st.columns([2, 1])

with left:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Belastungsprofil")

    fig, ax = plt.subplots(figsize=(11, 5.5))

    ax.plot(
        PHASES,
        acl_loads,
        marker="o",
        linewidth=3,
        label="Simulierte ACL-Belastung"
    )

    ax.plot(
        PHASES,
        REFERENCE_LOADS,
        marker="D",
        linestyle="--",
        linewidth=2,
        label="Referenzprofil"
    )

    ax.axhline(
        y=RISK_THRESHOLD,
        linestyle=":",
        linewidth=2,
        label="Risikoschwelle 3500 N"
    )

    ax.fill_between(
        PHASES,
        RISK_THRESHOLD,
        acl_loads,
        where=acl_loads >= RISK_THRESHOLD,
        alpha=0.15
    )

    ax.set_ylabel("Anteriore Scherkraft (N)")
    ax.set_title(f"{movement} – {surface} – {intensity}% Intensität")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend()
    plt.xticks(rotation=15)

    st.pyplot(fig)
    st.markdown('</div>', unsafe_allow_html=True)

with right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Empfehlung")

    for rec in recommendations:
        st.markdown(f"""
        <div class="recommendation">
            {rec}
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    if difference_to_threshold > 0:
        st.error(f"Peak liegt {difference_to_threshold} N über der Risikoschwelle.")
    else:
        st.success(f"Peak liegt {abs(difference_to_threshold)} N unter der Risikoschwelle.")

    st.markdown('</div>', unsafe_allow_html=True)


# =========================
# DETAILS
# =========================
tab1, tab2, tab3 = st.tabs(["📊 Analyse", "📥 Export", "🔬 Methodik"])

with tab1:
    df = pd.DataFrame({
        "Phase": PHASES,
        "ACL Load (N)": acl_loads.astype(int),
        "Referenz (N)": REFERENCE_LOADS.astype(int),
        "Abweichung (N)": (acl_loads - REFERENCE_LOADS).astype(int)
    })

    st.dataframe(df, use_container_width=True)

with tab2:
    export_df = pd.DataFrame({
        "Athlet": athlete_name,
        "Szenario": movement,
        "Gewicht_kg": weight,
        "Groesse_m": height,
        "Intensitaet_percent": intensity,
        "Ermuedung_percent": fatigue,
        "Untergrund": surface,
        "Phase": PHASES,
        "ACL_Load_N": acl_loads.astype(int),
        "Risikoschwelle_N": RISK_THRESHOLD,
        "Risiko": risk_category,
        "Status": status_text
    })

    csv = export_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="📥 CSV-Report herunterladen",
        data=csv,
        file_name=f"ACL_Report_{athlete_name.replace(' ', '_')}.csv",
        mime="text/csv"
    )

with tab3:
    st.markdown("""
    Dieses Tool nutzt ein vereinfachtes biomechanisches Skalierungsmodell zur Einschätzung anteriorer Knie-Scherkräfte.

    **Einflussfaktoren:**
    - Körpergewicht
    - Körpergröße / Hebelwirkung
    - Bewegungsintensität
    - Ermüdung
    - Untergrund

    **Wichtig:**  
    Dieses Tool ersetzt keine medizinische Diagnose. Es ist als Entscheidungshilfe für Training, Reha und Return-to-Play-Monitoring gedacht.
    """)

st.caption("Prototype – ACL Return-to-Play Risk Check | Decision Support Tool")