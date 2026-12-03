import pandas as pd
import yfinance as yf


#---------------------------------------------------------------------------------------------------
# 1. Ticker des gewünschten Unternehmen definieren
Ticker = input("Geben Sie den Ticker des zu bewertenden Unternehmen ein: ").strip().upper()
Peer_Eingabe = input("Peer-Group Ticker kommagetrennt eingeben (oder Enter für automatische Auswahl): ").strip().upper()

Unternehmen = yf.Ticker(Ticker)
Infos = Unternehmen.info

# Speichert alle verwendeten Annahmen für das Excel-Blatt "Annahmen"
Annahmen = {}


#---------------------------------------------------------------------------------------------------
# 2. Financials abrufen
guv = Unternehmen.financials
bilanz = Unternehmen.balance_sheet
cashflow = Unternehmen.cashflow


#---------------------------------------------------------------------------------------------------
# 3. Prüfung auf Art des Unternehmens
def Kategorisierung(Unternehmensinformation, guv):

    # Prüfen auf Fehler Daten
    if 'sector' not in Unternehmensinformation or 'Net Income' not in guv.index:
        return "Fehler"

    elif pd.isna(guv.loc["Net Income"].dropna().iloc[0]):
        return "Fehler"

    # Überprüfung ob Financial Service, Immobilien- oder Wachstumsunternehmen
    elif Unternehmensinformation['sector'] == 'Financial Services':
        return "Finanzunternehmen"

    elif Unternehmensinformation['sector'] == 'Real Estate':
        return "Immobilienunternehmen"

    elif guv.loc['Net Income'].dropna().iloc[0] < 0:
        return "Wachstumsunternehmen"

    # Sonst ist es ein Industrieunternehmen
    else:
        return "Industrieunternehmen"


#---------------------------------------------------------------------------------------------------
# 4. Zuordnung der notwendigen Bewertungsverfahren & Peer-Group
Methodenzuordnung = {"Finanzunternehmen" : ["DDM", "KBV", "KGV"], 
                     "Immobilienunternehmen" : ["Price/FFO"], 
                     "Wachstumsunternehmen" : ["EV/Revenue"], 
                     "Industrieunternehmen": ["DCF", "EV/EBITDA", "KGV"]}

# Standard-Peers nach Branche und Sektor (falls keine eigenen Ticker eingegeben werden)
Branchen_Peers = {
    "Consumer Electronics" : ["MSFT", "GOOGL", "SONY", "DELL", "HPQ"],
    "Software - Infrastructure" : ["MSFT", "ORCL", "ADBE", "CRM", "SNPS"],
    "Software - Application" : ["CRM", "INTU", "NOW", "SAP", "ADBE"],
    "Semiconductors" : ["NVDA", "AMD", "INTC", "AVGO", "QCOM", "TXN"],
    "Internet Content & Information" : ["GOOGL", "META", "NFLX", "BIDU", "SNAP"],
    "Internet Retail" : ["AMZN", "BABA", "MELI", "EBAY", "ETSY"],
    "Auto Manufacturers" : ["TSLA", "TM", "GM", "F", "MBG.DE", "BMW.DE"],
    "Banks - Diversified" : ["JPM", "BAC", "WFC", "C", "GS", "MS"],
    "Drug Manufacturers - General" : ["JNJ", "LLY", "PFE", "MRK", "ABBV", "NVO"],
}

Sektor_Peers = {
    "Technology" : ["AAPL", "MSFT", "GOOGL", "NVDA", "ORCL", "AVGO"],
    "Financial Services" : ["JPM", "BAC", "WFC", "GS", "MS", "BLK"],
    "Real Estate" : ["PLD", "AMT", "EQIX", "SPG", "O", "PSA"],
    "Healthcare" : ["UNH", "JNJ", "LLY", "ABBV", "MRK", "PFE"],
    "Consumer Cyclical" : ["AMZN", "TSLA", "HD", "MCD", "NKE", "LOW"],
    "Consumer Defensive" : ["PG", "KO", "PEP", "WMT", "COST", "CL"],
    "Communication Services" : ["GOOGL", "META", "NFLX", "DIS", "TMUS", "VZ"],
    "Industrials" : ["CAT", "HON", "UNP", "UPS", "GE", "SIEMENS.NS"],
    "Energy" : ["XOM", "CVX", "COP", "SLB", "EOG", "SHEL"],
    "Utilities" : ["NEE", "DUK", "SO", "D", "AEP", "EXC"],
    "Basic Materials" : ["LIN", "APD", "SHW", "FCX", "NEM", "ECL"],
}


