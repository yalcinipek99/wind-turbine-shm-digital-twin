import joblib
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Windenergie SHM – Digital Twin",
    layout="wide",
)


@st.cache_resource
def load_model():
  return joblib.load("kelmarsh_shm_modell.joblib")


paket = load_model()
modell = paket["modell"]
features = paket["features"]
schwellenwert = paket["schwellenwert_kw"]

st.title(
    "Windenergieanlage Kelmarsh 1 – SHM & Leistungskennlinien-Überwachung"
)
st.caption(
    "Physics-Informed Digital Twin & Residuenbasierte Anomalieerkennung (Power Curve Monitoring)"
)

st.sidebar.header("SCADA-Sensordaten (Eingabe)")
wind = st.sidebar.slider("Windgeschwindigkeit [m/s]", 0.0, 25.0, 8.5, 0.1)
temp = st.sidebar.slider("Umgebungstemperatur [°C]", -10.0, 35.0, 10.0, 0.5)
pitch = st.sidebar.slider("Blattwinkel (Pitch) [°]", -5.0, 90.0, 0.0, 0.5)
stunde = st.sidebar.slider("Tageszeit (Stunde)", 0, 23, 12)
monat = st.sidebar.slider("Monat", 1, 12, 5)
reale_leistung = st.sidebar.number_input(
    "Gemessene Wirkleistung (Ist-Wert) [kW]",
    min_value=-50.0,
    max_value=2200.0,
    value=1250.0,
    step=10.0,
)

eingabe = pd.DataFrame(
    [[wind, temp, pitch, stunde, monat]], columns=features
)
soll_leistung = float(modell.predict(eingabe)[0])

if wind < 3.5 or pitch > 25.0:
  soll_leistung = 0.0

residuum = soll_leistung - reale_leistung

col1, col2, col3 = st.columns(3)
col1.metric("Erwartete Leistung (Soll)", f"{soll_leistung:.1f} kW")
col2.metric("Gemessene Leistung (Ist)", f"{reale_leistung:.1f} kW")
col3.metric(
    "Abweichung (Residuum)",
    f"{residuum:.1f} kW",
    delta=f"{-residuum:.1f} kW",
    delta_color="inverse",
)

st.divider()

if wind >= 4.0 and residuum > schwellenwert:
  st.error(
      f"⚠️ **SHM-ALARM (Anomalie erkannt):** Der Leistungsverlust ({residuum:.1f} kW) überschreitet den 3σ-Schwellenwert ({schwellenwert:.1f} kW). Mögliche Ursachen: Blattvereisung, Pitch-Fehler oder mechanische Degradation."
  )
else:
  st.success(
      f"✅ **NORMALBETRIEB:** Die Anlage arbeitet innerhalb der validierten Leistungskennlinie (3σ-Toleranz: ±{schwellenwert:.1f} kW)."
  )
