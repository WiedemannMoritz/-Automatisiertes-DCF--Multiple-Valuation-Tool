# Automatisiertes DCF- & Multiple-Valuation-Tool

Automatisiertes Python-Tool zur fundamentalen Unternehmensbewertung mit Live-Marktdaten über `yfinance` und formatiertem Excel-Export inkl. **Football-Field-Chart**.

![Football Field Chart Beispiel (AAPL)](chart_preview.png)

## Funktionen
- **Automatische Kategorisierung:** Ordnet Unternehmen anhand von Sektor und Net Income automatisch als Industrie-, Finanz-, Immobilien- oder Wachstumsunternehmen ein.
- **Branchenspezifische Bewertungsmethoden:**
  - *Industrieunternehmen:* DCF (WACC & Terminal Value), EV/EBITDA, KGV
  - *Finanzunternehmen:* DDM (Gordon Growth), KBV, KGV
  - *Immobilienunternehmen:* Price/FFO
  - *Wachstumsunternehmen:* EV/Revenue
- **Peer-Group-Multiples:** Berechnet den Median über manuell eingegebene oder automatisch zugeordnete Branchen-/Sektor-Peers.
- **Automatisierter Excel-Output (`openpyxl`):**
  1. `Football-Field Chart` (Bewertungsspannen, 52-Wochen-Spanne & Durchschnittslinie)
  2. `Annahmen` (WACC, Beta, Steuersatz, Peer-Group, Multiples & Übersichtstabelle)
  3. `Chart_Daten` (Datenbasis für das Diagramm)

## Installation & Nutzung
```bash
git clone [https://github.com/WiedemannMoritz/Automatisiertes-DCF-Multiple-Valuation-Tool.git](https://github.com/WiedemannMoritz/Automatisiertes-DCF-Multiple-Valuation-Tool.git)
cd Automatisiertes-DCF-Multiple-Valuation-Tool
pip install -r requirements.txt
python Company_Valuation-engine.py
```

Nach dem Start den gewünschten Ticker (z. B. `AAPL`, `MSFT`, `SAP.DE`) sowie optional eigene Peer-Ticker eingeben. Die fertige Excel-Datei wird automatisch im Projektordner gespeichert.

---
*Hinweis zur Entwicklung: Die Bewertungslogik und Grundstruktur wurden eigenständig in Python umgesetzt; Gemini kam gezielt für Code-Reviews, Fehlerbehebung und die Optimierung der Excel-Formatierung zum Einsatz.*