def erstelle_Peer_Group(Ticker, Information, Peer_Eingabe):

    if Peer_Eingabe:
        peers = [p.strip() for p in Peer_Eingabe.split(",") if p.strip() and p.strip() != Ticker]
        Annahmen["Peer_Quelle"] = "Manuelle Eingabe"
    else:
        branche = Information.get("industry", "")
        sektor = Information.get("sector", "")

        if branche in Branchen_Peers:
            peers = [p for p in Branchen_Peers[branche] if p != Ticker]
            Annahmen["Peer_Quelle"] = f"Automatisch (Branche: {branche})"
        elif sektor in Sektor_Peers:
            peers = [p for p in Sektor_Peers[sektor] if p != Ticker]
            Annahmen["Peer_Quelle"] = f"Automatisch (Sektor: {sektor})"
        else:
            peers = []
            Annahmen["Peer_Quelle"] = "Keine Peers gefunden (Fallback auf eigene Multiples)"

    Annahmen["Peer_Liste"] = peers
    return peers


def lade_Peer_Daten(Peer_Liste, lade_cashflow=False):

    Peer_Infos = {}
    Peer_Cashflows = {}

    if Peer_Liste:
        print(f"Lade Peer-Group Daten für: {', '.join(Peer_Liste)} ...")

    for p in Peer_Liste:
        try:
            t = yf.Ticker(p)
            Peer_Infos[p] = t.info
            if lade_cashflow:
                Peer_Cashflows[p] = t.cashflow
        except:
            continue

    return Peer_Infos, Peer_Cashflows


#---------------------------------------------------------------------------------------------------
# 5. Definition von Multiples und Kennzahlen (Peer-Median mit Fallback)
def berechne_Peer_Multiple(Peer_Infos, key, Information, Methodenname):

    werte = []
    for p, p_info in Peer_Infos.items():
        val = p_info.get(key)
        if isinstance(val, (int, float)) and not pd.isna(val) and val > 0:
            werte.append(val)

    if werte:
        median_val = float(pd.Series(werte).median())
        Annahmen[f"{Methodenname}_Quelle"] = f"Peer-Median ({len(werte)} Peers)"
        return median_val

    # Fallback auf eigenes Multiple, falls keine Peer-Daten vorliegen
    try:
        eigen_val = Information[key]
        if eigen_val is not None and not pd.isna(eigen_val):
            Annahmen[f"{Methodenname}_Quelle"] = "Eigenes Multiple (Fallback)"
            return eigen_val
        return "Fehler"
    except:
        return "Fehler"


def berechne_KGV(Information, Peer_Infos):
    return berechne_Peer_Multiple(Peer_Infos, "trailingPE", Information, "KGV")


def berechne_KBV(Information, Peer_Infos):
    return berechne_Peer_Multiple(Peer_Infos, "priceToBook", Information, "KBV")


def berechne_EV_Revenue(Information, Peer_Infos):
    return berechne_Peer_Multiple(Peer_Infos, "enterpriseToRevenue", Information, "EV/Revenue")


def berechne_EV_EBITDA(Information, Peer_Infos):
    return berechne_Peer_Multiple(Peer_Infos, "enterpriseToEbitda", Information, "EV/EBITDA")


def berechne_FFO(cf):

    try:
        ni_row = "Net Income From Continuing Operations" if "Net Income From Continuing Operations" in cf.index else "Net Income"
        FFO = cf.loc[ni_row].dropna().iloc[0] + cf.loc["Depreciation And Amortization"].dropna().iloc[0]
        return FFO
    except:
        return None


def Price_FFO(Information, cashflow, Peer_Infos, Peer_Cashflows):

    werte = []
    for p, p_info in Peer_Infos.items():
        try:
            p_price = p_info.get("marketCap")
            p_ffo = berechne_FFO(Peer_Cashflows[p])
            if p_price and p_ffo and p_ffo > 0:
                werte.append(p_price / p_ffo)
        except:
            continue

    if werte:
        Annahmen["Price/FFO_Quelle"] = f"Peer-Median ({len(werte)} Peers)"
        return float(pd.Series(werte).median())

    # Fallback auf eigenes Price/FFO
    try:
        Price = Information["marketCap"]
        FFO = berechne_FFO(cashflow)
        if FFO and FFO > 0:
            Annahmen["Price/FFO_Quelle"] = "Eigenes Multiple (Fallback)"
            return Price / FFO
        return "Fehler"
    except:
        return "Fehler"


