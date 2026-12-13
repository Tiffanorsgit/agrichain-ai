"""Fill the Sai University CDS 421 mini-project template with the Agrichain AI report.

Usage:  python docs/build_docx_report.py
Reads the template from Downloads, figures from docs/fig and app screenshots from presentation/img,
model numbers from agrichain/models/metrics.json, and writes docs/Agrichain_AI_Mini_Project_Report.docx.
Open it in Word and press F9 (or run update_fields.ps1) to refresh the contents and figure lists.
"""
import copy
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(r"C:\Users\Tiffano\Downloads\Sai_University_CDS421_Mini_Project_Report_Template_Revised.docx")
OUT = ROOT / "docs" / "Agrichain_AI_Mini_Project_Report.docx"
FIG = ROOT / "docs" / "fig"
IMG = ROOT / "presentation" / "img"
M = json.loads((ROOT / "agrichain" / "models" / "metrics.json").read_text())

TITLE = "Agrichain AI: Intelligent Farm-to-Market Supply Chain Management and Price Forecasting"
STUDENT, ROLL = "Tiffano R S", "230200045"
PR = M["price"]["results"]
GB1, GB7 = PR["Gradient Boosting"]["1-day"], PR["Gradient Boosting"]["7-day"]
NV7 = PR["Naive (yesterday)"]["7-day"]
SP = M["spoilage"]["results"]["Gradient Boosting"]
DM = M["demand"]["results"]

doc = Document(TEMPLATE)
body = doc.element.body
CONTENT_W = 9504  # twips between the template's margins

# ------------------------------------------------------------------ styles
st = doc.styles
if "Code" not in [s.name for s in st]:
    s = st.add_style("Code", WD_STYLE_TYPE.PARAGRAPH)
    s.base_style = st["Normal"]
    s.font.name = "Consolas"
    s.font.size = Pt(8.5)
    s.paragraph_format.space_after = Pt(0)
    s.paragraph_format.line_spacing = 1.0
    s.paragraph_format.left_indent = Inches(0.15)
    s.element.get_or_add_pPr().append(
        _shd := OxmlElement("w:shd"))
    _shd.set(qn("w:val"), "clear"); _shd.set(qn("w:color"), "auto"); _shd.set(qn("w:fill"), "F2F5F7")
for name in ("Figure Caption", "Table Caption"):
    if name not in [s.name for s in st]:
        s = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        s.base_style = st["Caption"]
        s.next_paragraph_style = st["Normal"]
        s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        s.paragraph_format.space_before = Pt(4)
        s.paragraph_format.space_after = Pt(10)
        s.font.color.rgb = RGBColor(0x0C, 0x52, 0x7D)
st["Table Caption"].paragraph_format.keep_with_next = True
st["Table Caption"].paragraph_format.space_before = Pt(8)
st["Table Caption"].paragraph_format.space_after = Pt(4)

# ------------------------------------------------------------------ numbering (restartable numbered lists)
numbering = doc.part.numbering_part.element
LIST_NUMBER_ABSTRACT = "7"  # numId 5 -> abstractNum 7 is the List Number style's list


def new_num():
    ids = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
    nid = max(ids) + 1
    num = OxmlElement("w:num"); num.set(qn("w:numId"), str(nid))
    a = OxmlElement("w:abstractNumId"); a.set(qn("w:val"), LIST_NUMBER_ABSTRACT); num.append(a)
    ov = OxmlElement("w:lvlOverride"); ov.set(qn("w:ilvl"), "0")
    so = OxmlElement("w:startOverride"); so.set(qn("w:val"), "1"); ov.append(so); num.append(ov)
    numbering.append(num)
    return nid


# ------------------------------------------------------------------ building blocks
_anchor = None  # new content is inserted before this element
counters = {"fig": {}, "tab": {}}
chapter = [0]


def _place(el):
    _anchor.addprevious(el)
    return el


