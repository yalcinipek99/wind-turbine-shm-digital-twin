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
schwellenwert_global = paket["schwellenwert_kw"]
bin_thresholds = paket.get("bin_thresholds_kw", {})
wind_bins = paket.get("wind_bins", [])

st.title(
    "Windenergieanlage Kelmarsh 1 – SHM & Leistungskennlinien-Überwachung"
)
st.caption(
    "Physics-Informed Digital Twin v2.0 & Regime-basierte Anomalieerkennung (3σ(v) Power Curve Monitoring)"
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

# v2.0: Dynamischen 3σ(v)-Schwellenwert für das aktuelle Windgeschwindigkeits-Regime bestimmen
if wind_bins and bin_thresholds:
  aktuelles_bin = pd.cut([wind], bins=wind_bins)[0]
  aktiver_schwellenwert = float(
      bin_thresholds.get(aktuelles_bin, schwellenwert_global)
  )
else:
  aktiver_schwellenwert = schwellenwert_global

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

if wind >= 4.0 and residuum > aktiver_schwellenwert:
  st.error(
      f"⚠️ **SHM-ALARM (Anomalie erkannt):** Der Leistungsverlust ({residuum:.1f} kW) überschreitet den dynamischen 3σ(v)-Schwellenwert ({aktiver_schwellenwert:.1f} kW). Mögliche Ursachen: Blattvereisung, Pitch-Fehler oder mechanische Degradation."
  )
else:
  st.success(
      f"✅ **NORMALBETRIEB:** Die Anlage arbeitet innerhalb der validierten Leistungskennlinie (3σ(v)-Toleranz: ±{aktiver_schwellenwert:.1f} kW)."
  )