def hole_Risk_free_Rate():

    if "Risk_free_Rate" in Annahmen:
        return Annahmen["Risk_free_Rate"]

    try:
        rfr = yf.Ticker("^TNX").info.get("previousClose") / 100
        Annahmen["Risk_free_Rate"] = rfr
        return rfr
    except:
        Annahmen["Risk_free_Rate"] = 0.042
        return 0.042


def Cost_of_Equity(Information):

    try:
        Risk_free_Rate = hole_Risk_free_Rate()
        Beta = Information["beta"]
        Marktrisikopraemie = 0.06
        coe = Risk_free_Rate + (Beta * Marktrisikopraemie)

        Annahmen["Beta"] = Beta
        Annahmen["Marktrisikopraemie"] = Marktrisikopraemie
        Annahmen["Cost_of_Equity"] = coe
        return coe

    except:
        return "Fehler"


#---------------------------------------------------------------------------------------------------
# 6. Definieren von Bewertungsmethoden
def DDM(Information):

    try:
        Dividende = Information["dividendRate"]
        g = 0.03
        r = Cost_of_Equity(Information)

        if r == "Fehler" or r <= g:
            return "Fehler"

        Annahmen["Dividende"] = Dividende
        Annahmen["g_DDM"] = g
        return Dividende * (1 + g) / (r - g)

    except:
        return "Fehler"


def DCF(Information, cashflow, guv):

    try:
        total_debt = Information.get("totalDebt") or 0
        market_cap = Information.get("marketCap") or 0
        Gesamtgewicht = total_debt + market_cap

        coe = Cost_of_Equity(Information)
        if coe == "Fehler" or pd.isna(coe) or Gesamtgewicht <= 0:
            return "Fehler"

        Tax_rate = 0.25
        Annahmen["Tax_rate"] = Tax_rate

        # Überprüfung, ob es Schulden gibt und ggf anpassung des WACC
        if total_debt <= 0:
            WACC = coe
            Annahmen["Cost_of_Debt"] = 0.0

        else:
            # Überprüfung, ob es Interest Expenses gibt (häufig NAN) mit Fallbacks auf andere (ähnliche) Bezeichungen
            interest_expense = None
            for row_name in ["Interest Expense", "Interest Expense Non Operating", "Net Non Operating Interest Expense"]:
                if row_name in guv.index:
                    series = guv.loc[row_name].dropna()
                    if not series.empty:
                        interest_expense = abs(series.iloc[0])
                        break                    

            if interest_expense is not None:
                Cost_of_Debt = (interest_expense / total_debt) * (1 - Tax_rate)
            else:
                # Fallback: Risikofreier Zins + 1.5% Spread
                Risk_free_Rate = hole_Risk_free_Rate()
                Cost_of_Debt = (Risk_free_Rate + 0.015) * (1 - Tax_rate)

            Annahmen["Cost_of_Debt"] = Cost_of_Debt
            WACC = (total_debt / Gesamtgewicht * Cost_of_Debt) + (market_cap / Gesamtgewicht * coe)

        Annahmen["WACC"] = WACC

        # Berechnung des Free Cashflows
        FCF = cashflow.loc["Free Cash Flow"].dropna().iloc[0]
        Sum_CF = 0
        g1 = 0.04
        for jahr in range(1, 5):
            Sum_CF += FCF * (1 + g1)**jahr / (1 + WACC)**jahr

        # Berechnung des Terminal Value
        g = 0.04
        if WACC <= g:
            return "Fehler"

        Terminal_Value = FCF * (1 + g1)**4 * (1 + g) / (WACC - g) / (1 + WACC)**4

        Annahmen["FCF"] = FCF
        Annahmen["g1"] = g1
        Annahmen["g_Terminal"] = g

        # Berechnung Enterprise Value mit Terminal Value und Sum of Free Cashflows
        EV = Terminal_Value + Sum_CF
        return EV

    except:
        return "Fehler"


