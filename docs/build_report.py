"""Builds docs/Agrichain_AI_Report.pdf from the figures in docs/fig (run make_figures.py first)."""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = Path(__file__).resolve().parent
FIG = HERE / "fig"
ROOT = HERE.parent / "agrichain"
M = json.loads((ROOT / "models/metrics.json").read_text())

pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", "C:/Windows/Fonts/arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Italic", "C:/Windows/Fonts/ariali.ttf"))
pdfmetrics.registerFont(TTFont("Arial-BoldItalic", "C:/Windows/Fonts/arialbi.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic", boldItalic="Arial-BoldItalic")
pdfmetrics.registerFont(TTFont("Consolas", "C:/Windows/Fonts/consola.ttf"))

GREEN, MINT, DARK, GREY, AMBER, PINK = (colors.HexColor(c) for c in ("#1f7a5c", "#4fb39a", "#22313f", "#6b7780", "#e0a325", "#d9617b"))
LIGHT = colors.HexColor("#eef6f3")
W, H = A4
MARGIN = 20 * mm
CW = W - 2 * MARGIN

ss = {
    "body": ParagraphStyle("body", fontName="Arial", fontSize=10, leading=14.5, textColor=DARK, spaceAfter=6),
    "h1": ParagraphStyle("h1", fontName="Arial-Bold", fontSize=20, leading=24, textColor=GREEN, spaceBefore=4, spaceAfter=10),
    "h2": ParagraphStyle("h2", fontName="Arial-Bold", fontSize=13.5, leading=17, textColor=DARK, spaceBefore=12, spaceAfter=6, keepWithNext=1),
    "h3": ParagraphStyle("h3", fontName="Arial-Bold", fontSize=11, leading=14, textColor=GREEN, spaceBefore=8, spaceAfter=4, keepWithNext=1),
    "bullet": ParagraphStyle("bullet", fontName="Arial", fontSize=10, leading=14, textColor=DARK, leftIndent=14, bulletIndent=4, spaceAfter=2.5),
    "cap": ParagraphStyle("cap", fontName="Arial-Italic", fontSize=8.5, leading=11, textColor=GREY, alignment=TA_CENTER, spaceAfter=10),
    "cell": ParagraphStyle("cell", fontName="Arial", fontSize=8.6, leading=11, textColor=DARK),
    "cellb": ParagraphStyle("cellb", fontName="Arial-Bold", fontSize=8.6, leading=11, textColor=colors.white),
    "code": ParagraphStyle("code", fontName="Consolas", fontSize=8.3, leading=11, textColor=DARK, backColor=colors.HexColor("#f4f6f8"),
                           borderPadding=6, leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=10),
    "call": ParagraphStyle("call", fontName="Arial", fontSize=9.6, leading=13.5, textColor=DARK),
    "small": ParagraphStyle("small", fontName="Arial", fontSize=8.5, leading=11.5, textColor=GREY),
}

story = []
_fig = [0]
_tab = [0]


def P(t, s="body"):
    story.append(Paragraph(t, ss[s]))


def H1(t):
    story.append(PageBreak())
    p = Paragraph(t, ss["h1"])
    p._toc = (0, t)
    story.append(p)


def H2(t):
    p = Paragraph(t, ss["h2"])
    p._toc = (1, t)
    p.keepWithNext = 1
    story.append(CondPageBreak(70 * mm))
    story.append(p)


def H3(t):
    story.append(CondPageBreak(55 * mm))
    p = Paragraph(t, ss["h3"])
    p.keepWithNext = 1
    story.append(p)


def B(*items):
    for t in items:
        story.append(Paragraph(t, ss["bullet"], bulletText="•"))
    story.append(Spacer(1, 4))


def N(*items):
    for i, t in enumerate(items, 1):
        story.append(Paragraph(t, ss["bullet"], bulletText=f"{i}."))
    story.append(Spacer(1, 4))


def F(name, caption, width=CW):
    from PIL import Image as PI
    w, h = PI.open(FIG / f"{name}.png").size
    _fig[0] += 1
    story.append(KeepTogether([Image(str(FIG / f"{name}.png"), width=width, height=width * h / w),
                               Paragraph(f"Figure {_fig[0]}. {caption}", ss["cap"])]))


def T(rows, widths, caption=None, head=True, zebra=True):
    data = [[Paragraph(str(c).replace("&", "&amp;").replace("&amp;amp;", "&amp;") if "<" not in str(c) else str(c), ss["cellb" if (head and i == 0) else "cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * CW for w in widths], repeatRows=1 if head else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#dde3e7"))]
    if head:
        st.append(("BACKGROUND", (0, 0), (-1, 0), GREEN))
    if zebra:
        for i in range(1 if head else 0, len(rows)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f6f8f9")))
    t.setStyle(TableStyle(st))
    if caption:
        _tab[0] += 1
        cap = Paragraph(f"Table {_tab[0]}. {caption}", ss["cap"])
        if len(rows) <= 12:
            lead = []
            while story and isinstance(story[-1], Paragraph) and getattr(story[-1], "keepWithNext", 0):
                lead.insert(0, story.pop())
            story.append(KeepTogether(lead + [t, cap]))
        else:
            story.append(t)
        if len(rows) > 12:
            story.append(cap)
    else:
        story.append(t)
        story.append(Spacer(1, 8))


def CALL(title, text, color=GREEN):
    t = Table([[Paragraph(f"<b>{title}</b><br/>{text}", ss["call"])]], colWidths=[CW])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LINEBEFORE", (0, 0), (0, -1), 3, color),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story.append(t)
    story.append(Spacer(1, 10))


def CODE(t):
    story.append(Paragraph(t.replace(" ", "&nbsp;").replace("\n", "<br/>"), ss["code"]))


def STATS(items):
    cells = [[Paragraph(f"<font size=18 color='#1f7a5c'><b>{v}</b></font><br/><font size=8 color='#6b7780'>{k}</font>",
                        ParagraphStyle("s", fontName="Arial", alignment=TA_CENTER, leading=20)) for v, k in items]]
    t = Table(cells, colWidths=[CW / len(items)] * len(items))
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LINEAFTER", (0, 0), (-2, -1), 1, colors.white),
                           ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    story.append(t)
    story.append(Spacer(1, 12))


# ---------------- page templates ----------------
def cover(c, d):
    c.saveState()
    c.setFillColor(DARK); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(GREEN); c.rect(0, 0, W, 85 * mm, fill=1, stroke=0)
    c.setFillColor(MINT)
    for i in range(14):  # stylised crop rows
        c.setStrokeColor(colors.HexColor("#2f8f70")); c.setLineWidth(1.2)
        c.line(MARGIN + i * 13 * mm, 0, MARGIN + 60 * mm + i * 9 * mm, 85 * mm)
    c.setFillColor(colors.HexColor("#a6e3d7")); c.setFont("Arial-Bold", 11)
    c.drawString(MARGIN, H - 40 * mm, "PRODUCT, MARKET AND TECHNICAL REPORT")
    c.setFillColor(colors.white); c.setFont("Arial-Bold", 40)
    c.drawString(MARGIN, H - 62 * mm, "Agrichain AI")
    c.setFont("Arial", 16)
    c.drawString(MARGIN, H - 75 * mm, "Intelligent Farm-to-Market Supply Chain Management")
    c.drawString(MARGIN, H - 83 * mm, "and Price Forecasting")
    c.setFillColor(colors.HexColor("#c9d3da")); c.setFont("Arial", 11)
    y = H - 110 * mm
    for line in ["What the product is and who it serves", "Why India needs it: the market view",
                 "How it grows from a pilot to a national platform", "Full technical design: data, models, APIs, AI, security"]:
        c.setFillColor(MINT); c.circle(MARGIN + 2 * mm, y + 1.3 * mm, 1.3 * mm, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#e6ecef")); c.drawString(MARGIN + 7 * mm, y, line); y -= 9 * mm
    c.setFillColor(colors.white); c.setFont("Arial-Bold", 12)
    c.drawString(MARGIN, 60 * mm, "Mini project report")
    c.setFont("Arial", 10.5)
    c.drawString(MARGIN, 52 * mm, "Prototype: FastAPI · scikit-learn · Google Gemini · Progressive Web App")
    c.drawString(MARGIN, 45 * mm, "Data period: Jan 2022 to Nov 2026 · 5 crops · 8 Tamil Nadu mandis")
    c.drawString(MARGIN, 38 * mm, "December 2026")
    c.restoreState()


def normal(c, d):
    c.saveState()
    c.setStrokeColor(colors.HexColor("#dde3e7")); c.setLineWidth(.6)
    c.line(MARGIN, H - 13 * mm, W - MARGIN, H - 13 * mm)
    c.setFont("Arial-Bold", 8); c.setFillColor(GREEN); c.drawString(MARGIN, H - 11 * mm, "AGRICHAIN AI")
    c.setFont("Arial", 8); c.setFillColor(GREY)
    c.drawRightString(W - MARGIN, H - 11 * mm, "Product, market and technical report")
    c.line(MARGIN, 13 * mm, W - MARGIN, 13 * mm)
    c.drawRightString(W - MARGIN, 9 * mm, f"{d.page}")
    c.drawString(MARGIN, 9 * mm, "Farm-to-market supply chain and price forecasting")
    c.restoreState()


class Doc(BaseDocTemplate):
    def __init__(self, fn):
        super().__init__(fn, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=18 * mm, bottomMargin=18 * mm,
                         title="Agrichain AI: Product, Market and Technical Report", author="Agrichain AI team",
                         subject="Farm-to-market supply chain management and price forecasting")
        fr = Frame(MARGIN, 18 * mm, CW, H - 36 * mm, id="f")
        self.addPageTemplates([PageTemplate("cover", [Frame(0, 0, W, H)], onPage=cover),
                               PageTemplate("normal", [fr], onPage=normal)])

    def afterFlowable(self, f):
        if hasattr(f, "_toc"):
            lvl, txt = f._toc
            key = f"k{id(f)}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(txt, key, level=lvl, closed=lvl > 0)
            self.notify("TOCEntry", (lvl, txt, self.page, key))


# ======================================================================
story += [NextPageTemplate("normal"), PageBreak()]
P("Contents", "h1")
toc = TableOfContents()
toc.levelStyles = [ParagraphStyle("t0", fontName="Arial-Bold", fontSize=10.5, leading=17, textColor=DARK),
                   ParagraphStyle("t1", fontName="Arial", fontSize=9.2, leading=13, leftIndent=14, textColor=GREY)]
story.append(toc)

pr = M["price"]["results"]
GB7, NV7 = pr["Gradient Boosting"]["7-day"], pr["Naive (yesterday)"]["7-day"]

# ---------------------------------------------------------------- 1
H1("1. Executive summary")
P("Agrichain AI is a web platform that connects <b>farmers</b>, <b>buyers</b> (wholesalers and traders) and <b>sellers</b> "
  "(retailers) in one place. It tells a farmer what their crop is likely to sell for over the next two weeks, whether to sell today "
  "or hold, and which mandi pays the most after transport. It then lets them list the produce, collect bids and sell directly. "
  "Every sold lot gets a QR code and a tamper-evident record of each handoff from farm to shop.")
P("The prototype is fully working. It runs as one portal with three role-based views, installs on iPhone and Android like an app, "
  "and is backed by machine-learning models trained on 71,800 daily mandi price records in the official Agmarknet format.")
STATS([(f"{GB7['MAPE']}%", "7-day price error (MAPE)"), (f"{pr['Gradient Boosting']['1-day']['MAPE']}%", "next-day price error"),
       (f"{M['spoilage']['results']['Gradient Boosting']['ROC_AUC']}", "spoilage model AUC"), ("10", "working modules"), ("3", "languages in chat")])
H2("1.1 The problem in one paragraph")
P("Indian farmers typically receive about a third of what consumers pay for staple vegetables such as tomato, onion and potato. "
  "They sell on harvest day at the nearest mandi with little idea what prices will do next week or what other mandis are paying. "
  "Perishable produce rots on the way because nobody tracks heat and time. Buyers have no reliable record of where produce came "
  "from. Each of these gaps is an information gap, and each can be closed with data the government already publishes.")
H2("1.2 What the product does")
T([["Need", "Agrichain AI feature", "Result for the user"],
   ["When should I sell?", "14-day price forecast with confidence band and sell/hold advice", "Avoids selling into a price dip"],
   ["Where should I sell?", "Mandi ranking by forecast price minus transport cost", "Higher net income per quintal"],
   ["Who will buy?", "Direct marketplace with AI-suggested prices and bidding", "Fewer middlemen, faster sale"],
   ["Is my produce at risk?", "Spoilage risk and remaining shelf life from temperature, humidity and time", "Less waste"],
   ["What grade is it?", "Photo-based quality grading (A/B/C)", "Fair, explainable price discussions"],
   ["Can buyers trust it?", "QR traceability with SHA-256 hash chain", "Proof of origin and handling"],
   ["Will supply rise or fall?", "3-month arrivals forecast per mandi", "Better planting and stocking plans"],
   ["Tell me when prices move", "Price alerts and in-app notifications", "No need to check every day"],
   ["I have a question", "AI assistant (Gemini) in English, Tamil, Hindi using live model numbers", "Advice in the farmer's own language"]],
  [.22, .46, .32], "Needs, features and outcomes")
H2("1.3 Key results")
B(f"Price model: Gradient Boosting was the best of five models tested. Its 7-day-ahead error is <b>{GB7['MAPE']}%</b> "
  f"(about ₹{GB7['MAE']:.0f} per quintal) on 120 unseen days, compared with {NV7['MAPE']}% for the naive 'same as yesterday' guess.",
  f"Spoilage classifier: accuracy {M['spoilage']['results']['Gradient Boosting']['Accuracy']}, F1 {M['spoilage']['results']['Gradient Boosting']['F1']}, "
  f"ROC-AUC {M['spoilage']['results']['Gradient Boosting']['ROC_AUC']}.",
  "Best-mandi example from the live app: a tomato farmer at Oddanchatram earns about ₹1,509 per quintal net at Madurai versus ₹1,423 at "
  "the home mandi, roughly <b>6% more</b> after paying transport. On a 10-quintal load that is about ₹860 extra.",
  "AI assistant answers in English, Tamil and Hindi in a few seconds and quotes the platform's own forecasts instead of guessing.")
H2("1.4 Why now, and how it scales")
P("Smartphones and UPI have reached rural India, government mandi prices are public through Agmarknet and e-NAM, and free large "
  "language models can now explain data in local languages. The plan is a 6-month pilot in three Tamil Nadu mandis, statewide "
  "expansion in year 1 to 2, then neighbouring states and e-NAM integration. Revenue comes from a small marketplace commission, "
  "buyer subscriptions, logistics margin and data partnerships with lenders and insurers (Section 5).")

# ---------------------------------------------------------------- 2
H1("2. The problem")
H2("2.1 Agriculture in India at a glance")
P("Agriculture employs close to half of India's workforce. Most farms are tiny: around 86% of the roughly 14.6 crore land "
  "holdings are small or marginal (under 2 hectares), according to the Agriculture Census. India is the world's second-largest "
  "producer of fruit and vegetables, at about 350 million tonnes of horticulture output a year. Yet the income a farmer makes "
  "from this output is low and unpredictable.")
T([["Indicator", "Approximate value", "Source (public)"],
   ["Share of workforce in agriculture", "~46%", "PLFS 2022-23"],
   ["Small and marginal holdings", "~86% of ~14.6 crore holdings", "Agriculture Census 2015-16"],
   ["Horticulture production", "~350+ million tonnes / year", "Ministry of Agriculture, 2023-24 estimates"],
   ["Post-harvest losses, all produce", "~₹1.5 lakh crore / year", "NABCONS study for MoFPI, 2022"],
   ["Farmer share of consumer rupee (tomato, onion, potato)", "~33%, ~36%, ~37%", "RBI working paper, 2024"],
   ["Mandis on e-NAM", "1,300+ mandis", "e-NAM portal"]],
  [.42, .3, .28], "Context figures (rounded; check latest editions before formal submission)")
F("consumer_rupee", "Farmers keep about a third of what the consumer pays for the three most-eaten vegetables.")
H2("2.2 Root causes")
F("problem_tree", "Problem tree: five information gaps lead to low farmer income and wastage.")
H3("1. No forward view of prices")
P("Farmers see today's price at one mandi, often through a trader. They cannot tell whether prices will be higher next week. "
  "Perishable crops such as tomato swing 30 to 50% within a season (see Figure 7), so the day of sale matters as much as the crop.")
H3("2. The nearest mandi is not always the best")
P("Prices differ between mandis on the same day by 5 to 15%. Without comparing them net of transport, farmers default to the closest one.")
H3("3. Too many intermediaries")
P("Produce often passes through a commission agent, a wholesaler, a semi-wholesaler and a retailer. Each adds a margin, and the farmer has "
  "little bargaining power because they cannot wait.")
H3("4. Spoilage and poor handling")
P("Tomato, brinjal and banana last only 4 to 5 days at room temperature, and much less in summer heat. There is no warning when a lot is at risk.")
H3("5. No trust in origin or quality")
P("Buyers, exporters and modern retailers increasingly want to know where produce came from and how it was handled. Paper records are easy to alter.")
H2("2.3 Who feels the pain")
T([["User", "Today", "With Agrichain AI"],
   ["Small farmer (1-2 acres)", "Sells at harvest, nearest mandi, price set by agent", "Knows the 14-day outlook, best mandi, can list directly and get bids"],
   ["Farmer Producer Organisation (FPO)", "Manual price tracking in WhatsApp groups", "Dashboard for all members, alerts, bulk listings"],
   ["Wholesaler / trader", "Calls many agents to find supply", "Sees open listings with grade and origin, bids online"],
   ["Retailer / supermarket", "Cannot prove freshness or origin", "QR trace record for every batch, spoilage warnings"],
   ["Consumer", "No information", "Scans QR to see farm, date and every handoff"]],
  [.22, .36, .42], "Users and the change for each")

# ---------------------------------------------------------------- 3
H1("3. The product")
H2("3.1 Product vision")
CALL("Vision", "Every farmer in India should know what their crop will be worth, where to sell it and who will buy it, "
     "before the day of harvest, in their own language, on the phone they already own.")
H2("3.2 One portal, three roles")
P("Users log in with an ID and pick a role. The prototype does not use passwords so that it is easy to demonstrate; production would use "
  "mobile OTP (Section 6). The menu adapts to the role.")
T([["Page", "Farmer", "Buyer", "Seller", "Purpose"],
   ["Dashboard", "Yes", "Yes", "Yes", "Prices, forecast, advice, top mandis, insights"],
   ["Sell produce", "Yes", "", "", "Create listing with AI price suggestion"],
   ["Marketplace", "Own listings, bids received", "Browse and bid", "Browse and bid", "Direct trade"],
   ["Traceability", "Own batches", "Own batches", "Own batches", "QR codes, log handoffs, verify chain"],
   ["Quality grading", "Yes", "Yes", "Yes", "Grade from a photo"],
   ["Spoilage check", "Yes", "Yes", "Yes", "Risk and remaining shelf life"],
   ["Demand outlook", "Yes", "Yes", "Yes", "3-month supply forecast"],
   ["Price alerts", "Yes", "Yes", "Yes", "Notify when price crosses a target"],
   ["Agri AI chat", "Yes", "Yes", "Yes", "Questions in English, Tamil, Hindi"],
   ["Model performance", "Yes", "Yes", "Yes", "Transparency: how accurate the models are"]],
  [.18, .17, .14, .14, .37], "Pages available to each role")
H2("3.3 The farmer journey")
F("user_journey", "From harvest to the consumer's QR scan in eight steps.")
N("<b>Harvest ready.</b> The farmer opens the dashboard and sees today's price for their crop at their home mandi.",
  "<b>Check forecast.</b> The 14-day forecast and advice say, for example, 'Hold 3 days, about 4% more after storage losses' or 'Sell now'.",
  "<b>Pick mandi.</b> The best-mandi table ranks all eight mandis by net rupees per quintal after transport.",
  "<b>List.</b> On Sell produce the price field is pre-filled with the AI-suggested price. A photo can add a quality grade.",
  "<b>Accept a bid.</b> Buyers and sellers bid. The farmer is notified and accepts the best one. Other bids close automatically.",
  "<b>Batch and QR.</b> A batch code such as TOM-0004 and a QR code are created with the first 'Farm' event.",
  "<b>Track.</b> Each handoff (collection centre, wholesaler, transit, retailer) is logged with temperature and humidity and hash-chained.",
  "<b>Scan.</b> Anyone can scan the QR to open a public trace page showing the full verified history.")
H2("3.4 Module details")
mods = [
    ("Price forecasting and sell/hold advice",
     "Shows today's price, a 14-day forecast with a widening confidence band, and a clear action. The advice weighs the expected price "
     "rise against the crop's daily storage loss (for example 2% per day for tomato, 0.2% for onion) and recommends holding only if the "
     "gain is at least 1% after losses."),
    ("Best mandi and logistics",
     "Computes road distance between mandis (straight-line distance × 1.25), estimates the price on the arrival day, subtracts loading "
     "(₹30/qtl) and freight (₹0.45/qtl/km), and ranks all mandis by net income. It also shows the estimated travel time."),
    ("Direct marketplace",
     "Farmers create listings with crop, quantity, mandi, asking price and optional grade. Buyers and sellers place bids. Accepting a bid "
     "closes the listing, rejects the others, notifies everyone and creates a traceable batch."),
    ("Traceability with QR",
     "Each event stores stage, place, actor, time, temperature and humidity, plus the hash of the previous event. The chain is "
     "re-verified every time the trace page loads. A role check makes sure only the right party logs each stage."),
    ("Spoilage alerts",
     "A machine-learning classifier gives the probability that a lot is spoiling from crop, temperature, humidity and hours since harvest. "
     "A physics-style shelf-life rule gives the hours remaining. A high-risk event in the trace chain sends a notification."),
    ("Quality grading",
     "Upload a photo. The system separates the produce from the background, measures how much of it has the right colour for the crop, the share "
     "of dark or bruised areas, and colour uniformity, then gives a score and grade A, B or C."),
    ("Demand outlook",
     "Forecasts monthly arrivals for the next three months at every mandi and compares them with the same months last year. Falling supply means "
     "prices are likely to rise; rising supply means sell early."),
    ("Price alerts",
     "Users set a target (for example 'tell me when tomato at Salem goes above ₹2,000'). Alerts are checked against today's price and the 7-day forecast."),
    ("Agri AI assistant",
     "A chat assistant powered by Google Gemini. Before every answer it pulls live forecasts, advice, best mandis and supply outlook from "
     "the platform's own models and gives them to the language model, so the reply uses real numbers. It answers in the user's language."),
    ("Model performance page",
     "Shows MAE, RMSE and MAPE for all compared models so users and evaluators can see how reliable the forecasts are."),
]
for t, d in mods:
    H3(t)
    P(d)
H2("3.5 Works like a phone app")
P("The portal is a Progressive Web App. On iPhone, Safari's Share → Add to Home Screen installs it with its own icon and full-screen view. "
  "On Android, Chrome offers Install app. A service worker caches the app shell so it opens instantly and survives weak networks. On small "
  "screens the sidebar becomes a bottom tab bar, and safe-area insets keep content clear of the iPhone notch and home bar.")
H2("3.6 Design principles")
B("<b>Numbers first, then words.</b> Every screen leads with a price, a change and an action.",
  "<b>Explain, don't hide.</b> Confidence bands, model accuracy and the reasoning behind advice are visible.",
  "<b>Local language.</b> The assistant replies in Tamil or Hindi when asked in Tamil or Hindi.",
  "<b>Works without AI.</b> If the AI service is down, a built-in rule-based assistant still answers price and mandi questions.",
  "<b>Low data, low cost.</b> No heavy frameworks; the whole front end is a few hundred kilobytes.")

# ---------------------------------------------------------------- 4
H1("4. Market point of view: why India needs this")
H2("4.1 The size of the opportunity")
P("Fruit and vegetables are the highest-value, most price-volatile part of Indian farming. They are also where the farmer's share is "
  "lowest and wastage is highest. Even a small improvement per quintal adds up quickly across millions of farmers.")
F("market_funnel", "From all farm holdings to the realistic five-year target. Percentages are approximate shares of holdings.")
H3("Value created per farmer (worked example)")
T([["Lever", "Assumption", "Gain per quintal", "On 100 quintals / season"],
   ["Better mandi choice", "Net 4-6% higher (live app: 6% for Oddanchatram tomato)", "~₹60-90", "~₹6,000-9,000"],
   ["Better timing (hold / sell)", "Avoid selling into dips 2-3 times a season", "~₹30-60", "~₹3,000-6,000"],
   ["Direct buyer (fewer intermediaries)", "Recover part of 5-10% commission", "~₹50-100", "~₹5,000-10,000"],
   ["Less spoilage", "1-2% less waste on perishables", "~₹20-35", "~₹2,000-3,500"],
   ["Total", "", "~₹160-285", "<b>~₹16,000-28,500</b>"]],
  [.27, .37, .16, .2], "Illustrative farmer gain at ~₹1,700/qtl average price (assumptions, to be validated in the pilot)")
P("For a small farmer whose annual farm income may be ₹1 to 1.5 lakh, ₹16,000 to ₹28,000 a season is a large change, and the platform "
  "can charge a small fee while still leaving most of the gain with the farmer.")
H2("4.2 Why existing solutions are not enough")
T([["Existing option", "What it offers", "Gap that Agrichain AI fills"],
   ["Agmarknet / data.gov.in", "Official daily mandi prices", "Backward-looking only; no forecast, no advice, hard to use on a phone"],
   ["e-NAM", "Online trading across registered mandis", "No price forecasting, logistics ranking or spoilage tools; complex onboarding"],
   ["Agri-input and advisory apps", "Seeds, fertiliser, crop advice", "Focus on growing, not on selling at the best price"],
   ["B2B fresh-produce supply platforms", "Buy from farmers, supply to retailers", "The platform sets the price; farmer sees little data; no public trace"],
   ["Commission agents", "Credit, transport, guaranteed sale", "Opaque pricing; farmer is a price taker"],
   ["WhatsApp groups", "Informal price sharing", "Unverified, no forecast, no transactions"]],
  [.25, .3, .45], "Competitive landscape")
H2("4.3 Our edge")
B("<b>Forecast + action + transaction in one place.</b> Others give data or a marketplace; we connect the forecast directly to the sale decision.",
  "<b>Net-of-transport mandi ranking</b> answers the question farmers actually ask: 'Where will I take home the most money?'",
  "<b>Grounded AI in local languages.</b> The assistant cannot invent prices; it is fed the model's numbers every time.",
  "<b>Tamper-evident traceability</b> without the cost and complexity of a public blockchain.",
  "<b>Open data first.</b> Built on the Agmarknet format, so it plugs into government data on day one with no data licensing cost.",
  "<b>Lightweight.</b> Runs on a free server and a basic phone browser; no app-store approval needed.")
H2("4.4 Business model")
F("revenue_mix", "Planned revenue mix by year 5.", width=CW * .72)
T([["Stream", "Who pays", "How", "Indicative price"],
   ["Marketplace commission", "Buyer (mostly)", "Percentage of each completed trade", "0.5-1% of trade value"],
   ["Buyer / retailer subscription", "Wholesalers, retailers, FPOs", "Advanced forecasts, bulk tools, API access", "₹499-2,999 / month"],
   ["Logistics margin", "Farmer or buyer", "Book partner trucks in the app", "₹5-15 / quintal"],
   ["Data and credit partners", "Banks, NBFCs, insurers", "Consent-based sales history for loans and crop insurance", "Per-lead / per-API-call"],
   ["Traceability certificates", "Exporters, premium retailers", "Verified QR trace per batch", "₹2-10 per batch"]],
  [.24, .22, .32, .22], "Revenue streams (free for farmers to use the core features)")
CALL("Pricing principle", "Core features stay free for farmers. Money comes from buyers and partners who gain from better supply, "
     "quality data and trust. This keeps farmer adoption high, which in turn attracts buyers.")
H2("4.5 Go-to-market")
N("<b>Pilot (months 0-6).</b> Three Tamil Nadu mandis (for example Oddanchatram, Koyambedu, Madurai) through two or three FPOs. Target: 500 farmers, 30 buyers.",
  "<b>Prove value.</b> Measure net price received versus a control group, forecast accuracy on real data, and repeat usage.",
  "<b>Statewide (months 6-18).</b> All major Tamil Nadu mandis. Partner with the state agricultural marketing board and Krishi Vigyan Kendras for training.",
  "<b>Southern states (months 14-24).</b> Karnataka, Andhra Pradesh, Kerala; add Kannada, Telugu and Malayalam to the assistant.",
  "<b>National (months 22-36).</b> e-NAM integration, 50+ crops, voice and WhatsApp channels.")
P("Channels: FPO leaders and village-level agents (paid per active farmer), agricultural universities, local radio, and WhatsApp share links of trace pages.")
H2("4.6 Five-year projection")
F("revenue_projection", "Active farmers and revenue under the plan's assumptions.")
T([["Metric", "Y1", "Y2", "Y3", "Y4", "Y5"],
   ["Active farmers (thousand)", "2", "15", "60", "150", "300"],
   ["States", "1 (pilot)", "1", "3", "4", "6+"],
   ["Annual trade on platform (₹ crore)", "15", "120", "520", "1,400", "3,200"],
   ["Revenue (₹ crore)", "0.15", "1.4", "6.5", "18", "42"],
   ["Team size", "5", "12", "30", "60", "100"]],
  [.36, .12, .12, .12, .14, .14], "Plan assumptions (not a forecast; to be revised after the pilot)")
H2("4.7 Impact beyond revenue")
B("Higher and more stable farmer income, especially for small and women farmers who have the least bargaining power.",
  "Less food waste through earlier sale of at-risk lots and better routing.",
  "Price stability: better supply signals reduce gluts and shortages.",
  "Formal sales records help farmers access credit and insurance.",
  "Supports national goals such as e-NAM adoption, FPO strengthening and doubling farmer income.")

# ---------------------------------------------------------------- 5 scaling
H1("5. Scaling plan")
H2("5.1 From prototype to production")
T([["Area", "Prototype today", "At scale"],
   ["Data", "Simulated Agmarknet-format CSV (auto-uses real file if present)", "Daily Agmarknet / e-NAM API ingestion, IMD weather, satellite crop health, festival calendar"],
   ["Price model", "One Gradient Boosting model for 5 crops × 8 mandis", "Global gradient boosting plus deep models (Temporal Fusion Transformer) for 50+ crops × 1,000+ mandis; weekly retraining"],
   ["Quality grading", "Colour and defect rules", "CNN (for example MobileNet / EfficientNet) trained on labelled produce photos, running on the phone"],
   ["Spoilage", "Classifier on simulated conditions", "Live IoT temperature/humidity tags in crates and trucks"],
   ["Database", "SQLite file", "PostgreSQL with PostGIS, read replicas, backups"],
   ["Login", "ID + role, no password", "Mobile OTP, Aadhaar-linked farmer ID optional, role verification"],
   ["Traceability", "SHA-256 hash chain in SQLite", "Same chain plus a daily root hash anchored to a permissioned ledger"],
   ["Payments", "Not included", "UPI escrow: buyer pays in, released to farmer on delivery"],
   ["AI assistant", "Gemini free tier, OpenRouter backup", "Paid Gemini / Vertex AI with SLA, voice in and out, WhatsApp channel"],
   ["Hosting", "One laptop or free container", "Containers with autoscaling on a cloud provider, CDN, monitoring"]],
  [.15, .35, .5], "What changes when the product grows")
H2("5.2 Target architecture")
F("scale_arch", "Production architecture: separate services, shared data stores, nightly data and weekly model pipelines.")
H2("5.3 Scaling the machine learning")
B("<b>Global model.</b> One model learns across all crop-mandi series. This is what the prototype already does with crop and mandi codes as features, "
  "so new mandis benefit from patterns learned elsewhere.",
  "<b>More signals.</b> Rainfall and temperature forecasts, arrivals at neighbouring mandis, fuel prices, export and import news, festival dates.",
  "<b>Hierarchical reconciliation.</b> Forecasts at mandi, district and state level made consistent with each other.",
  "<b>Probabilistic outputs.</b> Quantile regression for honest uncertainty instead of a fixed RMSE band.",
  "<b>MLOps.</b> Feature store, model registry, automatic back-testing, alerts when accuracy drifts, champion/challenger rollouts.")
H2("5.4 Running cost estimate")
T([["Stage", "Users", "Infrastructure", "AI usage", "Approx. monthly cost"],
   ["Prototype / demo", "<100", "Laptop or free container", "Gemini free tier", "₹0"],
   ["Pilot", "500-2,000", "1 small VM + managed Postgres", "Free tier + small paid quota", "₹5,000-10,000"],
   ["State", "50,000", "3-5 containers, Redis, CDN", "Paid tier with caching", "₹60,000-1.2 lakh"],
   ["Multi-state", "3 lakh", "Autoscaled cluster, data pipeline", "Paid tier, answer caching, smaller models for simple questions", "₹4-8 lakh"]],
  [.17, .13, .27, .25, .18], "Indicative cloud and AI cost by stage")
P("Cost control: forecasts are computed once per crop-mandi per day and cached; most chatbot questions repeat and can be served from cache; "
  "simple price questions go to the rule-based engine without calling the language model.")
H2("5.5 Roadmap")
F("roadmap", "36-month delivery roadmap.")

# ---------------------------------------------------------------- 6 tech
H1("6. Technical design")
H2("6.1 System architecture")
F("architecture", "Prototype architecture: users, PWA front end, FastAPI back end, and data, model and AI layers.")
P("The system is a classic three-tier web application. The browser loads a single-page app that talks to a FastAPI back end over JSON. "
  "The back end loads all trained models once at start-up, keeps forecasts in an in-memory cache, stores transactional data in SQLite, "
  "and calls Google Gemini for the assistant. Static files and the API are served by the same Uvicorn process on one port.")
H2("6.2 Technology stack")
T([["Layer", "Technology", "Why it was chosen"],
   ["Back end", "Python 3.11, FastAPI 0.116, Uvicorn 0.35, Pydantic 2", "Fast, typed request validation, automatic API docs at /docs"],
   ["Machine learning", "scikit-learn 1.9, pandas 2.3, NumPy 2.3, joblib", "Strong tabular models, quick to train on a laptop, easy to ship"],
   ["Image analysis", "Pillow 11", "Light-weight HSV colour analysis for grading"],
   ["Database", "SQLite", "Zero setup, single file, enough for a prototype; same SQL moves to PostgreSQL"],
   ["Front end", "Plain HTML, CSS and JavaScript; Chart.js 4.4; qrcodejs 1.0", "No build step, small download, works on low-end phones"],
   ["Mobile", "Web App Manifest, service worker, Apple web-app meta tags", "Installable on iOS and Android without app stores"],
   ["AI", "Google Gemini API (gemini-3.5-flash first), OpenRouter free models as backup", "Good Tamil and Hindi, free tier, fast with minimal thinking"],
   ["Deployment", "Dockerfile (python:3.11-slim, non-root user, port 7860)", "Runs on Hugging Face Spaces, Render or any container host"]],
  [.15, .42, .43], "Technology stack")
H2("6.3 Code structure")
CODE("""agrichain/
  data_gen.py        dataset builder: real Agmarknet CSV if present, else simulator
  ml_core.py         feature engineering, recursive forecasting, shelf-life rule
  train.py           trains and evaluates all models, writes models/ and metrics.json
  app/main.py        FastAPI app: database, login, marketplace, trace, alerts, API routes
  app/services.py    forecasting, advice, mandi ranking, demand, spoilage, grading, rule bot
  app/ai.py          Gemini / OpenRouter assistant with live data grounding
  static/            index.html, app.js, style.css, manifest.json, sw.js, icons/
  models/            price_model.joblib, demand_model.joblib, spoilage_model.joblib, metrics.json
  data/              mandi_prices.csv (71,800 rows), agrichain.db (SQLite)""")

H2("6.4 Dataset")
P("The data follows the exact column layout of the Government of India's Agmarknet 'Variety-wise Daily Market Prices' download: "
  "State, District, Market, Commodity, Variety, Arrival_Date, Min_Price, Max_Price, Modal_Price and Arrivals_Tonnes. "
  "If a real file is saved as <font name='Consolas'>data/agmarknet_real.csv</font>, it is used automatically; otherwise a realistic "
  "simulator generates the data so that the whole pipeline can be built and tested.")
T([["Property", "Value"],
   ["Rows", f"{M['data']['rows']:,}"], ["Period", f"{M['data']['from']} to {M['data']['to']} (daily)"],
   ["Crops", "Tomato, Onion, Potato, Brinjal, Banana"],
   ["Mandis (Tamil Nadu)", "Koyambedu (Chennai), Salem, Erode, Coimbatore, Madurai, Trichy, Oddanchatram, Hosur"],
   ["Simulated effects", "Crop-specific seasonality and peak month, monsoon shocks, festival demand, random price spikes, "
                         "mandi premiums (Koyambedu +8%, Oddanchatram −6%), arrivals moving opposite to price, weekday effects"]],
  [.25, .75], "Dataset summary", zebra=False)
T([["Crop", "Base price (₹/qtl)", "Seasonal swing", "Peak (day of year)", "Daily volatility", "Base arrivals (t/day)"],
   ["Tomato", "1,800", "±35%", "200 (July)", "5.0%", "120"], ["Onion", "2,300", "±25%", "290 (October)", "3.5%", "150"],
   ["Potato", "1,700", "±15%", "330 (November)", "2.0%", "110"], ["Brinjal", "2,100", "±20%", "170 (June)", "4.0%", "60"],
   ["Banana", "1,600", "±12%", "100 (April)", "2.0%", "80"]],
  [.13, .17, .15, .2, .16, .19], "Simulator parameters per crop")
H3("Exploratory analysis")
F("price_history", "Five years of prices at Koyambedu. Tomato is the most volatile crop; potato and banana are the most stable.")
F("seasonality", "Average price by month relative to the yearly average. Each crop has its own seasonal peak.")
F("arrivals_vs_price", "Monthly tomato arrivals and price: high supply months bring low prices, the signal used by the demand module.")
F("distribution", "Spread of modal prices by crop.")

H2("6.5 Price forecasting model")
H3("Problem framing")
P("For each crop-mandi pair we predict the modal price for each of the next 14 days. Instead of predicting the price directly, the model "
  "predicts the <b>change in log price</b> from one day to the next. This keeps the target on the same scale for cheap and expensive crops "
  "and makes the model learn relative movements, which transfer well between mandis.")
CODE("target(t) = log(price[t]) - log(price[t-1])\nprice[t]  = price[t-1] × exp(predicted target)")
H3("Features")
T([["Feature", "Meaning", "Why it helps"],
   ["l2, l3, l7, l14, l30", "log(price k days ago) − log(latest price)", "Momentum and mean reversion over short and medium windows"],
   ["rm7, rm30", "log(7-day / 30-day average) − log(latest price)", "Is today's price above or below the recent norm?"],
   ["doy_sin, doy_cos", "Day of year on a circle", "Seasonality without a jump between Dec 31 and Jan 1"],
   ["weekday", "0 to 6", "Weekly arrival patterns"],
   ["crop, market", "Integer codes", "Lets one global model learn crop and mandi differences"]],
  [.2, .4, .4], "Price model features (12 in total)")
H3("Training pipeline")
F("ml_pipeline", "From raw data to the saved model used by the web app.")
H3("Recursive multi-step forecasting")
F("recursive", "Each predicted day is fed back into the history to predict the next one.")
P("The 14-day forecast is built one day at a time. After each step the new predicted price is appended to the history and all lag and rolling "
  "features are recalculated. This lets one model produce any horizon. Forecasts for every crop-mandi pair are computed together in a vectorised "
  "batch and cached with <font name='Consolas'>functools.lru_cache</font>, so the dashboard responds instantly.")
H3("Models compared")
T([["Model", "Settings", "Role"],
   ["Naive", "Tomorrow = today", "Baseline every model must beat"],
   ["Moving average", "Mean of last 7 days", "Simple smoothing baseline"],
   ["Linear Regression", "Same 12 features", "Linear benchmark"],
   ["Random Forest", "120 trees, depth 14, min 5 samples per leaf", "Non-linear ensemble"],
   ["Gradient Boosting", "HistGradientBoostingRegressor, 400 iterations, learning rate 0.05", "Chosen model"]],
  [.22, .5, .28], "Price models evaluated")
H3("Evaluation method")
P(f"The last {M['price']['test_days']} days were held out as a test set ({M['price']['test_rows']:,} rows); models were trained on the "
  f"{M['price']['train_rows']:,} rows before that. There is no shuffling, so the test truly simulates forecasting the future. Each model is "
  "scored at 1 day and 7 days ahead using the recursive method above.")
CODE("MAE  = mean(|actual - predicted|)            in ₹ per quintal\nRMSE = sqrt(mean((actual - predicted)^2))     penalises large misses\nMAPE = mean(|actual - predicted| / actual) × 100   in %")
rows = [["Model", "1-day MAE", "1-day RMSE", "1-day MAPE", "7-day MAE", "7-day RMSE", "7-day MAPE"]]
for n, r in pr.items():
    rows.append([("<b>%s</b>" % n) if n == M["price"]["best"] else n] + [f"{r['1-day'][k]}" for k in ("MAE", "RMSE")] + [f"{r['1-day']['MAPE']}%"]
                + [f"{r['7-day'][k]}" for k in ("MAE", "RMSE")] + [f"{r['7-day']['MAPE']}%"])
T(rows, [.22, .13, .13, .13, .13, .13, .13], "Price forecast accuracy on the 120-day test set (₹ per quintal)")
F("model_compare", "MAPE by model. Gradient Boosting is best at 7 days.")
F("mae_rmse", "7-day error in rupees.")
F("horizon_error", "Error grows with the horizon, which is why the confidence band widens over the 14 days.")
H3("Reading the results")
B("At 1 day all learned models are close to the naive baseline. Tomorrow's price is mostly today's price, so there is little to gain.",
  f"At 7 days Gradient Boosting cuts the error from {NV7['MAPE']}% to {GB7['MAPE']}% and RMSE from ₹{NV7['RMSE']} to ₹{GB7['RMSE']}. "
  "Larger misses are reduced most, which matters for sell/hold decisions.",
  "The moving average is worst because it lags behind turning points.",
  "On real Agmarknet data, with weather and arrivals as extra features, the gap over the baseline is expected to widen.")
H3("Confidence band")
CODE("band(day i) = forecast(i) ± RMSE(7-day) × sqrt(i / 7)")
P("The band grows with the square root of the horizon, matching how uncertainty grows in a random walk.")
F("forecast_example", "A live 14-day forecast produced by the app.")

H2("6.6 Sell or hold advisor")
P("Holding produce only makes sense if the expected price rise is larger than what is lost while it is stored. "
  "For each future day <i>d</i> the advisor computes the net value and picks the best day.")
CODE("value(0) = today's price\nvalue(d) = forecast(d) × (1 - loss_per_day × d)\nbest day = argmax value(d)\nadvice   = 'Hold best day' if gain ≥ 1%, else 'Sell now'")
T([["Crop", "Tomato", "Brinjal", "Banana", "Onion", "Potato"], ["Storage loss per day", "2.0%", "1.8%", "1.5%", "0.2%", "0.2%"]],
  [.25, .15, .15, .15, .15, .15], "Storage loss assumptions")
F("hold_curve", "Value lost by holding. Perishables lose value quickly, so they are rarely worth holding long.")

H2("6.7 Best-mandi ranking")
CODE("distance_km   = haversine(origin, mandi) × 1.25      (road factor)\ntravel_days   = min(distance_km // 350 + 1, 3)\nexpected      = forecast price at the mandi on the arrival day\ntransport     = ₹30 loading + ₹0.45 × distance_km   (per quintal)\nnet           = expected - transport\nrank          = sort by net, highest first")
F("mandi_rank", "Live ranking for tomato from Oddanchatram. The home mandi is not the best choice.")

H2("6.8 Demand (arrivals) forecasting")
P("Daily arrivals are summed per month. A HistGradientBoostingRegressor (300 iterations, learning rate 0.05) predicts log(1 + arrivals) "
  "for the next month from arrivals 1, 2, 3 and 12 months earlier, the month of the year (sine and cosine), crop and mandi. "
  "It runs recursively for three months. The outlook compares the forecast with the same three months last year.")
T([["Average change vs last year", "Signal shown"], ["below −3%", "Supply falling: demand pressure high, prices likely to rise"],
   ["−3% to +3%", "Supply stable: normal demand"], ["above +3%", "Supply rising: prices may soften, sell early"]],
  [.35, .65], "Demand signal rules")
F("demand_chart", "Live onion outlook: supply falling at most mandis.")

H2("6.9 Spoilage risk")
P("Shelf life follows the Q10 rule used in post-harvest science: every 10°C rise roughly halves the storage life. Humidity away from the ideal "
  "85-95% shortens it further.")
CODE("shelf_life = base_hours(crop) × 2^((25 - temp) / 10) × humidity_factor\nhumidity_factor = 1 - min(|RH - 90|, 50) / 100\nbase hours at 25°C: Tomato 120, Brinjal 96, Banana 96, Onion 720, Potato 900")
P("20,000 random scenarios (crop, temperature 5-42°C, humidity 30-100%, 0-300 hours since harvest; 80% train, 20% test) were labelled 'spoiling' when elapsed time "
  "passed the shelf life with some random variation. A GradientBoostingClassifier (200 trees, depth 3) learns the probability of spoilage. "
  "Risk above 60% is High, 30-60% Medium, below 30% Low.")
F("shelf_curve", "Left: shelf life by temperature. Right: classifier risk for tomato as hours pass at three temperatures.")
F("spoil_metrics", "Spoilage classifier metrics and demand model accuracy.")

H2("6.10 Quality grading from a photo")
N("Resize the photo to 160 × 160 and convert to HSV (hue, saturation, value).",
  "Keep pixels with saturation > 0.2 and brightness > 0.15 as 'produce'. If under 5% of the image, ask for a better photo.",
  "<b>Colour match:</b> share of produce pixels whose hue is in the crop's expected range (for example red 340-20° for tomato).",
  "<b>Defects:</b> share of very dark pixels or brown bruising (hue 15-45°, dark).",
  "<b>Uniformity:</b> 1 minus the spread of brightness.",
  "Score = 50% colour + 30% (1 − defects × 4) + 20% uniformity. A ≥ 70, B ≥ 50, else C.")
P("This rule-based method is explainable and runs instantly with no training data. In production it would be replaced by a CNN trained on labelled photos.")

H2("6.11 Traceability and the hash chain")
F("hash_chain", "Each event's hash includes the previous hash, linking the whole history.")
P("Every event in a batch stores the SHA-256 hash of the previous event. To verify a batch, the server recomputes each hash from the stored "
  "fields in order. If anyone edits an old record, its hash changes and no longer matches the 'prev' value stored in the next event, so the "
  "trace page shows the chain as broken. Role rules stop anyone logging a stage that is not theirs:")
T([["Stage", "Who may log it"], ["Farm", "Farmer"], ["Collection centre", "Farmer or buyer"], ["Wholesaler", "Buyer"],
   ["In transit", "Buyer or seller"], ["Retailer", "Seller"], ["Sold to consumer", "Seller"]], [.4, .6], "Stage permissions")
P("A trace event recorded with a high spoilage risk automatically notifies the batch owner. The public page at <font name='Consolas'>#trace/CODE</font> needs no login.")
CALL("Why not a public blockchain?", "A public chain adds fees, latency and wallet complexity that farmers do not need. A hash chain gives the "
     "same tamper evidence inside one system. At scale, a daily root hash can be anchored to a permissioned ledger for outside verification.", AMBER)

H2("6.12 Marketplace flow")
F("marketplace_flow", "Listing, bidding, acceptance and batch creation across the three roles.")

H2("6.13 Database design")
F("er_diagram", "SQLite schema with seven tables.")
T([["Table", "Purpose"], ["users", "ID, role (farmer / buyer / seller), created time"],
   ["listings", "Produce offered by farmers: crop, quantity, mandi, asking price, grade, status"],
   ["bids", "Offers on listings; status open, accepted or rejected"], ["batches", "One per accepted bid; batch code used in the QR"],
   ["events", "Hash-chained trace events per batch"], ["alerts", "Price targets set by users"], ["notifications", "In-app messages (bids, acceptances, alerts, spoilage)"]],
  [.2, .8], "Tables")

H2("6.14 API reference")
T([["Method and path", "Description"],
   ["POST /api/login", "Create or log in a user with ID and role"], ["GET /api/meta", "Crops, mandis, today's date, trace stages"],
   ["GET /api/forecast?crop&market&days", "Forecast, confidence band and advice"], ["GET /api/history?crop&market&days", "Past prices for charts"],
   ["GET /api/best-mandis?crop&origin&qty", "Mandi ranking net of transport"], ["GET /api/demand?crop", "3-month arrivals outlook"],
   ["GET /api/prices/today", "Today's prices and changes for all crops"], ["GET /api/metrics", "Model accuracy table"],
   ["POST /api/spoilage", "Risk and shelf life from crop, temperature, humidity, hours"], ["POST /api/quality", "Grade an uploaded photo"],
   ["POST /api/chat", "AI assistant with recent history"], ["GET /api/ai-status", "Whether AI is on and which models"],
   ["POST/GET /api/listings", "Create or browse listings"], ["POST /api/listings/{id}/bids", "Place a bid"],
   ["POST /api/bids/{id}/accept", "Accept a bid and create a batch"], ["GET /api/batches", "My batches"],
   ["GET /api/trace/{code}", "Public trace with chain verification"], ["POST /api/trace/{code}/events", "Log a handoff (role-checked)"],
   ["POST/GET/DELETE /api/alerts", "Manage price alerts"], ["GET /api/notifications?peek", "Read notifications"]],
  [.42, .58], "REST endpoints (interactive docs at /docs)")

H2("6.15 AI assistant")
F("chat_flow", "How a question becomes a grounded answer, with three layers of fallback.")
H3("Grounding (retrieval from our own models)")
P("A general chatbot would invent prices. Agrichain's assistant first detects the crop and mandi in the question, including from the last few "
  "messages so follow-ups such as 'where should I take it?' work. It then builds a DATA block with today's price, the 14-day forecast, the advice, "
  "the top three mandis net of transport and the supply outlook. The system prompt instructs the model to use only these numbers.")
H3("Model selection")
T([["Order", "Model", "Notes"], ["1", "gemini-3.5-flash", "Best Tamil and Hindi, about 2-4 seconds per reply"],
   ["2", "gemini-3.1-flash-lite", "Fast fallback"], ["3", "gemini-3.8-flash", "Newest, used when available"],
   ["4", "gemini-flash-latest", "Always Google's current Flash model"],
   ["Backup", "OpenRouter free models", "Used only if an OpenRouter key is set"],
   ["Last resort", "Rule-based bot", "Keyword matching in English, Tamil and Hindi; works offline"]],
  [.15, .32, .53], "Assistant model order")
B("Thinking is set to 'minimal' because the facts are already supplied; this cut reply time from 40-50 seconds to a few seconds.",
  "Temperature 0.3 keeps answers factual. History is limited to the last six turns to control cost.",
  "Each reply shows its source ('AI · gemini-3.5-flash' or 'rule-based') for transparency.",
  "The API key is read from an environment variable or a local .env file that is excluded from git and Docker images.")

H2("6.16 Front end and PWA")
B("Single-page app with hash routing; views are rendered per role.",
  "Charts with Chart.js: area charts with gradients, bar charts, a gauge for advice confidence.",
  "Dark dashboard theme with mint, amber and pink accents; inline SVG icons; Poppins font.",
  "Responsive at 1150px, 1000px (icon rail) and 760px (bottom tab bar and 'More' sheet).",
  "Service worker: network-first for the app's own files, cache for libraries, never caches /api so data is always live.",
  "Cache-busting version tags on CSS and JS so updates reach installed phones.")

H2("6.17 Security and privacy")
T([["Area", "Prototype", "Production plan"],
   ["Authentication", "ID + role, no password (demo only)", "Mobile OTP, short-lived tokens, device binding"],
   ["Authorisation", "Role checks on listings, bids and trace stages", "Same plus organisation-level permissions for FPOs"],
   ["Secrets", ".env excluded from git and Docker", "Cloud secret manager, key rotation"],
   ["Data integrity", "SHA-256 hash chain for trace events", "Plus periodic external anchoring"],
   ["Input validation", "Pydantic models, crop and mandi checks", "Rate limiting, WAF"],
   ["Privacy", "No personal data beyond ID", "Consent records under India's DPDP Act before any sharing with lenders"],
   ["Container", "Runs as a non-root user", "Image scanning, minimal base image"]],
  [.18, .37, .45], "Security controls")

H2("6.18 Testing and verification")
B("Model evaluation on a strict time-based hold-out set, with baselines (Section 6.5).",
  "API checks for every endpoint, including role violations and hash-chain tampering.",
  "AI assistant tested in English, Tamil and Hindi, and with follow-up questions that do not name the crop.",
  "UI checked at desktop, tablet and phone widths, and installed on iOS and Android home screens.",
  "Fallback tested: with no API key or a bad key, the rule-based bot answers.")

# ---------------------------------------------------------------- 7
H1("7. Risks, limitations and mitigations")
T([["Risk or limitation", "Impact", "Mitigation"],
   ["Prototype trained on simulated data", "Real accuracy unknown", "Pipeline already reads Agmarknet CSV; retrain on real data in the pilot"],
   ["Sudden shocks (export bans, floods)", "Large forecast misses", "Wider bands, news-based alerts, human-reviewed advice in extreme events"],
   ["Low digital literacy", "Slow adoption", "Voice and WhatsApp channels, local agents, Tamil-first design"],
   ["Buyer side cold start", "Few bids early on", "Onboard FPO-linked buyers first; seed with existing trader networks"],
   ["Trust in payments", "Defaults on accepted bids", "UPI escrow released on delivery"],
   ["Free AI tier limits", "Assistant busy at peak", "Model fallback chain, caching, paid tier at scale"],
   ["Grading by colour rules", "Lower accuracy on unusual photos", "Move to CNN with labelled dataset"],
   ["Regulation (APMC rules differ by state)", "Some trades need licensed agents", "Work with licensed commission agents and e-NAM; state-specific flows"],
   ["Data privacy", "Loss of trust", "Consent-based sharing, DPDP Act compliance"]],
  [.3, .22, .48], "Risks and mitigations")
H2("7.1 Success metrics for the pilot")
T([["Metric", "Target"], ["Net price received vs control farmers", "+5% or more"], ["7-day MAPE on real data", "under 8%"],
   ["Farmers using it weekly after 3 months", "over 40%"], ["Listings that get at least one bid", "over 60%"],
   ["Trace records completed to retailer", "over 50% of batches"], ["Spoilage loss reported by participants", "−20%"]],
  [.6, .4], "Pilot KPIs")

# ---------------------------------------------------------------- 8
H1("8. Conclusion")
P("Agrichain AI turns public mandi data into decisions a farmer can act on: when to sell, where to sell and to whom. It closes the loop with "
  "a direct marketplace, tamper-evident traceability and spoilage warnings, and it explains everything in the farmer's own language through a "
  "grounded AI assistant.")
P(f"The prototype shows that this is technically feasible with modest tools: a Gradient Boosting model reaches {GB7['MAPE']}% error a week ahead, "
  "the best-mandi engine finds several percent of extra income for the same produce, and the whole platform runs on one small server and any phone browser.")
P("The market need is large and well documented: farmers keep about a third of the consumer rupee and India loses well over a lakh crore rupees of "
  "produce after harvest every year. A focused pilot with FPOs in Tamil Nadu, followed by state-by-state growth and e-NAM integration, gives a "
  "realistic path from a mini project to a platform that can raise incomes for lakhs of farmers.")

H1("Appendix")
H2("A. How to run the prototype")
CODE("cd agrichain\npip install -r requirements.txt\npython train.py                      # optional, retrains in about 7 minutes\npython -m uvicorn app.main:app --port 8000\n\nOpen http://localhost:8000   demo IDs: farmer1, buyer1, seller1")
P("For the AI assistant, put <font name='Consolas'>GEMINI_API_KEY=...</font> in <font name='Consolas'>agrichain/.env</font>. Without it, the rule-based assistant is used.")
H2("B. Using real Agmarknet data")
N("Download 'Variety-wise Daily Market Prices' from agmarknet.gov.in or data.gov.in for the crops and mandis above.",
  "Save as data/agmarknet_real.csv with columns Market, Commodity, Arrival_Date, Min_Price, Max_Price, Modal_Price (and Arrivals_Tonnes if available).",
  "Run python train.py. The app picks up the new models on restart.")
H2("C. Glossary")
T([["Term", "Meaning"], ["Mandi", "Regulated agricultural wholesale market (APMC)"], ["Modal price", "The most common trading price of the day"],
   ["Quintal (qtl)", "100 kg"], ["Arrivals", "Quantity of a crop brought to a mandi"], ["FPO", "Farmer Producer Organisation"],
   ["e-NAM", "National Agriculture Market, the government online trading platform"], ["MAE / RMSE / MAPE", "Average error in ₹; error that punishes big misses; average error in %"],
   ["Gradient Boosting", "An ensemble of small decision trees, each correcting the errors of the previous ones"],
   ["Hash chain", "Records linked by cryptographic hashes so that changes are detectable"], ["PWA", "Progressive Web App: a website that installs like an app"],
   ["Grounding", "Giving an AI model verified data to answer from, so it does not invent facts"], ["Q10 rule", "Rate of spoilage roughly doubles for every 10°C rise"]],
  [.25, .75], "Glossary")
H2("D. Sources for market figures")
P("Periodic Labour Force Survey 2022-23 (MoSPI); Agriculture Census 2015-16; Ministry of Agriculture horticulture estimates 2023-24; NABCONS "
  "post-harvest loss study for the Ministry of Food Processing Industries (2022); RBI working paper on farmers' share in consumer rupee for "
  "vegetables (2024); e-NAM portal. Figures are rounded and should be checked against the latest editions before formal submission. Business "
  "projections in Section 4 are planning assumptions, not forecasts.", "small")

doc = Doc(str(HERE / "Agrichain_AI_Report.pdf"))
doc.multiBuild(story)
print("pages:", doc.page)
