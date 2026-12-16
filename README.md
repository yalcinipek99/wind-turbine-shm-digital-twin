# Windenergieanlagen SHM & Leistungskennlinien-Modellierung
**Physics-Informed Digital Twin & Residual-Based Structural Health Monitoring (SHM) for Wind Turbines**

## 1. Projektübersicht (Project Overview)
Dieses Projekt implementiert ein datengetriebenes **Structural Health Monitoring (SHM)**-System für Windenergieanlagen auf Basis realer SCADA-Betriebsdaten (*Kelmarsh Wind Farm*, Open Source / CC BY 4.0). Ziel ist die frühzeitige Erkennung von Leistungsverlusten, Blattvereisung (Blade Icing), Pitch-Fehlern und mechanischer Degradation durch einen Echtzeit-Abgleich zwischen physikalisch validierter Soll-Leistung und gemessener Ist-Leistung.

---

## 2. Methodik & Systemarchitektur (Methodology & Architecture)

1. **Datenbereinigung & Physikalische Filterung (*Physics-Informed Filtering*):**
   - Analyse von **26.064 SCADA-Datensätzen** (10-Minuten-Mittelwerte).
   - Isolation des gesunden *Normalbetriebs* ($v \ge 3.5\,\text{m/s}$, $\text{Blattwinkel} < 25^\circ$, $P > 10\,\text{kW}$) zur Vermeidung von Modellverzerrungen durch geplante Abschaltungen oder Netzabregelungen.
2. **Digital-Twin-Modellierung (*Random Forest Regressor*):**
   - Abbildung des nichtlinearen aerodynamischen und thermischen Anlagenverhaltens (Windgeschwindigkeit, Umgebungstemperatur, Blattwinkel, Tages-/Jahreszeit).
   - **Modellgüte auf ungesehenen Testdaten:**
     - **$R^2$-Score:** `0.9904`
     - **MAE:** `43.74 kW` (~2.1 % bezogen auf 2.050 kW Nennleistung)
     - **RMSE:** `65.50 kW`
3. **Statistische Anomalieerkennung ($3\sigma$-Residuenanalyse):**
   - Berechnung der Leistungsabweichung ($\text{Residuum} = P_{\text{Soll}} - P_{\text{Ist}}$).
   - Definition eines statistischen $3\sigma$-Schwellenwerts von **`196.46 kW`**, wodurch **2.74 %** (460 von 16.758) der Betriebspunkte als potenzielle Struktur-/Betriebsanomalien isoliert wurden.
4. **Interaktives Deployment (*Streamlit Web-App*):**
   - Bereitstellung des trainierten Modells als interaktives Diagnose-Dashboard für Betriebs- und Überwachungsingenieure.

---

## 3. Lokale Ausführung (Quickstart)

```bash
# 1. Abhängigkeiten installieren
pip install -r requirements.txt

# 2. Streamlit-Anwendung starten
streamlit run app.py