#---------------------------------------------------------------------------------------------------
# 7. Abrufen der zugeteilten Bewertungsmethoden zu jeweiliger Unternehmensart
def Unternehmensbewertung(Information, guv, cashflow, Kategorisierung):

    try:
        Unternehmensart = Kategorisierung(Information, guv)
        Annahmen["Unternehmensart"] = Unternehmensart
        Notwendige_Berechnungen = Methodenzuordnung[Unternehmensart]

        # Peer-Group bestimmen und laden
        Peer_Liste = erstelle_Peer_Group(Ticker, Information, Peer_Eingabe)
        braucht_cf = "Price/FFO" in Notwendige_Berechnungen
        Peer_Infos, Peer_Cashflows = lade_Peer_Daten(Peer_Liste, lade_cashflow=braucht_cf)

        Ergebnisse = {}
        for i in Notwendige_Berechnungen:

            if i == "KGV":
                Ergebnisse[i] = berechne_KGV(Information, Peer_Infos)

            elif i == "KBV":
                Ergebnisse[i] = berechne_KBV(Information, Peer_Infos)

            elif i == "EV/Revenue":
                Ergebnisse[i] = berechne_EV_Revenue(Information, Peer_Infos)

            elif i == "EV/EBITDA":
                Ergebnisse[i] = berechne_EV_EBITDA(Information, Peer_Infos)

            elif i == "Price/FFO":
                Ergebnisse[i] = Price_FFO(Information, cashflow, Peer_Infos, Peer_Cashflows)

            elif i == "DDM":
                Ergebnisse[i] = DDM(Information)
                
            elif i == "DCF":
                Ergebnisse[i] = DCF(Information, cashflow, guv)
            
        Annahmen["Roh_Ergebnisse"] = Ergebnisse
        return Ergebnisse

    except:
        return "Fehler"


#---------------------------------------------------------------------------------------------------
# 8. Normierung der Ergebnisse
def normiere_zu_aktienkurs(roh_Ergebnisse, Information, cashflow):

    if roh_Ergebnisse == "Fehler":
        return "Fehler"

    try:
        # Benötigte Werte
        total_debt = Information.get("totalDebt") or 0
        total_cash = Information.get("totalCash") or 0
        net_debt = total_debt - total_cash
        shares_outstanding = Information.get("sharesOutstanding") or 0
        eps = Information.get("trailingEps") or 0
        Low_52 = Information.get("fiftyTwoWeekLow") or 0
        High_52 = Information.get("fiftyTwoWeekHigh") or 0
        book_value = Information.get("bookValue") or 0
        EBITDA = Information.get("ebitda") or 0
        revenue = Information.get("totalRevenue") or 0

        Annahmen["Net_Debt"] = net_debt
        Annahmen["Shares_Outstanding"] = shares_outstanding
        Annahmen["EPS"] = eps
        Annahmen["Book_Value"] = book_value
        Annahmen["EBITDA"] = EBITDA
        Annahmen["Revenue"] = revenue

        normierte_Ergebnisse = {}

        # Umrechnungen
        if "DCF" in roh_Ergebnisse and roh_Ergebnisse["DCF"] != "Fehler":
            Basis_DCF = (roh_Ergebnisse["DCF"] - net_debt) / shares_outstanding
            normierte_Ergebnisse["DCF"] = {"Min": 0.85 * Basis_DCF, 
                                           "Base" : Basis_DCF, 
                                           "Max" : 1.15 * Basis_DCF}

        if "DDM" in roh_Ergebnisse and roh_Ergebnisse["DDM"] != "Fehler":
            Basis_DDM = roh_Ergebnisse["DDM"]
            normierte_Ergebnisse["DDM"] = {"Min": 0.85 * Basis_DDM, 
                                           "Base" : Basis_DDM, 
                                           "Max" : 1.15 * Basis_DDM}

        if "KGV" in roh_Ergebnisse and roh_Ergebnisse["KGV"] != "Fehler":
            Basis_KGV = roh_Ergebnisse["KGV"] * eps
            normierte_Ergebnisse["KGV"] = {"Min" : Basis_KGV * 0.8, 
                                           "Base" : Basis_KGV, 
                                           "Max" : Basis_KGV * 1.2}

        if "KBV" in roh_Ergebnisse and roh_Ergebnisse["KBV"] != "Fehler":
            Basis_KBV = roh_Ergebnisse["KBV"] * book_value
            normierte_Ergebnisse["KBV"] = {"Min" : Basis_KBV * 0.8, 
                                           "Base" : Basis_KBV, 
                                           "Max" : Basis_KBV * 1.2}

        if "EV/EBITDA" in roh_Ergebnisse and roh_Ergebnisse["EV/EBITDA"] != "Fehler":
            Basis_EV_EBITDA = (roh_Ergebnisse["EV/EBITDA"] * EBITDA - net_debt) / shares_outstanding
            normierte_Ergebnisse["EV/EBITDA"] = {"Min": Basis_EV_EBITDA * 0.8, 
                                                 "Base" : Basis_EV_EBITDA, 
                                                 "Max" : Basis_EV_EBITDA * 1.2}

        if "EV/Revenue" in roh_Ergebnisse and roh_Ergebnisse["EV/Revenue"] != "Fehler":
            Basis_EV_Revenue = (roh_Ergebnisse["EV/Revenue"] * revenue - net_debt) / shares_outstanding
            normierte_Ergebnisse["EV/Revenue"] = {"Min": Basis_EV_Revenue * 0.8, 
                                                  "Base" : Basis_EV_Revenue, 
                                                  "Max" : Basis_EV_Revenue * 1.2}

        if "Price/FFO" in roh_Ergebnisse and roh_Ergebnisse["Price/FFO"] != "Fehler":
            ffo = berechne_FFO(cashflow)
            if ffo:
                Basis_Price_FFO = (roh_Ergebnisse["Price/FFO"] * ffo) / shares_outstanding
                normierte_Ergebnisse["Price/FFO"] = {"Min": Basis_Price_FFO * 0.8, 
                                                     "Base" : Basis_Price_FFO, 
                                                     "Max" : Basis_Price_FFO * 1.2}

        normierte_Ergebnisse["High/Low"] = {"High_52" : High_52, 
                                            "Low_52" : Low_52}
        
        return normierte_Ergebnisse
    
    except:
        return "Fehler"


