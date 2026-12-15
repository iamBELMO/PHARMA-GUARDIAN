"""Build the strict two-page technical summary from final implementation facts."""

from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/PHASE2_TECHNICAL_SUMMARY.pdf"
INK = colors.HexColor("#17343d")
TEAL = colors.HexColor("#007e78")
MUTED = colors.HexColor("#5e747c")
PALE = colors.HexColor("#eef5f2")
pdfmetrics.registerFont(TTFont("PGSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(
    TTFont("PGSans-Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
)
pdfmetrics.registerFontFamily(
    "PGSans", normal="PGSans", bold="PGSans-Bold", italic="PGSans", boldItalic="PGSans-Bold"
)
styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="TitlePG",
        fontName="PGSans-Bold",
        fontSize=27,
        leading=30,
        textColor=INK,
        spaceAfter=8,
    )
)
styles.add(
    ParagraphStyle(
        name="SubPG", fontName="PGSans", fontSize=10, leading=14, textColor=MUTED, spaceAfter=10
    )
)
styles.add(
    ParagraphStyle(
        name="HeadPG",
        fontName="PGSans-Bold",
        fontSize=12,
        leading=15,
        textColor=TEAL,
        spaceBefore=10,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="BodyPG", fontName="PGSans", fontSize=9, leading=12.7, textColor=INK, spaceAfter=5
    )
)
styles.add(
    ParagraphStyle(
        name="TinyPG", fontName="PGSans", fontSize=8, leading=11, textColor=MUTED, spaceAfter=6
    )
)
story = []


def p(text, style="BodyPG"):
    story.append(Paragraph(text, styles[style]))


def h(text):
    p(text, "HeadPG")


