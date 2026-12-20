# Windenergieanlage Kelmarsh 1 – SHM Digital Twin (v2.0)

**Physics-Informed Digital Twin & Regime-Based $3\sigma(v)$ Structural Health Monitoring (SHM) for Wind Turbines**

---

## 1. Projektübersicht (Project Overview)

Dieses Projekt implementiert einen **Physics-Informed SHM Digital Twin (v2.0)** für die Windenergieanlage **Kelmarsh 1** (Nennleistung `2.050 kW`) auf Basis realer 10-Minuten-SCADA-Betriebsdaten (*Kelmarsh Wind Farm*, Open Source / CC BY 4.0).

Ziel ist die frühzeitige und fehlalarmarme Erkennung von **Leistungsverlusten**, **Blattvereisung (Blade Icing)**, **Pitch-Fehlern** und **mechanischer Degradation** durch einen kontinuierlichen Soll-Ist-Abgleich zwischen einer physikalisch validierten Leistungskennlinie und der gemessenen Wirkleistung.

---

## 2. Methodik & v2.0-Überwachungslogik (Methodology & Architecture)

### 2.1 Datenbereinigung & Physikalische Randbedingungen (*Physics-Informed Cutoff*)
- Analyse von **26.064 SCADA-Datensätzen** (10-Minuten-Mittelwerte) und Isolation des gesunden Normalbetriebs ($v \ge 3.5\,\text{m/s}$, $\text{Pitch} < 25^\circ$, $P > 10\,\text{kW}$) für das Training.
- **Physikalisches Cutoff-Gate im Live-Betrieb:** Wenn **`Wind < 3.5 m/s`** (unterhalb Cut-in) oder **`Pitch > 25.0°`** (Fahnenstellung / aerodynamische Abschaltung) gilt, wird die erwartete Soll-Leistung physikalisch auf **`0.0 kW`** gesetzt. Dadurch werden unrealistische ML-Extrapolationen und Fehlalarme bei Abschaltungen zuverlässig verhindert.

### 2.2 Digital-Twin-Modell (*Random Forest Regressor*)
- **Eingabeparameter (Features):** `Windgeschwindigkeit_ms`, `Umgebungstemperatur_C`, `Blattwinkel_Grad`, `Stunde`, `Monat`
- **Modellgüte auf ungesehenen Testdaten:**

| Metrik | Wert | Einordnung |
| :--- | :---: | :--- |
| **$R^2$-Score** | **`0.9904`** | 99,04 % erklärte Varianz der Leistungskennlinie |
| **MAE** | **`43.8 kW`** | ~2,1 % bezogen auf `2.050 kW` Nennleistung |
| **RMSE** | **`65.5 kW`** | Robuste Abbildung nichtlinearer Übergangsbereiche |

### 2.3 Dynamische, regimebasierte $3\sigma(v)$-Anomalieerkennung (v2.0)
- Berechnung der Leistungsabweichung:
  $$\text{Residuum} = P_{\text{Soll}} - P_{\text{Ist}}$$
- Statt eines einzelnen statischen Schwellenwerts (v1.0 Global: `±196.5 kW`) nutzt **v2.0** windgeschwindigkeitsabhängige **$3\sigma(v)$-Schwellenwerte** über **13 Wind-Regimes** von `(3, 4]` bis `(15, 25] m/s`.
- Im steilen Teillastbereich berücksichtigt $3\sigma(v)$ die höhere natürliche Streuung (geringere Fehlalarmrate), während im Nennleistungsbereich engere Toleranzen (z. B. `±54–93 kW` ab `11 m/s`) auch kleinere Leistungsverluste frühzeitig erkennen.
- **Anomalie-Bedingung:** Ein SHM-Alarm wird ausgelöst, wenn **`Wind >= 4.0 m/s`** und **`(P_Soll - P_Ist) > 3σ(v)`** erfüllt sind.

---

## 3. Modernisiertes Dark-SCADA-Dashboard (v2.0 UI/UX)

Die interaktive Streamlit-Anwendung (`app.py`) mit abgestimmtem dunklem SCADA-Theme (`.streamlit/config.toml`) bietet drei Diagnose-Ansichten:

- **SCADA Hero Card:** Live-Statusanzeige (`NORMALBETRIEB`, `SHM-ALARM`, `PHYSIK-CUTOFF`) sowie kompakte Telemetrie-Chips (Wind, Temperatur, Pitch, aktives Regime, $R^2$, MAE).
- **Schnell-Szenarien in der Seitenleiste:** Ein-Klick-Buttons für **`Normal`**, **`Icing`** (Blattvereisung bei Frost mit deutlichem Leistungsverlust) und **`Pitch`** (Fahnenstellung mit `Pitch > 25.0°` zur Demonstration des Physik-Cutoffs) zusätzlich zu allen manuellen SCADA-Reglern.
- **4 Glassmorphism-KPI-Karten:** Übersichtliche Anzeige von Soll-Leistung, Ist-Leistung (% Nennlast), Residuum und aktivem `3σ(v)`-Schwellenwert im Vergleich zum globalen v1.0-Limit.
- **Interaktive Plotly-Leistungskennlinie + $\pm 3\sigma(v)$-Toleranzband:** Dynamische Darstellung von Soll-Kennlinie, schattiertem `±3σ(v)`-Toleranzband, Cut-in-Linie (`3.5 m/s`), Soll-/Ist-Betriebspunkten sowie gedimmter `Pitch 0°`-Referenzkurve bei aktivem Pitch-Cutoff.
- **Tab `3σ(v)-Regime & Schwellenwerte`:** Interaktives Plotly-Balkendiagramm aller 13 Wind-Regimes mit Hervorhebung des aktiven Regimes, gestrichelter v1.0-Referenzlinie (`±196.5 kW`) und Vergleichstabelle.
- **Tab `System & Modell`:** Zusammenfassung der Modellmetriken, Features und v2.0-Regelwerke.

---

## 4. Visualisierungen & Entwicklungshistorie (Visuals)

### SHM-Anomalieerkennung auf SCADA-Testdaten (Leistungskennlinie & Residuen)
![SHM-Anomalieerkennung Leistungskennlinie](assets/anomaly_v1.png)

### Baseline-Dashboard (v1.0 Referenz vor dem Dark-SCADA-Redesign)
![Streamlit Dashboard v1.0 Referenz](assets/dashboard_v1.png)

---

## 5. Lokale Ausführung (Quickstart)

```bash
# 1. Abhängigkeiten installieren (inkl. streamlit, scikit-learn, pandas, joblib, plotly)
pip install -r requirements.txt

# 2. Streamlit-Anwendung starten
python -m streamlit run app.py
```