#---------------------------------------------------------------------------------------------------
# 9. Generieren des Outputs
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.label import DataLabelList, DataLabel
from openpyxl.chart.text import RichText
from openpyxl.drawing.text import (
    Paragraph,
    ParagraphProperties,
    CharacterProperties,
    Font as DrawingFont,
)
from openpyxl.drawing.line import LineProperties

# Währungseinstellung automatisch nach Ticker-Währung (Fallback "$")
Waehrungssymbole = {"USD": "$", "EUR": "€", "GBP": "£", "CHF": "CHF "}
WAEHRUNG = Waehrungssymbole.get(Infos.get("currency", "USD"), "$")
NUM_FMT = f'"{WAEHRUNG}"#,##0.00'


def make_text_props(size_pt=10, bold=True, color="595959", font_name="Calibri", algn=None):
    """Hilfsfunktion für konsistente Schriftformatierung im Excel-Diagramm."""
    font = DrawingFont(typeface=font_name)
    cp = CharacterProperties(latin=font, sz=int(size_pt * 100), b=bold, solidFill=color)
    pPr = ParagraphProperties(defRPr=cp, algn=algn)
    return RichText(p=[Paragraph(pPr=pPr, endParaRPr=cp, r=[])])


# Daten berechnen
normierte_Ergebnisse = normiere_zu_aktienkurs(
    Unternehmensbewertung(Infos, guv, cashflow, Kategorisierung),
    Infos,
    cashflow,
)

if normierte_Ergebnisse == "Fehler":
    print(f"Bewertung für '{Ticker}' fehlgeschlagen – Daten unvollständig.")
    raise SystemExit

wb = Workbook()
ws1 = wb.active
ws1.title = "Football-Field Chart"
ws2 = wb.create_sheet("Annahmen")
ws_daten = wb.create_sheet("Chart_Daten")  # Ausgelagert, damit ws1 sauber bleibt