def table(data, widths):
    cells = [[Paragraph(str(cell), styles["BodyPG"]) for cell in row] for row in data]
    t = Table(cells, colWidths=widths, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PALE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#d7e4df")),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d7e4df")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t)


p("PHARMA GUARDIAN", "TitlePG")
p(
    "BELMO | RoboCraft 2.0.0 Phase 2 | Pharmacy &amp; Medicine<br/>Working MVP technical summary | 15 December 2026 | Release 2.0.0",
    "SubPG",
)
h("01 / Scope and working outcome")
p(
    "Protect two simulated pharmacy branches against inventory stockouts and expiry losses. The working dataset contains <b>200 synthetic SKUs, 800 batches and 72,000 daily demand records</b> across 180 days. Default planning horizon: 30 days; selectable range: 1-90. The accepted problem is preserved. No patient data, prescribing, dispensing or physical transfer is implemented."
)
h("02 / Architecture and real tools")
p(
    "<b>Browser dashboard → FastAPI mission controller → independent HTTP tools.</b> Four supervised local processes use four SQLite databases. The interface is plain HTML/CSS/JavaScript. Each service has OpenAPI, health checks and access logs. All ports bind to loopback."
)
table(
    [
        ["Tool / port", "Live role and observable result"],
        [
            "Inventory / 8001",
            "Queries SQL stock and batches; stores proposals; enforces human authorization; commits orders, reservations, audit and outbox.",
        ],
        [
            "Demand + CSV / 8002",
            "Reads real synthetic demand rows; computes forecasts and data completeness; validates and atomically imports changed CSV.",
        ],
        [
            "Notification / 8003",
            "Receives authenticated HTTP messages into a persistent, idempotent local test inbox. Not email/SMS.",
        ],
    ],
    [117, 388],
)
p(
    "These are independently callable team-built services external to the orchestrator, <b>not third-party internet APIs</b>. Their responses depend on database state; no canned tool outputs are used. The local application operates offline after dependencies are installed.",
    "TinyPG",
)
h("03 / Planning engine and evidence")
p(
    "A <b>constraint-based goal planner</b> parses objective, branch, SKU and horizon. It inspects target inventory and recent demand, then adds counterpart calls only when observed risk or a balance objective warrants them. Missing demand changes the path to an evidence-gap alert. It compares transfer, reorder and alert, ranks urgency, and presents at most three proposals. Unsupported inputs fail with a clear error."
)
p(
    "Optional local Qwen2.5 1.5B via Ollama suggests filters for user inspection. Explicit supported goals take priority. The deterministic planner works independently for reproducibility. It uses a complete 28-day demand mean and daily first-expiry-first-out simulation. No training or paid model is needed."
)
h("04 / Human checkpoint and persistent action")
p(
    "The review card shows SKU, branches, quantity, forecast, expiry evidence, alternatives and constraints. Unlock verifies a separately generated reviewer credential against the server. The human then provides a decision reason and explicit confirmation. The agent process has no reviewer credential. On approval, Inventory revalidates evidence and writes a stable administrative order, reservation and audit. Rejection creates no order. Physical quantity remains unchanged."
)

story.append(PageBreak())
p("Verification & boundaries", "TitlePG")
p("Measured engineering evidence; transparent limits", "SubPG")
h("05 / Safety and recovery")
p(
    "Transfer policy excludes expired, cold-chain and regulated stock. It requires two transit days plus seven shelf-life days, FEFO allocation, recipient consumption capacity, donor surplus and no increased donor projected shortage. These are synthetic operational assumptions requiring domain review, not clinical standards."
)
p(
    "Approval checks current inventory/demand revisions, recomputes policy and expires after 30 minutes. SQLite transactions and a local cross-service evidence lock prevent competing writes during commit. Repeat approval is idempotent. Approving one order invalidates other old-snapshot proposals; rerun before further approval. Notification failure retains a durable outbox for retry; the order remains committed. Unavailable/slow tools block safely."
)
h("06 / Actual implementation and measured results")
p(
    "<b>Implemented:</b> live agent timeline, branch comparisons, stress scenarios, replanning, impact projections, synthetic CSV import/export, persistent decisions and recovery. <b>57 tests passed</b> on Linux, including browser, concurrency, outages and stale approvals. A clean installation retained its order through a restart. In three optional model probes, explicit policy corrected two model intents."
)
table(
    [
        ["Synthetic evaluation", "Measured result"],
        [
            "400 series; 28-day training, 14-day holdout",
            "14-day total MAE: 4.155 units (moving average) vs 12.5175 (last-day naive). WAPE: 5.81%.",
        ],
        [
            "Counterfactual 14-day stock replay",
            "Shortage recall: 14/16 = 87.5%; static stock &lt;20: 4/16 = 25%. Planner precision: 82.35%; two positive cases missed.",
        ],
    ],
    [178, 327],
)
p(
    "One synthetic seed only. Replay uses current synthetic inventory with held-out historical demand. Evaluation covers all SKU/branch pairs, while the UI ranks three review cards. No measured real-world loss reduction, manual time saving, clinical benefit or guaranteed availability is claimed.",
    "TinyPG",
)
h("07 / Not implemented and deployment limits")
p(
    "<b>Not implemented:</b> real pharmacy or supplier APIs, email/SMS, fulfillment, production identity, public hosting or field validation. SQLite, plain JavaScript and a moving average replace the proposed PostgreSQL, React and trained forecasting stack."
)
p(
    "The local OS account controls all processes. The simulation date is fixed until reset. For PG-001, Branch B over 30 days, the proposed 160-unit transfer projects a shortage of 88 instead of 248 units if received after two days. This single-action estimate excludes other inbound drafts and assumes unchanged demand. Approval only reserves stock."
)
h("08 / Cost, data and submission status")
p(
    "<b>Estimated incremental external operating cost: JOD 0/month</b> for the local offline configuration; no paid API is required. Hardware, electricity, initial internet download and development time are excluded. All operational data are team-generated synthetic; no real personal records are used."
)
p(
    "A human-operated recording must show the goal, actual tool calls, explicit approval and resulting order. Automated test footage is for engineering review only. Submission deadline: 15 December 2026, 23:59 Amman."
)
p(
    "Sources: supplied Phase 1 proposal and official Phase 2 guide. Reproducible evidence and methods accompany the source.",
    "TinyPG",
)


def footer(c, doc):
    c.setStrokeColor(colors.HexColor("#d5e4de"))
    c.line(45, 38, 550, 38)
    c.setFont("PGSans", 8)
    c.setFillColor(MUTED)
    c.drawString(45, 25, "BELMO / PHARMA GUARDIAN / SYNTHETIC OPERATIONS MVP")
    c.drawRightString(550, 25, f"{doc.page} / 2")


SimpleDocTemplate(
    str(OUT),
    pagesize=(595.28, 841.89),
    rightMargin=45,
    leftMargin=45,
    topMargin=38,
    bottomMargin=48,
    title="PHARMA GUARDIAN - Phase 2 Technical Summary",
    author="BELMO",
).build(story, onFirstPage=footer, onLaterPages=footer)
print(OUT)