def rich(p, text, size=None, color=None):
    """Add text with **bold** and `code` spans."""
    for part in re.split(r"(\*\*.+?\*\*|`.+?`)", text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`"):
            r = p.add_run(part[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9)
        else:
            r = p.add_run(part)
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
    return p


def para(text="", style=None, align=None, keep=False):
    p = doc.add_paragraph(style=style)
    rich(p, text)
    if align == "j":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if keep:
        p.paragraph_format.keep_with_next = True
    _place(p._p)
    return p


def P(text):
    return para(text, align="j")


def H2(text):
    return para(text, "Heading 2")


def H3(text):
    return para(text, "Heading 3")


def bullets(*items):
    for t in items:
        para(t, "List Bullet")


def numbered(*items):
    nid = new_num()
    for t in items:
        p = para(t, "List Number")
        pPr = p._p.get_or_add_pPr()
        numPr = OxmlElement("w:numPr")
        il = OxmlElement("w:ilvl"); il.set(qn("w:val"), "0")
        ni = OxmlElement("w:numId"); ni.set(qn("w:val"), str(nid))
        numPr.append(il); numPr.append(ni)
        pPr.insert(1 if pPr.find(qn("w:pStyle")) is not None else 0, numPr)


def code(text):
    lines = text.strip("\n").split("\n")
    for i, line in enumerate(lines):
        p = para("", "Code")
        r = p.add_run(line if line else " ")
        if i == 0:
            p.paragraph_format.space_before = Pt(4)
        if i == len(lines) - 1:
            p.paragraph_format.space_after = Pt(8)
        else:
            p.paragraph_format.keep_with_next = True


def _num(kind):
    c = counters[kind]
    c[chapter[0]] = c.get(chapter[0], 0) + 1
    return f"{chapter[0]}.{c[chapter[0]]}"


def figure(src, caption, width=6.0, max_h=7.6):
    path = (FIG / f"{src}.png") if (FIG / f"{src}.png").exists() else (IMG / src)
    w, h = Image.open(path).size
    width = min(width, max_h * w / h)
    p = para(align="c", keep=True)
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(str(path), width=Inches(width))
    para(f"Figure {_num('fig')}: {caption}", "Figure Caption")


def figure_pair(a, b, caption, width=2.35):
    p = para(align="c", keep=True)
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(str(IMG / a), width=Inches(width))
    p.add_run("     ")
    p.add_run().add_picture(str(IMG / b), width=Inches(width))
    para(f"Figure {_num('fig')}: {caption}", "Figure Caption")


def _shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), fill)
    tcPr.append(sh)


def _cell_text(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    rich(p, text, size=9)
    if bold:
        for r in p.runs:
            r.bold = True


def table(rows, widths, caption=None):
    """Table in the template's look: Table Grid, centred, blue-grey header, 9 pt text."""
    if caption:
        para(f"Table {_num('tab')}: {caption}", "Table Caption")
    total = sum(widths)
    tw = [int(CONTENT_W * w / total) for w in widths]
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = st["Table Grid"]
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, row in enumerate(rows):
        tr = t.rows[i]._tr
        if i == 0:
            trPr = tr.get_or_add_trPr()
            hdr = OxmlElement("w:tblHeader"); trPr.append(hdr)
        cant = OxmlElement("w:cantSplit"); tr.get_or_add_trPr().append(cant)
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Inches(tw[j] / 1440)
            _cell_text(c, str(val), bold=(i == 0))
            if i == 0:
                _shade(c, "E5F0F7")
    keep_header(t)
    _place(t._tbl)
    para().paragraph_format.space_after = Pt(2)
    return t


def keep_header(tbl):
    """Keep the header row with the first data row and repeat it if the table breaks across pages."""
    tr = tbl.rows[0]._tr
    trPr = tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))
    for c in tbl.rows[0].cells:
        for p in c.paragraphs:
            p.paragraph_format.keep_with_next = True


def fill_template_table(tbl, rows):
    """Fill one of the template's own tables, cloning its last row for extra rows."""
    keep_header(tbl)
    trs = tbl._tbl.findall(qn("w:tr"))
    proto = trs[-1]
    while len(tbl._tbl.findall(qn("w:tr"))) < len(rows) + 1:
        tbl._tbl.append(copy.deepcopy(proto))
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            p = c.paragraphs[0]
            for r in p.runs[1:]:
                r._r.getparent().remove(r._r)
            if p.runs:
                p.runs[0].text = ""
                base = p.runs[0]
                parts = re.split(r"(\*\*.+?\*\*)", str(val))
                base.text = ""
                first = True
                for part in parts:
                    if not part:
                        continue
                    if first:
                        base.text = part.strip("*") if part.startswith("**") else part
                        base.bold = True if part.startswith("**") else None
                        first = False
                    else:
                        r = copy.deepcopy(base._r); p._p.append(r)
                        from docx.text.run import Run
                        rr = Run(r, p); rr.text = part.strip("*") if part.startswith("**") else part
                        rr.bold = True if part.startswith("**") else None
            else:
                rich(p, str(val), size=9)
            for extra in c.paragraphs[1:]:
                extra._p.getparent().remove(extra._p)


def field(instr, placeholder="Right-click and choose Update Field."):
    p = para()
    def run_el(child):
        r = OxmlElement("w:r"); r.append(child); p._p.append(r)
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin"); run_el(b)
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; run_el(it)
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate"); run_el(s)
    tx = OxmlElement("w:t"); tx.text = placeholder; run_el(tx)
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end"); run_el(e)
    return p


# ------------------------------------------------------------------ template tables, found by header text
def tpl_table(header):
    for t in doc.tables:
        if t.cell(0, 0).text.strip() == header:
            return t
    raise KeyError(header)


T_COVER = tpl_table("Submitted by")
T_COMPARE = tpl_table("Work / Solution")
T_RES = tpl_table("Category")
T_RESULTS = tpl_table("Test / Metric")
T_TEAM = tpl_table("Team member")
T_SUBMIT = tpl_table("Item")

# ------------------------------------------------------------------ locate template paragraphs
def find_p(start):
    for p in doc.paragraphs:
        if p.text.strip().startswith(start):
            return p
    raise KeyError(start)


def replace_with(placeholder_start, builder):
    """Insert content built by `builder` where the placeholder paragraph is, then drop the placeholder."""
    global _anchor
    p = find_p(placeholder_start)
    _anchor = p._p
    builder()
    p._p.getparent().remove(p._p)


def set_text(p, text):
    runs = p.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


# ================================================================== FRONT MATTER
title_p = find_p("[Enter full project title]")
set_text(title_p, TITLE)
title_p.style = st["Normal"]
title_p.runs[0].bold = True
title_p.runs[0].font.color.rgb = RGBColor(0x09, 0x38, 0x5C)

for p in doc.paragraphs:
    pass
cover_tbl = T_COVER
fill_template_table(cover_tbl, [[STUDENT, ROLL]])
# keep rows 2-3 (teammates) as placeholders for the student to complete or delete
for i, ph in ((2, "[Student 2 full name]"), (3, "[Student 3 full name]")):
    pass

cert = find_p("This is to certify")
for r in cert.runs:
    r.text = (r.text.replace("[Project Title]", TITLE)
              .replace("[Student Name(s)]", f"{STUDENT} ({ROLL})")
              .replace("[Year]", "2026–2027"))


def ack():
    P("I sincerely thank my project guide, [Faculty guide name], for the direction, feedback and encouragement given "
      "throughout this mini project. I am grateful to the School of Computing and Data Science, Sai University, for the "
      "course structure and facilities that made this work possible. I also acknowledge the Directorate of Marketing and "
      "Inspection, Government of India, whose Agmarknet data format shaped the dataset used here, and the open-source "
      "communities behind Python, FastAPI, scikit-learn, pandas and Chart.js, together with Google for the Gemini API used "
      "by the assistant. Finally, I thank my family and friends for their constant support.")


replace_with("[Write one brief paragraph thanking", ack)


def abstract():
    P("Indian farmers usually sell perishable produce on the day of harvest at the nearest mandi, with no forward view of prices, "
      "no comparison of what other mandis pay after transport, and little protection against spoilage. Farmers receive only "
      "about a third of the consumer price for staple vegetables, and post-harvest losses are large. This project designs and "
      "builds **Agrichain AI**, a web platform that connects farmers, buyers (wholesalers) and sellers (retailers) and turns "
      "mandi price data into concrete decisions.")
    P(f"A gradient boosting model, trained on {M['data']['rows']:,} daily price records for 5 crops across 8 Tamil Nadu mandis "
      "in the Agmarknet format, produces 14-day price forecasts with a confidence band. On a 120-day hold-out set it reaches "
      f"a 7-day-ahead error (MAPE) of {GB7['MAPE']}%, against {NV7['MAPE']}% for a naive baseline. A sell/hold advisor weighs "
      "forecast gains against storage losses, and a mandi ranker orders markets by expected price net of transport. The "
      "platform adds a direct marketplace with bidding, QR-based traceability secured by a SHA-256 hash chain, a spoilage "
      f"risk classifier (ROC-AUC {SP['ROC_AUC']}) with a Q10 shelf-life rule, photo-based quality grading, a three-month "
      "arrivals outlook, price alerts and an assistant powered by Google Gemini. The assistant answers in English, Tamil "
      "and Hindi and is grounded in the platform's own forecasts.")
    P("The system is built with FastAPI, scikit-learn and SQLite and served as an installable Progressive Web App. Testing "
      "covered model accuracy, API behaviour, access rules, tamper detection and the user interface. The price data are "
      "simulated in the official format, so accuracy on real market data still has to be confirmed. The results show that "
      "forecasting, logistics, trading and traceability can be combined in one lightweight, low-cost tool for small farmers.")


replace_with("[200", abstract)
replace_with("[Provide 4", lambda: P("Agricultural price forecasting; Gradient boosting; Supply chain traceability; "
                                      "Hash chain; Progressive web app; Retrieval-grounded AI assistant"))


def toc():
    field('TOC \\o "1-2" \\h \\z \\u', "Right-click here and choose Update Field to build the table of contents.")


replace_with("[Insert an automatic Table of Contents", lambda: None)
replace_with("1. Introduction", toc)


def lists():
    para("List of Figures", keep=True).runs[0].bold = True
    field('TOC \\h \\z \\t "Figure Caption,1"', "Right-click here and choose Update Field to list the figures.")
    p = para("List of Tables", keep=True); p.runs[0].bold = True
    p.paragraph_format.space_before = Pt(12)
    field('TOC \\h \\z \\t "Table Caption,1"', "Right-click here and choose Update Field to list the tables.")


replace_with("[Optional: include if the report has several figures", lists)

# ================================================================== CHAPTER 1
chapter[0] = 1


def c1_background():
    P("Agriculture employs close to half of India's workforce, and most farms are small: about 86% of land holdings are "
      "small or marginal, under two hectares [11]. Vegetables and fruit are the most valuable and the most price-volatile part "
      "of this output. Prices are discovered every day in regulated wholesale markets (mandis), and the Government of India "
      "publishes the daily arrivals and minimum, maximum and modal prices of each commodity on the Agmarknet portal [1].")
    P("This information reaches the farmer late, in a form that only describes the past. A tomato grower near Oddanchatram "
      "sees today's price through a commission agent, but cannot tell whether prices will rise next week, whether Madurai or "
      "Coimbatore will pay more after transport, or how long the produce will last in the summer heat. Studies of the "
      "vegetable supply chain show that farmers receive only about one third of the consumer rupee for tomato, onion and "
      "potato [12], and post-harvest losses across Indian agriculture are estimated at about ₹1.5 lakh crore a year [10].")
    P("The intended users of this project are small farmers and Farmer Producer Organisations (FPOs), the wholesalers who "
      "buy from them, and the retailers who sell to consumers. Each of their problems comes from missing or untrusted "
      "information, which data and machine learning can supply cheaply.")
    figure("consumer_rupee", "Approximate farmer share of the consumer price for tomato, onion and potato [12].", 5.4)


replace_with("[Explain the application domain", c1_background)


def c1_problem():
    P("Small farmers have to decide **when** to sell, **where** to sell and **to whom**, without forecasts, without a "
      "net-of-transport comparison of markets, and through several intermediaries. Perishable produce is moved without any "
      "warning of spoilage, and buyers cannot verify where a lot came from or how it was handled. The specific gaps are:")
    bullets("**No forward view of prices.** Agmarknet and e-NAM show current and past prices only; perishable prices can "
            "swing 30–50% within a season.",
            "**Nearest mandi by default.** Prices differ between mandis on the same day, but farmers rarely compare them "
            "after subtracting freight.",
            "**Intermediaries set the price.** A farmer who cannot wait is a price taker.",
            "**Spoilage is invisible.** Tomato, brinjal and banana last only a few days at room temperature, less in heat.",
            "**No trusted origin record.** Paper or spreadsheet records can be altered without trace.")
    P("The improvement sought is a single, easy-to-use tool that forecasts prices, recommends an action and a market, lets the "
      "farmer sell directly, and records the journey of each lot in a way that cannot be silently changed.")
    figure("problem_tree", "Problem tree: information gaps that lead to low farmer income and wastage.")


replace_with("[Clearly define the problem", c1_problem)


def c1_objectives():
    numbered(
        f"Forecast the daily modal price of 5 crops at 8 mandis for 14 days ahead, with a 7-day-ahead MAPE below 8% on a "
        f"time-based hold-out set and lower error than a naive baseline.",
        "Turn forecasts into decisions: a sell/hold recommendation that accounts for storage loss, and a ranking of all mandis "
        "by expected price net of transport cost.",
        "Provide a role-based marketplace (farmer, buyer, seller) where listings receive bids and an accepted bid creates a "
        "traceable batch with a QR code whose history is protected by a SHA-256 hash chain.",
        "Estimate spoilage risk and remaining shelf life from temperature, humidity and time (classifier ROC-AUC above 0.9), "
        "and grade produce quality from a photo.",
        "Offer an AI assistant that answers in English, Tamil and Hindi using the platform's own numbers, falls back to a rule-based "
        "bot when the AI service is unavailable, and runs inside an installable, mobile-friendly web app.")


replace_with("[List 3", c1_objectives)


def c1_scope():
    table([["In scope", "Out of scope (prototype)"],
           ["5 crops (tomato, onion, potato, brinjal, banana) and 8 Tamil Nadu mandis",
            "Other states, crops and the full national mandi network"],
           ["Daily price and arrivals data in the Agmarknet column format", "Live API ingestion from Agmarknet or e-NAM"],
           ["Forecasting, advice, mandi ranking, demand outlook, spoilage, grading",
            "Weather, rainfall and policy signals as model inputs"],
           ["Marketplace with listings, bids and acceptance", "Payments, escrow and logistics booking"],
           ["ID-and-role login for demonstration", "Password or OTP authentication"],
           ["Hash-chained trace records in a local database", "Public or permissioned blockchain"],
           ["Web app installable on phones (PWA)", "Native Android or iOS apps"]],
          [1, 1], "Scope of the project")
    P("**Constraints.** The project was completed by one student within a semester, on a single Windows laptop, with no "
      "budget. All software is free or open source and the AI assistant uses the free tier of the Google Gemini API, which "
      "has daily request limits. Reliable long daily price histories for every crop and mandi are difficult to download "
      "consistently, so the dataset is **simulated in the exact Agmarknet format**; the loader uses a real Agmarknet CSV "
      "automatically when one is provided. Accuracy figures in this report therefore describe the method, not yet real "
      "market performance.")


replace_with("[State what is included", c1_scope)


def c1_contrib():
    bullets("Built a dataset generator that reproduces the Agmarknet schema with crop-specific seasonality, mandi premiums, "
            "monsoon and festival effects, price spikes and arrivals that move against price.",
            "Engineered features and trained five price models, from baselines to gradient boosting, and implemented recursive "
            "14-day forecasting with a confidence band that widens with the horizon.",
            "Designed the sell/hold advisor, the net-of-transport mandi ranking, the arrivals (demand) model, the spoilage "
            "classifier with a Q10 shelf-life rule and a colour-based quality grader.",
            "Implemented a FastAPI back end with 20+ endpoints, role-based access rules, a SQLite database and a SHA-256 hash "
            "chain for traceability, with QR codes and a public verification page.",
            "Integrated Google Gemini with retrieval from the platform's own models, a model fallback chain and an offline "
            "rule-based bot in three languages.",
            "Designed and built a responsive Progressive Web App with a glass-style dark dashboard, charts, skeleton loading "
            "states and a phone tab bar, plus a 3D presentation site and a detailed technical report.")


replace_with("[Summarize what your team", c1_contrib)

# ================================================================== CHAPTER 2
chapter[0] = 2


def c2_work():
    H3("Market information systems")
    P("**Agmarknet** [1] publishes daily arrivals and prices from more than 3,000 markets and is the reference source for "
      "Indian mandi prices. **e-NAM** [2] is an electronic trading platform that links regulated mandis so that buyers can bid "
      "on produce across markets. Both are valuable public infrastructure, but they report the past and present rather "
      "than forecasting, and they do not tell a farmer which market will pay the most after transport.")
    H3("Price forecasting methods")
    P("Classical time-series models such as ARIMA and exponential smoothing [3] remain strong baselines for agricultural "
      "prices but are fitted one series at a time and struggle with many related series and non-linear effects. Prophet [4] "
      "adds trend and seasonality components that are easy to interpret. Tree ensembles, including random forests [5] and "
      "gradient boosting [6], and fast implementations such as LightGBM [7], handle mixed features and learn one global model "
      "across many series; they have become standard in forecasting competitions. Deep models such as the Temporal Fusion "
      "Transformer [8] can be more accurate on large datasets but need much more data and compute.")
    H3("Post-harvest quality and spoilage")
    P("Post-harvest science describes how shelf life falls with temperature, often summarised by the Q10 rule that a 10 °C "
      "rise roughly halves storage life, and how relative humidity away from the ideal range speeds up loss [9]. Large field "
      "studies in India quantify the resulting losses [10].")
    H3("Traceability")
    P("Linking each record to the hash of the previous one, so that changing any record breaks the chain, dates back to "
      "digital time-stamping [13] and underlies blockchains. Blockchain and RFID systems have been proposed for agri-food "
      "traceability [14], but public chains add cost, latency and wallet management that small farmers do not need.")
    H3("Language models for advice")
    P("General chatbots can invent numbers. Retrieval-augmented generation [15] reduces this by passing relevant, current "
      "facts to the model with each question, so the answer is grounded in data the system controls.")


replace_with("[Summarize credible papers", c2_work)

fill_template_table(T_COMPARE, [
    ["Agmarknet portal [1]", "Daily arrivals and prices from regulated mandis", "Official, wide coverage, free",
     "Backward-looking only; no forecast or advice"],
    ["e-NAM [2]", "Online trading across linked mandis", "Price discovery across markets",
     "No forecasting, logistics ranking or spoilage tools"],
    ["ARIMA / exponential smoothing [3]", "Statistical model per time series", "Well understood, good baseline",
     "One model per series; limited non-linear effects"],
    ["Prophet [4]", "Additive trend and seasonality", "Interpretable, quick to fit",
     "Weak on short-term shocks and cross-series learning"],
    ["Gradient boosting / LightGBM [6], [7]", "Tree ensembles on engineered features", "Accurate on tabular data, one global model",
     "Needs careful features; multi-step forecasts need recursion"],
    ["Temporal Fusion Transformer [8]", "Attention-based deep forecasting", "State of the art on large data",
     "Heavy data and compute needs"],
    ["Blockchain traceability [14]", "Distributed ledger with RFID", "Strong tamper resistance",
     "Cost and complexity for small users"],
    ["Retrieval-augmented LLMs [15]", "Retrieve facts, then generate", "Grounded, up-to-date answers",
     "Depends on the quality of the retrieved data"],
])


def c2_gap():
    P("Existing tools cover single pieces of the problem. Public portals give prices but no forecasts; forecasting research "
      "rarely reaches the farmer as an action; marketplaces set their own prices; and traceability systems are often too "
      "heavy for small actors. No single, low-cost tool tells a small farmer **when** to sell, **where** to sell net of "
      "transport and **who** will buy, and then records the lot's journey in a verifiable way, in the farmer's own language.")
    P("Agrichain AI addresses this gap by connecting a global gradient boosting forecaster directly to sell/hold advice, "
      "net-of-transport mandi ranking and a direct marketplace, with a lightweight hash chain for traceability and a "
      "retrieval-grounded assistant in English, Tamil and Hindi.")


replace_with("[Explain which unresolved", c2_gap)

# ================================================================== CHAPTER 3
chapter[0] = 3


def c3_fr():
    P("The functional requirements were derived from the three user roles and the gaps in Chapter 2.")
    table([["ID", "Requirement", "Roles"],
           ["FR1", "Log in with an ID and a role (farmer, buyer or seller); one ID keeps one role", "All"],
           ["FR2", "Show today's price, a 14-day forecast with a confidence band and a sell/hold recommendation", "All"],
           ["FR3", "Rank all mandis by expected price net of transport for a chosen origin and quantity", "All"],
           ["FR4", "Create a listing with an AI-suggested price, minimum price, quantity, mandi and grade", "Farmer"],
           ["FR5", "Browse open listings and place bids at or above the farmer's minimum", "Buyer, Seller"],
           ["FR6", "Accept a bid, close the listing, reject other bids and create a traceable batch with a QR code", "Farmer"],
           ["FR7", "Log handoff events with temperature and humidity; only permitted roles may log each stage", "All"],
           ["FR8", "Verify a batch's hash chain on a public trace page that needs no login", "Anyone"],
           ["FR9", "Estimate spoilage risk and remaining shelf life; notify the batch parties on high risk", "All"],
           ["FR10", "Grade produce as A, B or C from an uploaded photo", "All"],
           ["FR11", "Forecast monthly arrivals for 3 months and show a supply signal", "All"],
           ["FR12", "Set price alerts and receive in-app notifications", "All"],
           ["FR13", "Answer questions in English, Tamil and Hindi using live platform data", "All"],
           ["FR14", "Display model accuracy for transparency", "All"]],
          [0.6, 5, 1.1], "Functional requirements")


replace_with("[Describe required user functions", c3_fr)


def c3_nfr():
    table([["Category", "Requirement", "How it is met"],
           ["Performance", "Dashboard API responses well under 1 second after warm-up",
            "Models loaded once; forecasts cached in memory (measured about 6 ms per request)"],
           ["Usability", "Usable by first-time smartphone users; numbers first, then advice",
            "Large price figures, plain advice text, icons, 3 languages in chat"],
           ["Responsiveness", "Works from 375 px phones to desktop screens", "CSS breakpoints at 1250, 1050, 900 and 760 px"],
           ["Availability", "Assistant must still answer if the AI service fails", "Gemini model chain, OpenRouter backup, rule-based bot"],
           ["Integrity", "Trace history must reveal any later edit", "SHA-256 hash chain re-verified on every read"],
           ["Security", "Role rules enforced on the server; secrets never in code", "Server-side role checks; API key in .env, excluded from git and Docker"],
           ["Privacy", "Store no personal data beyond a user ID", "No names, phone numbers or locations stored"],
           ["Cost", "Run on free tiers and a single small server", "SQLite, no build step, free Gemini tier"],
           ["Portability", "Run on any machine or container host", "Dockerfile with a non-root user"]],
          [1.2, 2.6, 3], "Non-functional requirements")


replace_with("[Specify usability", c3_nfr)

fill_template_table(T_RES, [
    ["Hardware", "Windows 11 laptop (development, training and local hosting)",
     "Train the models and run the server; no GPU is needed"],
    ["Hardware", "Smartphone-sized browser (Chrome device emulation, 375–390 px)", "Check the mobile layout and PWA behaviour"],
    ["Software / Tools", "Python 3.11, FastAPI, Uvicorn, scikit-learn, pandas, NumPy, Pillow, SQLite",
     "Back end, machine learning and storage"],
    ["Software / Tools", "HTML, CSS, JavaScript, Chart.js 4.4.1, qrcodejs 1.0.0", "Front end, charts and QR codes"],
    ["Software / Tools", "VS Code, Git, Chrome DevTools, Playwright, Docker", "Editing, version control, testing and packaging"],
    ["Software / Tools", "Google Gemini API (free tier); OpenRouter (optional)", "AI assistant"],
    ["Data / Materials", "Agmarknet daily price schema [1]; simulated dataset of 71,800 rows (Jan 2022 – Nov 2026)",
     "Train and evaluate the forecasting models"],
    ["Data / Materials", "Post-harvest storage parameters from the literature [9]", "Shelf-life rule and spoilage labels"],
])


def c3_method():
    P("The project followed an **iterative, incremental** method. Each iteration added one working slice, from data to model "
      "to API to screen, and was tested before the next began. This suited a single developer and allowed early "
      "demonstrations to the guide.")
    numbered("**Problem study.** Reviewed the farm-to-market chain, existing portals and related work; fixed the roles and requirements.",
             "**Data.** Built the Agmarknet-format dataset generator and explored seasonality, volatility and arrivals.",
             "**Modelling.** Engineered features; compared five price models on a strict time-based hold-out; trained the "
             "demand and spoilage models; saved them with joblib.",
             "**Decision services.** Implemented forecasting with confidence bands, sell/hold advice, mandi ranking, demand "
             "outlook, spoilage and grading as plain Python functions.",
             "**Platform.** Built the FastAPI back end, database schema, marketplace, hash-chained traceability, alerts and notifications.",
             "**Assistant.** Added Gemini with retrieval of live model outputs, a fallback chain and a rule-based bot.",
             "**Interface.** Built the PWA, then redesigned it (glass dark theme, sparklines, skeleton states, mobile tab bar).",
             "**Testing and documentation.** Evaluated the models, tested APIs, access rules and tamper detection, checked the "
             "interface at several widths, and wrote this report.")
    P("Gradient boosting was chosen over deep learning because the data are tabular and modest in size, it trains in "
      "minutes on a laptop and it can be explained. SQLite and a framework-free front end were chosen so that the "
      "whole system runs with no setup and loads quickly on low-end phones.")


replace_with("[Explain phases", c3_method)

# ================================================================== CHAPTER 4
chapter[0] = 4


def c4_arch():
    figure("architecture", "System architecture: users, PWA front end, FastAPI back end, and data, model and AI layers.")
    P("Agrichain AI is a three-tier web application. The browser loads a single-page Progressive Web App that calls a "
      "FastAPI back end over JSON. At start-up the back end loads the dataset and the three trained models, then serves "
      "both the API and the static files from one Uvicorn process.")
    table([["Component", "Responsibility", "Interfaces"],
           ["PWA front end", "Role-based screens, charts, QR codes, offline shell", "REST/JSON over HTTP; service worker cache"],
           ["FastAPI back end (app/main.py)", "Login, marketplace, traceability, alerts, notifications, validation", "REST endpoints; SQLite"],
           ["Services (app/services.py)", "Forecasts, advice, mandi ranking, demand, spoilage, grading, rule bot", "Python calls from the API"],
           ["ML core (ml_core.py)", "Features, recursive forecasting, shelf-life rule", "Used by training and services"],
           ["Model files (models/)", "Price, demand and spoilage models; metrics.json", "Loaded with joblib at start-up"],
           ["AI layer (app/ai.py)", "Builds the data context, calls Gemini, falls back", "HTTPS to the Gemini API"],
           ["SQLite database", "Users, listings, bids, batches, events, alerts, notifications", "SQL"]],
          [1.6, 3, 2.2], "Architecture components")


replace_with("[Insert a clear labelled system block diagram", c4_arch)


def c4_modules():
    table([["Module", "Inputs", "Outputs", "Depends on"],
           ["Price forecast", "Crop, mandi, horizon", "14 daily prices, lower and upper band", "Price model, price history"],
           ["Sell/hold advisor", "Current price, forecast, crop", "Action, best day, expected gain", "Price forecast"],
           ["Mandi ranking", "Crop, origin mandi, quantity", "Mandis ranked by net ₹/qtl, distance, ETA", "Price forecast, coordinates"],
           ["Demand outlook", "Crop", "3-month arrivals per mandi, supply signal", "Demand model"],
           ["Spoilage check", "Crop, temperature, humidity, hours", "Risk %, level, shelf life, tip", "Spoilage model, Q10 rule"],
           ["Quality grading", "Photo, crop", "Grade A/B/C, score, colour and defect shares", "Pillow image analysis"],
           ["Marketplace", "Listings, bids", "Accepted trade, batch, notifications", "Database, price forecast"],
           ["Traceability", "Batch events", "Verified history, QR code, spoilage risk", "Database, SHA-256, spoilage"],
           ["Alerts", "Crop, mandi, target", "Notifications when crossed", "Price forecast"],
           ["Agri AI assistant", "Question, history, role", "Answer with source label", "All services, Gemini API"]],
          [1.3, 1.7, 2.3, 1.7], "Modules, inputs, outputs and dependencies")
    figure("user_journey", "Farmer journey from harvest to the consumer's QR scan.")


replace_with("[Describe modules", c4_modules)


def c4_algorithms():
    H3("Price forecasting")
    P("For each crop and mandi the model predicts the next day's **change in log price** rather than the price itself. This "
      "keeps cheap and expensive crops on the same scale and lets one global model learn from all 40 series.")
    code("target(t) = log(price[t]) - log(price[t-1])\nprice[t]  = price[t-1] * exp(predicted target)")
    table([["Feature", "Meaning"],
           ["l2, l3, l7, l14, l30", "log price k days ago minus log of the latest price (momentum and mean reversion)"],
           ["rm7, rm30", "log of the 7-day and 30-day average minus log of the latest price"],
           ["doy_sin, doy_cos", "Day of year on a circle (seasonality without a year-end jump)"],
           ["weekday", "Day of the week (weekly arrival patterns)"],
           ["crop, market", "Integer codes so one model learns crop and mandi differences"]],
          [1.6, 5], "Price model features (12 in total)")
    figure("ml_pipeline", "Training pipeline from raw data to the saved model.")
    P("Multi-step forecasts are produced **recursively**: each predicted day is appended to the history, the lag and rolling "
      "features are recomputed, and the next day is predicted. The confidence band widens with the square root of the horizon, "
      "scaled by the 7-day test RMSE.")
    figure("recursive", "Recursive multi-step forecasting.")
    code("band(i) = forecast(i) ± RMSE_7day * sqrt(i / 7)")
    H3("Sell/hold advisor")
    code("value(0) = today's price\n"
         "value(d) = forecast(d) * (1 - storage_loss_per_day * d)      for d = 1..14\n"
         "best    = argmax value(d)\n"
         "advice  = 'Hold until day best' if value(best) >= 1.01 * value(0) else 'Sell now'\n"
         "storage loss per day: tomato 2.0%, brinjal 1.8%, banana 1.5%, onion 0.2%, potato 0.2%")
    H3("Net-of-transport mandi ranking")
    code("distance  = haversine(origin, mandi) * 1.25              (road factor)\n"
         "days      = min(distance // 350 + 1, 3)\n"
         "expected  = forecast price at the mandi on the arrival day\n"
         "transport = 30 + 0.45 * distance                         (₹ per quintal)\n"
         "net       = expected - transport;  sort mandis by net, highest first")
    H3("Demand (arrivals) outlook")
    P("Daily arrivals are summed by month. A HistGradientBoostingRegressor predicts log(1 + arrivals) for the next month from "
      "arrivals 1, 2, 3 and 12 months earlier, the month (sine and cosine), crop and mandi, and runs recursively for three "
      "months. An average change below −3% against the same months last year signals falling supply (prices likely to rise); "
      "above +3% signals rising supply.")
    H3("Spoilage risk")
    code("shelf_life = base_hours(crop) * 2^((25 - temp) / 10) * humidity_factor\n"
         "humidity_factor = 1 - min(|RH - 90|, 50) / 100\n"
         "base hours at 25 °C: tomato 120, brinjal 96, banana 96, onion 720, potato 900")
    P("20,000 scenarios (temperature 5–42 °C, humidity 30–100%, 0–300 hours) were labelled as spoiling when elapsed time passed "
      "the shelf life, with random variation. A GradientBoostingClassifier (200 trees, depth 3) learns the probability; "
      "above 60% is High, 30–60% Medium, below 30% Low.")
    H3("Quality grading")
    P("The photo is resized to 160 × 160 and converted to HSV. Pixels with saturation above 0.2 and brightness above 0.15 are "
      "treated as produce. The grader measures the share of produce pixels with the crop's expected hue, the share of dark or "
      "bruised pixels and the brightness uniformity, and combines them as 50% colour + 30% (1 − 4 × defects) + 20% uniformity. "
      "A score of 70 or more is grade A, 50 or more is B, otherwise C.")
    H3("Hash-chained traceability")
    figure("hash_chain", "Each trace event stores the hash of the previous event.")
    code("payload = json([prev_hash, batch, seq, stage, location, actor, temp, humidity, note, time])\n"
         "hash    = SHA-256(payload)                     first event: prev_hash = 64 zeros\n"
         "verify: recompute every hash in order; any mismatch marks the chain as broken")
    H3("Grounded assistant")
    figure("chat_flow", "How a question becomes a grounded answer, with fallbacks.")
    P("The assistant detects the crop and mandi in the question, or in the last few messages for follow-ups, and builds a DATA "
      "block with today's price, the forecast, the advice, the top three mandis and the supply outlook. Gemini is instructed to "
      "use only these numbers and to reply in the user's language. If every model fails, a keyword-based bot answers in "
      "English, Tamil or Hindi.")


replace_with("[Include flowchart", c4_algorithms)


def c4_decisions():
    table([["Decision", "Alternatives considered", "Reason for the choice"],
           ["Global gradient boosting on log-price changes", "ARIMA per series; Prophet; LSTM / Transformer",
            "Best 7-day error in tests, one model for 40 series, fast to train and explain"],
           ["Recursive multi-step forecasting", "One model per horizon", "One model serves any horizon up to 14 days"],
           ["SHA-256 hash chain in SQLite", "Public or permissioned blockchain", "Same tamper evidence with no fees, wallets or latency"],
           ["Colour-based grading", "CNN classifier", "No labelled photo dataset available; explainable and instant"],
           ["FastAPI", "Flask; Django", "Typed validation with Pydantic and automatic API docs"],
           ["SQLite", "PostgreSQL", "Zero setup for a prototype; the same SQL can move to PostgreSQL"],
           ["Framework-free PWA", "React / Flutter app", "No build step, small download, installable without an app store"],
           ["Gemini with retrieval and fallbacks", "Plain chatbot; no AI", "Local-language answers that quote real model numbers"],
           ["ID-and-role login", "Passwords or OTP", "Simple demonstration; OTP is planned for production"]],
          [1.8, 2, 3], "Design decisions and trade-offs")


replace_with("[Justify chosen solution", c4_decisions)

# ================================================================== CHAPTER 5
chapter[0] = 5


def c5_env():
    table([["Item", "Version / detail"],
           ["Operating system", "Windows 11 Pro"],
           ["Language", "Python 3.11"],
           ["Web framework", "FastAPI 0.116.1, Uvicorn 0.35.0, Pydantic 2.11.7, python-multipart 0.0.20"],
           ["Data and ML", "pandas 2.3.1, NumPy 2.3.1, scikit-learn 1.9.1, joblib 1.6.0"],
           ["Images", "Pillow 11.3.0"],
           ["Database", "SQLite (Python standard library)"],
           ["Front end", "HTML5, CSS3, JavaScript (ES2020), Chart.js 4.4.1, qrcodejs 1.0.0, Plus Jakarta Sans font"],
           ["AI", "Google Gemini API: gemini-3.5-flash, gemini-3.1-flash-lite, gemini-3.8-flash, gemini-flash-latest"],
           ["Packaging", "Dockerfile based on python:3.11-slim, non-root user, port 7860"],
           ["Tools", "VS Code, Git, Chrome DevTools, Playwright (screenshots and UI checks)"]],
          [1.6, 5], "Development environment")


replace_with("[State frameworks", c5_env)


def c5_details():
    H3("Code structure")
    code("agrichain/\n"
         "  data_gen.py      dataset builder: real Agmarknet CSV if present, else the simulator\n"
         "  ml_core.py       features, recursive forecasting, shelf-life rule\n"
         "  train.py         trains and evaluates all models; writes models/ and metrics.json\n"
         "  app/main.py      FastAPI app: database, login, marketplace, traceability, alerts, routes\n"
         "  app/services.py  forecasting, advice, mandi ranking, demand, spoilage, grading, rule bot\n"
         "  app/ai.py        Gemini / OpenRouter assistant with live-data grounding\n"
         "  static/          index.html, app.js, style.css, manifest.json, sw.js, icons\n"
         "  models/          price, demand and spoilage models (.joblib) and metrics.json\n"
         "  data/            mandi_prices.csv (71,800 rows) and agrichain.db")
    H3("Dataset and training")
    P("The dataset follows the Agmarknet columns (State, District, Market, Commodity, Variety, Arrival_Date, Min_Price, "
      "Max_Price, Modal_Price, Arrivals_Tonnes). It covers 1 January 2022 to 30 November 2026 for tomato, onion, potato, "
      "brinjal and banana at Koyambedu, Salem, Erode, Coimbatore, Madurai, Trichy, Oddanchatram and Hosur. The simulator "
      "includes crop-specific seasonality, mandi premiums, monsoon shocks, festival demand, random spikes and arrivals that "
      "move against price. `train.py` builds the features, holds out the last 120 days, compares the models and saves the best.")
    figure("price_history", "Five years of prices at Koyambedu; tomato is the most volatile crop.")
    figure("seasonality", "Average price by month relative to the yearly mean for each crop.")
    H3("Back end")
    P("The FastAPI application validates every request with Pydantic models, checks crops and mandis against the known lists, "
      "and enforces role rules on the server: only farmers create listings, only buyers and sellers bid, and each trace stage "
      "can be logged only by its permitted roles. Accepting a bid closes the listing, rejects other bids, notifies the parties "
      "and creates a batch (for example TOM-0004) with its first 'Farm' event. Forecasts are cached with `functools.lru_cache`.")
    figure("er_diagram", "Database schema (seven tables).")
    H3("Front end")
    P("The interface is a single-page app with hash routing and role-based menus. It was redesigned during the project to "
      "a dark, glass-style dashboard with a mint gradient accent: a hero card with the current price, weekly change, advice "
      "and a 30-day plus 7-day chart; summary tiles with sparklines; a forecast chart marking today; a confidence gauge; "
      "ranked mandi tables; and skeleton placeholders while data loads. On phones the sidebar becomes a floating tab bar "
      "with a 'More' sheet. A service worker caches the app shell with a versioned cache, never caches API responses, and "
      "uses version tags so updates reach installed phones.")
    figure("dashboard.jpg", "Farmer dashboard: price, advice, forecast, summary tiles and insights.", 6.2)
    figure("market.jpg", "Buyer marketplace: listing card with AI fair price, top bid and bid box.", 6.2)
    figure("trace.jpg", "Traceability: batch list, verified hash-chain timeline and QR code.", 6.2)
    figure("chat.jpg", "Agri AI assistant answering with live forecasts (Gemini).", 6.2)
    figure_pair("mobile.jpg", "mobile-chat.jpg", "Mobile layout with the floating tab bar: dashboard and assistant.")


replace_with("[Explain what was implemented", c5_details)


def c5_integration():
    P("The front end and back end are integrated through a REST API. The front end sends the user ID in an `X-User-Id` "
      "header and receives JSON. Interactive API documentation is generated automatically at `/docs`.")
    table([["Method and path", "Purpose"],
           ["POST /api/login", "Create or log in a user with an ID and role"],
           ["GET /api/meta", "Crops, mandis, today's date and trace stages"],
           ["GET /api/forecast", "Forecast, confidence band and advice for a crop and mandi"],
           ["GET /api/history", "Past prices for charts"],
           ["GET /api/best-mandis", "Mandi ranking net of transport"],
           ["GET /api/demand", "Three-month arrivals outlook"],
           ["GET /api/prices/today", "Today's prices and changes for all crops"],
           ["GET /api/metrics", "Model accuracy"],
           ["POST /api/spoilage", "Spoilage risk and shelf life"],
           ["POST /api/quality", "Grade an uploaded photo"],
           ["POST /api/chat, GET /api/ai-status", "Assistant and AI availability"],
           ["POST, GET /api/listings", "Create or browse listings"],
           ["POST /api/listings/{id}/bids", "Place a bid"],
           ["POST /api/bids/{id}/accept", "Accept a bid and create a batch"],
           ["GET /api/batches", "The user's batches"],
           ["GET /api/trace/{code}", "Public trace with chain verification"],
           ["POST /api/trace/{code}/events", "Log a handoff (role-checked)"],
           ["POST, GET, DELETE /api/alerts", "Manage price alerts"],
           ["GET /api/notifications", "Read notifications"]],
          [2.6, 4], "REST API endpoints")
    P("The assistant integrates with the Google Gemini REST API. The key is read from an environment variable or a local "
      "`.env` file excluded from git and Docker. Thinking is set to minimal and temperature to 0.3 because the facts are "
      "supplied; models are tried in order and the source of each reply is shown to the user.")
    figure("marketplace_flow", "Marketplace flow across the three roles.")


replace_with("[Describe integration points", c5_integration)


def c5_setup():
    numbered("Install Python 3.11 and open a terminal in the project folder.",
             "Install the dependencies: `pip install -r agrichain/requirements.txt`.",
             "(Optional) Rebuild the dataset and models: `python agrichain/data_gen.py` then `python agrichain/train.py`.",
             "(Optional) Enable the AI assistant: create `agrichain/.env` containing `GEMINI_API_KEY=<your key>`.",
             "Start the server: `python -m uvicorn app.main:app --app-dir agrichain --port 8000`.",
             "Open http://localhost:8000 and choose a demo account: farmer1, buyer1 or seller1.",
             "To verify a batch without logging in, open http://localhost:8000/#trace/TOM-0004.",
             "Docker alternative: `docker build -t agrichain agrichain` then `docker run -p 7860:7860 agrichain`.")


replace_with("[Provide clear steps", c5_setup)

# ================================================================== CHAPTER 6
chapter[0] = 6


def c6_strategy():
    P("Testing combined offline model evaluation, automated API checks and interface checks.")
    bullets("**Model evaluation.** The last 120 days (4,800 rows) were held out; models were trained on the 65,800 earlier "
            "rows with no shuffling, so the test simulates forecasting the future. Errors were measured 1 and 7 days ahead "
            "using the same recursive method as the app. Acceptance: 7-day MAPE below 8% and lower than the naive baseline.",
            "**Metrics.** MAE and RMSE in ₹ per quintal and MAPE in percent for prices; accuracy, F1 and ROC-AUC on a 20% "
            "test split for spoilage.",
            "**API tests.** A Python script called the running server with valid and invalid inputs: unknown users, unknown "
            "crops, bids below the minimum, stage logging by the wrong role, spoilage scenarios and synthetic photos.",
            "**Integrity test.** The trace chain was verified as stored, then re-verified after editing one field in a copy "
            "of the events.",
            "**Interface tests.** Every page was opened for each role at 1440 × 900 and 375 × 812, with checks for "
            "horizontal overflow and console errors.")


replace_with("[Describe test environment", c6_strategy)

fill_template_table(T_RESULTS, [
    ["7-day price MAPE (Gradient Boosting)", "< 8% and below naive", f"{GB7['MAPE']}% (naive {NV7['MAPE']}%)", "Pass"],
    ["1-day price MAPE", "≈ naive or better", f"{GB1['MAPE']}% (naive {PR['Naive (yesterday)']['1-day']['MAPE']}%)", "Pass"],
    ["Spoilage classifier ROC-AUC", "> 0.90", f"{SP['ROC_AUC']} (accuracy {SP['Accuracy']}, F1 {SP['F1']})", "Pass"],
    ["Demand model MAPE vs seasonal naive", "Lower than baseline",
     f"{DM['Gradient Boosting']['MAPE']}% vs {DM['Seasonal naive (last year)']['MAPE']}%", "Pass"],
    ["Forecast API response (cached)", "< 1 s", "≈ 6 ms per request", "Pass"],
    ["Mandi ranking, tomato from Oddanchatram, 10 qtl", "8 mandis ranked by net ₹/qtl",
     "Madurai first at ₹1,509 net vs ₹1,423 at home", "Pass"],
    ["Spoilage: tomato, 32 °C, 60% RH, 36 h", "Low risk, some shelf life left", "16.8% Low; 52 h shelf life, 16 h left", "Pass"],
    ["Spoilage: tomato, 38 °C, 40% RH, 96 h", "High risk", "98.8% High; 0 h left", "Pass"],
    ["Grading: red tomato vs brown image", "A vs C", "A (score 100) vs C (score 19)", "Pass"],
    ["Request with unknown user ID", "Rejected (401)", "401 'Unknown user, log in again'", "Pass"],
    ["Farmer logs a 'Retailer' stage", "Rejected (403)", "403 'Only seller accounts can do this'", "Pass"],
    ["Bid below the farmer's minimum", "Rejected (400)", "400 with the minimum price", "Pass"],
    ["Forecast for an unknown crop", "Rejected (400)", "400 'Unknown crop Mango'", "Pass"],
    ["Hash chain of seeded batch TOM-0004", "Valid", "Initially invalid (see 6.3); valid after the fix", "Pass after fix"],
    ["Edit one stored trace event", "Chain reported broken", "Chain reported broken", "Pass"],
    ["Assistant without AI (rule-based)", "Answers in English, Tamil, Hindi", "Answered in all three languages", "Pass"],
    ["Pages on a 375 px screen", "No horizontal scrolling", "Page width = 375 px on all 9 pages", "Pass"],
])


def c6_results_more():
    rows = [["Model", "1-day MAE", "1-day RMSE", "1-day MAPE", "7-day MAE", "7-day RMSE", "7-day MAPE"]]
    for n, r in PR.items():
        nm = f"**{n}**" if n == M["price"]["best"] else n
        rows.append([nm, r["1-day"]["MAE"], r["1-day"]["RMSE"], f"{r['1-day']['MAPE']}%",
                     r["7-day"]["MAE"], r["7-day"]["RMSE"], f"{r['7-day']['MAPE']}%"])
    table(rows, [2, 1, 1, 1, 1, 1, 1], "Price forecast accuracy on the 120-day test set (₹ per quintal)")
    figure("model_compare", "MAPE of the five price models at 1 and 7 days.")
    figure("horizon_error", "Forecast error grows with the horizon, so the confidence band widens.")
    figure("forecast_example", "A 14-day forecast with its confidence band produced by the app.")
    figure("mandi_rank", "Net-of-transport mandi ranking for tomato from Oddanchatram.")
    figure("spoil_metrics", "Spoilage classifier metrics and demand model accuracy.")
    figure("demand_chart", "Three-month arrivals outlook for onion by mandi.")


# insert the extra results right after the template's results table
_res_tbl = T_RESULTS._tbl
_anchor = _res_tbl.getnext()
c6_results_more()


def c6_analysis():
    P(f"**Price forecasting.** One day ahead, all learned models are close to the naive 'same as yesterday' guess "
      f"({GB1['MAPE']}% against {PR['Naive (yesterday)']['1-day']['MAPE']}%), as expected, because tomorrow's price is mostly "
      f"today's price. Seven days ahead, gradient boosting lowers MAPE from {NV7['MAPE']}% to {GB7['MAPE']}% and RMSE from "
      f"₹{NV7['RMSE']} to ₹{GB7['RMSE']} per quintal. The improvement is modest but consistent, and it is largest for big "
      "misses, which matter most for sell/hold decisions. The moving average is worst because it lags behind turning points. "
      "The objective of a 7-day MAPE below 8% is met.")
    P(f"**Demand.** The arrivals model is slightly better than last year's value on MAPE ({DM['Gradient Boosting']['MAPE']}% vs "
      f"{DM['Seasonal naive (last year)']['MAPE']}%) but worse on RMSE ({DM['Gradient Boosting']['RMSE']} vs "
      f"{DM['Seasonal naive (last year)']['RMSE']} tonnes), so it misses some large months. It is used only for a "
      "coarse rising/stable/falling signal.")
    P(f"**Spoilage.** The classifier separates spoiling and safe lots well (ROC-AUC {SP['ROC_AUC']}). This is expected "
      "because the labels come from the same shelf-life rule; it shows that the model learned the rule, not that it predicts "
      "real spoilage.")
    P("**Decisions.** For a tomato farmer at Oddanchatram the ranking recommends Madurai at ₹1,509 per quintal net, about 6% "
      "more than the home mandi (₹1,423), or about ₹860 extra on 10 quintals. The nearest mandi is not always the best one.")
    P("**Defect found by testing.** The seeded demonstration batch TOM-0004 first failed its own verification. Readings "
      "logged as whole numbers (24 °C) were hashed as `24`, but SQLite returns them as `24.0`, so the recomputed hash did "
      "not match. The fix serialises readings in one canonical form when saving and verifying. All stored chains then "
      "verified, and editing any field still breaks the chain.")


replace_with("[Interpret observed outcomes", c6_analysis)


def c6_limits():
    bullets("**Simulated data.** The models were trained and tested on simulated Agmarknet-format data. Real accuracy is not "
            "yet known and will likely be lower around shocks such as export bans or floods.",
            "**Missing signals.** Weather, rainfall, fuel prices and policy news are not model inputs.",
            "**Grading.** Colour rules can be fooled by lighting and background; a trained CNN would be more reliable.",
            "**Authentication.** Login uses only an ID and role, so anyone can use any ID. This is acceptable for a "
            "demonstration but not for real trades.",
            "**AI limits.** The free Gemini tier has daily limits and can be slow at peak times; the fallback bot covers "
            "only common questions.",
            "**Ethics and fairness.** Forecasts can be wrong, and a farmer may lose money by holding. The app shows "
            "confidence bands and model accuracy, and presents advice as guidance rather than a guarantee. Price data "
            "and trade records could be misused by powerful buyers, so production use needs consent-based data sharing in line "
            "with India's Digital Personal Data Protection Act, 2023.",
            "**Security.** Role checks run on the server and the API key is kept out of the code, but production would need "
            "OTP login, rate limiting and HTTPS.")


replace_with("[Discuss known failures", c6_limits)

# ================================================================== CHAPTER 7
chapter[0] = 7


def c7_conclusion():
    P("Agrichain AI shows that a small, low-cost system can turn public mandi price data into decisions a farmer can act on. "
      "Against the objectives:")
    numbered(f"**Forecasting:** a global gradient boosting model forecasts 14 days for 5 crops at 8 mandis, with a 7-day MAPE "
             f"of {GB7['MAPE']}%, below the 8% target and the naive baseline.",
             "**Decisions:** the sell/hold advisor and net-of-transport ranking work in the app; in the tested case the best "
             "mandi pays about 6% more than the home mandi.",
             "**Marketplace and traceability:** listings, bids, acceptance, batches, QR codes and a SHA-256 hash chain work end to "
             "end, with role rules enforced and tampering detected.",
             f"**Spoilage and quality:** the spoilage classifier reaches ROC-AUC {SP['ROC_AUC']} and the photo grader "
             "separates good and poor produce in tests.",
             "**Access:** the assistant answers in English, Tamil and Hindi using live data, falls back to a rule-based bot, and "
             "the whole system runs as an installable, responsive web app.")
    P("The main open question is accuracy on real market data, which the pipeline is ready to test because it reads the "
      "Agmarknet format directly.")


replace_with("[State objective-wise achievements", c7_conclusion)


def c7_future():
    numbered("**Real data.** Retrain and evaluate on several years of real Agmarknet and e-NAM data, refreshed daily.",
             "**Richer features.** Add rainfall and temperature forecasts, neighbouring-mandi arrivals, fuel prices and festival dates.",
             "**Secure login and payments.** Mobile OTP login and UPI escrow released to the farmer on delivery.",
             "**Better grading.** Replace the colour rules with a CNN (for example MobileNet) trained on labelled produce photos.",
             "**Live sensing.** Read temperature and humidity from IoT tags in crates and trucks instead of manual entry.",
             "**Reach.** Voice input and output, WhatsApp access, and more languages for neighbouring states.",
             "**Scale.** PostgreSQL, containers with autoscaling, scheduled retraining with monitoring, and a pilot with FPOs "
             "at three Tamil Nadu mandis to measure income change against a control group.")


replace_with("[List realistic next steps", c7_future)

# ================================================================== REFERENCES
REFS = [
    "Directorate of Marketing and Inspection, Government of India, \u201cAGMARKNET: Agricultural Marketing Information Network.\u201d [Online]. Available: https://agmarknet.gov.in",
    "Small Farmers' Agribusiness Consortium, Ministry of Agriculture and Farmers Welfare, \u201cNational Agriculture Market (e-NAM).\u201d [Online]. Available: https://enam.gov.in",
    "R. J. Hyndman and G. Athanasopoulos, Forecasting: Principles and Practice, 3rd ed. Melbourne, Australia: OTexts, 2021. [Online]. Available: https://otexts.com/fpp3",
    "S. J. Taylor and B. Letham, \u201cForecasting at scale,\u201d The American Statistician, vol. 72, no. 1, pp. 37\u201345, 2018.",
    "L. Breiman, \u201cRandom forests,\u201d Machine Learning, vol. 45, no. 1, pp. 5\u201332, 2001.",
    "J. H. Friedman, \u201cGreedy function approximation: A gradient boosting machine,\u201d The Annals of Statistics, vol. 29, no. 5, pp. 1189\u20131232, 2001.",
    "G. Ke et al., \u201cLightGBM: A highly efficient gradient boosting decision tree,\u201d in Advances in Neural Information Processing Systems 30, 2017, pp. 3146\u20133154.",
    "B. Lim, S. \u00d6. Ar\u0131k, N. Loeff, and T. Pfister, \u201cTemporal Fusion Transformers for interpretable multi-horizon time series forecasting,\u201d International Journal of Forecasting, vol. 37, no. 4, pp. 1748\u20131764, 2021.",
    "A. A. Kader, Ed., Postharvest Technology of Horticultural Crops, 3rd ed. Oakland, CA, USA: University of California, Agriculture and Natural Resources, Publication 3311, 2002.",
    "NABARD Consultancy Services (NABCONS), \u201cStudy to determine post-harvest losses of agri produces in India,\u201d report submitted to the Ministry of Food Processing Industries, Government of India, 2022.",
    "Department of Agriculture and Farmers Welfare, Government of India, \u201cAgriculture Census 2015\u201316: All India report on number and area of operational holdings,\u201d 2019.",
    "Reserve Bank of India, RBI Working Paper Series, study on farmers' share in the consumer rupee for tomato, onion and potato, 2024. [Online]. Available: https://rbi.org.in",
    "S. Haber and W. S. Stornetta, \u201cHow to time-stamp a digital document,\u201d Journal of Cryptology, vol. 3, no. 2, pp. 99\u2013111, 1991.",
    "F. Tian, \u201cAn agri-food supply chain traceability system for China based on RFID & blockchain technology,\u201d in Proc. 13th Int. Conf. Service Systems and Service Management (ICSSSM), 2016, pp. 1\u20136.",
    "P. Lewis et al., \u201cRetrieval-augmented generation for knowledge-intensive NLP tasks,\u201d in Advances in Neural Information Processing Systems 33, 2020, pp. 9459\u20139474.",
    "F. Pedregosa et al., \u201cScikit-learn: Machine learning in Python,\u201d Journal of Machine Learning Research, vol. 12, pp. 2825\u20132830, 2011.",
    "National Institute of Standards and Technology, \u201cSecure Hash Standard (SHS),\u201d FIPS PUB 180-4, Aug. 2015.",
    "S. Ram\u00edrez, \u201cFastAPI documentation.\u201d [Online]. Available: https://fastapi.tiangolo.com",
    "Google, \u201cGemini API documentation.\u201d [Online]. Available: https://ai.google.dev/gemini-api/docs",
    "Chart.js contributors, \u201cChart.js documentation, version 4.\u201d [Online]. Available: https://www.chartjs.org/docs",
]


def refs():
    for i, r in enumerate(REFS, 1):
        p = para(f"[{i}] {r}")
        p.paragraph_format.left_indent = Inches(0.4)
        p.paragraph_format.first_line_indent = Inches(-0.4)
        p.paragraph_format.space_after = Pt(4)
        for run in p.runs:
            run.font.size = Pt(9.5)


replace_with("[Use one consistent recognized referencing style", lambda: None)
replace_with("[1] Author(s)", refs)

# ================================================================== APPENDICES
fill_template_table(T_TEAM, [
    [STUDENT, "Problem study, dataset generator, feature engineering, model training and evaluation, decision services, "
              "FastAPI back end, database and hash chain, Gemini assistant, PWA design and redesign, testing, presentation and report",
     "agrichain/ (data_gen.py, ml_core.py, train.py, app/, static/), models/metrics.json, presentation/, docs/"],
    ["[Name]", "[Contribution]", "[Module, commits, artefact]"],
])

fill_template_table(T_SUBMIT, [
    ["Project repository", "[GitHub / Drive link]"],
    ["Demonstration", "Run `python -m uvicorn app.main:app --app-dir agrichain --port 8000`, open http://localhost:8000 "
                      "and use the demo IDs farmer1, buyer1 and seller1 (Section 5.4)"],
    ["Supporting material", "Source code, trained models and metrics.json, dataset (data/mandi_prices.csv), "
                            "presentation/index.html, docs/Agrichain_AI_Report.pdf (detailed technical report), app screenshots"],
    ["Guide approval", "[As required]"],
])

# ------------------------------------------------------------------ document properties and save
cp = doc.core_properties
cp.title = TITLE
cp.author = STUDENT
cp.subject = "CDS 421 Mini Project Report"
doc.save(OUT)
print("saved", OUT)
print("figures", sum(counters["fig"].values()), "tables", sum(counters["tab"].values()))