# Gitternetzlinien ausblenden & hellblauen Header-Banner in Zeile 1 anlegen
ws1.views.sheetView[0].showGridLines = False
ws1.merge_cells("A1:Q1")
ws1["A1"] = f"Football Field Chart – {Infos.get('shortName', Ticker)} ({Ticker})"
ws1["A1"].font = Font(name="Calibri", size=16, bold=True, color="4472C4")
ws1["A1"].fill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")
ws1["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws1.row_dimensions[1].height = 28

Summe = 0
Anzahl = 0
for Method, Werte in normierte_Ergebnisse.items():
    if Method != "High/Low":
        Summe += Werte["Base"]
        Anzahl += 1

Durchschnitt = Summe / Anzahl if Anzahl > 0 else 0

# Zweizeiliger Titel für die Durchschnittslinie mit deutschem Kommaformat
avg_wert_str = f"{Durchschnitt:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
avg_label_text = f"Average Valuation:\n{WAEHRUNG}{avg_wert_str}"
ws_daten.append(["Methode", "Basis (Min)", "Spanne", "Max", avg_label_text])

balken_positionen = []
for Methode, Werte in normierte_Ergebnisse.items():
    if Methode != "High/Low":
        Spanne = Werte["Max"] - Werte["Min"]
        ws_daten.append([Methode, Werte["Min"], Spanne, Werte["Max"], Durchschnitt])
        balken_positionen.append((Werte["Min"], Werte["Max"]))
    else:
        Spanne = Werte["High_52"] - Werte["Low_52"]
        ws_daten.append(["52 Week High/Low", Werte["Low_52"], Spanne, Werte["High_52"], Durchschnitt])
        balken_positionen.append((Werte["Low_52"], Werte["High_52"]))

anzahl_zeilen = len(normierte_Ergebnisse) + 1

# Zahlenformat auf die Datenzellen anwenden
for row in ws_daten.iter_rows(min_row=2, max_row=anzahl_zeilen, min_col=2, max_col=5):
    for cell in row:
        cell.number_format = NUM_FMT

# --- 1. Gestapeltes Säulendiagramm (Floating Bars) ---
chart = BarChart()
chart.type = "col"
chart.grouping = "stacked"
chart.overlap = 100
chart.title = None          # Titel steht im Banner oben (Zeile 1)
chart.legend = None
chart.gapWidth = 140
chart.width = 24
chart.height = 14

data = Reference(ws_daten, min_col=2, min_row=1, max_col=3, max_row=anzahl_zeilen)
categories = Reference(ws_daten, min_col=1, min_row=2, max_row=anzahl_zeilen)
chart.add_data(data, titles_from_data=True)
chart.set_categories(categories)

# Unsichtbare Basis-Serie -> liefert über dLblPos="inEnd" die Min-Werte direkt UNTER den Balken
basis_serie = chart.series[0]
basis_serie.graphicalProperties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))
basis_serie.dLbls = DataLabelList(
    showVal=True,
    showCatName=False,
    showSerName=False,
    showPercent=False,
    showLegendKey=False,
    dLblPos="inEnd",
    numFmt=NUM_FMT,
    txPr=make_text_props(size_pt=10, bold=True, color="404040"),
)

# Sichtbare dunkelblaue Spanne-Balken (ohne eigenes Label)
span_serie = chart.series[1]
span_serie.graphicalProperties = GraphicalProperties(solidFill="13294B", ln=LineProperties(noFill=True))
span_serie.dLbls = DataLabelList(
    showVal=False, showCatName=False, showSerName=False, showPercent=False, showLegendKey=False
)

# Diagramm- und Achsen-Design
chart.graphicalProperties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))
chart.plot_area.graphicalProperties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))

chart.y_axis.delete = False
chart.y_axis.axPos = "l"
chart.y_axis.majorGridlines = None
chart.y_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(noFill=True))
chart.y_axis.majorTickMark = "none"
chart.y_axis.minorTickMark = "none"
chart.y_axis.tickLblPos = "nextTo"
chart.y_axis.scaling.min = 0
chart.y_axis.number_format = NUM_FMT
chart.y_axis.txPr = make_text_props(size_pt=10, bold=True, color="595959")

chart.x_axis.delete = False
chart.x_axis.axPos = "b"
chart.x_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill="D9D9D9", w=9525))
chart.x_axis.majorTickMark = "none"
chart.x_axis.minorTickMark = "none"
chart.x_axis.tickLblPos = "low"
chart.x_axis.txPr = make_text_props(size_pt=10, bold=True, color="595959")

# --- 2. Liniendiagramm für Max-Labels (unsichtbar) & Durchschnittslinie (orange) ---
line_chart = LineChart()
data_line = Reference(ws_daten, min_col=4, min_row=1, max_col=5, max_row=anzahl_zeilen)
line_chart.add_data(data_line, titles_from_data=True)
line_chart.set_categories(categories)

# Unsichtbare Max-Linie -> liefert die Max-Werte sauber ÜBER jedem Balken
max_serie = line_chart.series[0]
max_serie.graphicalProperties = GraphicalProperties(ln=LineProperties(noFill=True))
max_serie.marker.symbol = "none"
max_serie.dLbls = DataLabelList(
    showVal=True,
    showCatName=False,
    showSerName=False,
    showPercent=False,
    showLegendKey=False,
    dLblPos="t",
    numFmt=NUM_FMT,
    txPr=make_text_props(size_pt=10, bold=True, color="404040"),
)

# Gestrichelte orange Durchschnittslinie
avg_serie = line_chart.series[1]
avg_serie.graphicalProperties = GraphicalProperties(
    ln=LineProperties(solidFill="ED7D31", prstDash="dash", w=28575)
)
avg_serie.marker.symbol = "none"

# Oranges Label automatisch an dem Balken platzieren, der den meisten freien Platz zur Linie hat
freie_oberhalb = [(i, max_w) for i, (min_w, max_w) in enumerate(balken_positionen) if max_w < Durchschnitt]
freie_unterhalb = [(i, min_w) for i, (min_w, max_w) in enumerate(balken_positionen) if min_w > Durchschnitt]

if freie_oberhalb:
    label_idx = min(freie_oberhalb, key=lambda x: x[1])[0]
    label_pos = "t"
elif freie_unterhalb:
    label_idx = max(freie_unterhalb, key=lambda x: x[1])[0]
    label_pos = "b"
else:
    label_idx = 0
    label_pos = "t"

avg_serie.dLbls = DataLabelList(
    showVal=False, showCatName=False, showSerName=False, showPercent=False, showLegendKey=False
)
avg_serie.dLbls.dLbl = [
    DataLabel(
        idx=label_idx,
        showSerName=True,
        showVal=False,
        showCatName=False,
        showPercent=False,
        showLegendKey=False,
        dLblPos=label_pos,
        txPr=make_text_props(size_pt=11, bold=True, color="ED7D31", algn="l"),
    )
]

chart += line_chart
ws1.add_chart(chart, "B3")


#---------------------------------------------------------------------------------------------------
# 10. Tabellenblatt "Annahmen" automatisch befüllen
ws2.views.sheetView[0].showGridLines = False
ws2.merge_cells("A1:E1")
ws2["A1"] = f"Bewertungsannahmen – {Infos.get('shortName', Ticker)} ({Ticker})"
ws2["A1"].font = Font(name="Calibri", size=16, bold=True, color="4472C4")
ws2["A1"].fill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")
ws2["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws2.row_dimensions[1].height = 28

sektion_fill = PatternFill(start_color="13294B", end_color="13294B", fill_type="solid")
sektion_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
header_fill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")
bold_font = Font(name="Calibri", size=10, bold=True, color="13294B")
normal_font = Font(name="Calibri", size=10, color="404040")
duenn_border = Border(bottom=Side(style="thin", color="D9D9D9"))

zeile = 3


def schreibe_sektion(titel, spalten_ende="D"):
    global zeile
    ws2.merge_cells(f"A{zeile}:{spalten_ende}{zeile}")
    ws2[f"A{zeile}"] = titel
    ws2[f"A{zeile}"].font = sektion_font
    ws2[f"A{zeile}"].fill = sektion_fill
    ws2[f"A{zeile}"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws2.row_dimensions[zeile].height = 22
    zeile += 1


def schreibe_zeile(parameter, wert, num_fmt=None, hinweis=""):
    global zeile
    ws2[f"A{zeile}"] = parameter
    ws2[f"B{zeile}"] = wert
    ws2[f"C{zeile}"] = hinweis

    ws2[f"A{zeile}"].font = bold_font
    ws2[f"B{zeile}"].font = normal_font
    ws2[f"C{zeile}"].font = normal_font
    ws2[f"B{zeile}"].alignment = Alignment(horizontal="right")

    if num_fmt and isinstance(wert, (int, float)):
        ws2[f"B{zeile}"].number_format = num_fmt

    for col in ["A", "B", "C", "D"]:
        ws2[f"{col}{zeile}"].border = duenn_border

    ws2.row_dimensions[zeile].height = 19
    zeile += 1


# 1. Unternehmensübersicht
schreibe_sektion("1. Unternehmensübersicht")
aktueller_kurs = Infos.get("currentPrice") or Infos.get("regularMarketPrice") or "k. A."
schreibe_zeile("Unternehmen", Infos.get("shortName", Ticker))
schreibe_zeile("Ticker", Ticker)
schreibe_zeile("Sektor", Infos.get("sector", "k. A."))
schreibe_zeile("Branche", Infos.get("industry", "k. A."))
schreibe_zeile("Kategorisierung", Annahmen.get("Unternehmensart", "k. A."))
schreibe_zeile("Aktueller Aktienkurs", aktueller_kurs, NUM_FMT)
schreibe_zeile("Durchschnittliche Bewertung", Durchschnitt, NUM_FMT, "Mittelwert aller Base-Werte")
zeile += 1

# 2. Kapitalkosten & DCF-Annahmen
schreibe_sektion("2. Kapitalkosten & Modellannahmen")
schreibe_zeile("Risikofreier Zins (10Y US Treasury)", Annahmen.get("Risk_free_Rate", "k. A."), "0.00%", "^TNX")
schreibe_zeile("Beta", Annahmen.get("Beta", "k. A."), "0.00")
schreibe_zeile("Marktrisikoprämie", Annahmen.get("Marktrisikopraemie", 0.06), "0.00%", "Pauschale Annahme")
schreibe_zeile("Eigenkapitalkosten (Cost of Equity)", Annahmen.get("Cost_of_Equity", "k. A."), "0.00%")
schreibe_zeile("Fremdkapitalkosten (nach Steuern)", Annahmen.get("Cost_of_Debt", "k. A."), "0.00%")
schreibe_zeile("Steuersatz (Tax Rate)", Annahmen.get("Tax_rate", 0.25), "0.00%")
schreibe_zeile("WACC", Annahmen.get("WACC", "k. A."), "0.00%")
schreibe_zeile("Free Cash Flow (Basisjahr)", Annahmen.get("FCF", "k. A."), f'"{WAEHRUNG}"#,##0')
schreibe_zeile("FCF-Wachstum Jahre 1–4 (g1)", Annahmen.get("g1", "k. A."), "0.00%")
schreibe_zeile("Ewiges Wachstum (Terminal g)", Annahmen.get("g_Terminal", "k. A."), "0.00%")
schreibe_zeile("Net Debt (Schulden - Cash)", Annahmen.get("Net_Debt", "k. A."), f'"{WAEHRUNG}"#,##0')
schreibe_zeile("Ausstehende Aktien", Annahmen.get("Shares_Outstanding", "k. A."), "#,##0")
zeile += 1

# 3. Peer-Group & verwendete Multiples
schreibe_sektion("3. Peer-Group & Bewertungsmethoden")
peer_text = ", ".join(Annahmen.get("Peer_Liste", [])) if Annahmen.get("Peer_Liste") else "Keine"
schreibe_zeile("Verwendete Peer-Group", peer_text, hinweis=Annahmen.get("Peer_Quelle", ""))

roh_werte = Annahmen.get("Roh_Ergebnisse", {})
for methode, roh_val in roh_werte.items():
    if methode in ["KGV", "KBV", "EV/EBITDA", "EV/Revenue", "Price/FFO"]:
        quelle = Annahmen.get(f"{methode}_Quelle", "")
        schreibe_zeile(f"Multiple {methode}", roh_val, "0.00x", quelle)

zeile += 1

# 4. Ergebnisübersicht je Methode (Min / Base / Max)
schreibe_sektion("4. Normierte Bewertungsergebnisse je Aktie", spalten_ende="D")
for col_idx, text in enumerate(["Methode", "Min", "Base", "Max"], start=1):
    cell = ws2.cell(row=zeile, column=col_idx, value=text)
    cell.font = bold_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="right" if col_idx > 1 else "left")
zeile += 1

for Methode, Werte in normierte_Ergebnisse.items():
    if Methode != "High/Low":
        ws2.cell(row=zeile, column=1, value=Methode).font = bold_font
        for idx, key in enumerate(["Min", "Base", "Max"], start=2):
            c = ws2.cell(row=zeile, column=idx, value=Werte[key])
            c.font = normal_font
            c.number_format = NUM_FMT
    else:
        ws2.cell(row=zeile, column=1, value="52 Week High/Low").font = bold_font
        c_min = ws2.cell(row=zeile, column=2, value=Werte["Low_52"])
        c_base = ws2.cell(row=zeile, column=3, value=aktueller_kurs)
        c_max = ws2.cell(row=zeile, column=4, value=Werte["High_52"])
        for c in [c_min, c_base, c_max]:
            c.font = normal_font
            if isinstance(c.value, (int, float)):
                c.number_format = NUM_FMT

    for col_idx in range(1, 5):
        ws2.cell(row=zeile, column=col_idx).border = duenn_border
    zeile += 1

# Spaltenbreiten für "Annahmen" und "Chart_Daten" sauber setzen
ws2.column_dimensions["A"].width = 36
ws2.column_dimensions["B"].width = 22
ws2.column_dimensions["C"].width = 36
ws2.column_dimensions["D"].width = 18

ws_daten.column_dimensions["A"].width = 22
ws_daten.column_dimensions["B"].width = 16
ws_daten.column_dimensions["C"].width = 16
ws_daten.column_dimensions["D"].width = 16
ws_daten.column_dimensions["E"].width = 24

wb.save(f"Unternehmensbewertung_{Ticker}.xlsx")
print("Excel-Datei wurde erfolgreich erstellt!")