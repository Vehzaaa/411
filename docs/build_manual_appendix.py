from pathlib import Path
import tempfile

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "output" / "pdf" / "eswatini_revenue_user_manual_and_code_guide.pdf"
BASE_PAGE_COUNT = 13
with tempfile.NamedTemporaryFile(prefix="eswatini-revenue-manual-", suffix=".pdf", delete=False) as temporary:
    TEMP = Path(temporary.name)

FONT_DIR = Path(r"C:\Windows\Fonts")
for name, filename in (("Segoe", "segoeui.ttf"), ("Segoe-Bold", "segoeuib.ttf"), ("Consolas", "consola.ttf")):
    if (FONT_DIR / filename).exists():
        pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / filename)))

font = "Segoe" if "Segoe" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
bold = "Segoe-Bold" if "Segoe-Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"
mono = "Consolas" if "Consolas" in pdfmetrics.getRegisteredFontNames() else "Courier"
navy = colors.HexColor("#10243A")
blue = colors.HexColor("#285C80")
teal = colors.HexColor("#157A76")
gold = colors.HexColor("#C18B3D")
ink = colors.HexColor("#1B2B38")
muted = colors.HexColor("#5E6D79")
line = colors.HexColor("#D9E2E8")
pale = colors.HexColor("#F3F7F9")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="AppendixKicker", fontName=bold, fontSize=8, leading=11, textColor=teal, spaceAfter=7))
styles.add(ParagraphStyle(name="AppendixTitle", fontName=bold, fontSize=19, leading=24, textColor=navy, spaceAfter=9))
styles.add(ParagraphStyle(name="AppendixH2", fontName=bold, fontSize=11.5, leading=15, textColor=blue, spaceBefore=11, spaceAfter=5))
styles.add(ParagraphStyle(name="AppendixBody", fontName=font, fontSize=9.2, leading=14.1, textColor=ink, spaceAfter=8))
styles.add(ParagraphStyle(name="AppendixSmall", fontName=font, fontSize=8, leading=11.3, textColor=muted, spaceAfter=6))
styles.add(ParagraphStyle(name="AppendixBullet", fontName=font, fontSize=9, leading=13.4, textColor=ink, leftIndent=13, firstLineIndent=-10, spaceAfter=4))
styles.add(ParagraphStyle(name="AppendixCode", fontName=mono, fontSize=7.8, leading=11.1, textColor=colors.white))
styles.add(ParagraphStyle(name="AppendixTableHead", fontName=bold, fontSize=7.8, leading=10.5, textColor=colors.white))
styles.add(ParagraphStyle(name="AppendixTableCell", fontName=font, fontSize=7.7, leading=10.8, textColor=ink))
styles.add(ParagraphStyle(name="AppendixQuote", fontName=font, fontSize=9.3, leading=14.2, textColor=navy))


def para(text, style="AppendixBody"):
    return Paragraph(text, styles[style])


def heading(number, title):
    return [para(number, "AppendixKicker"), para(title, "AppendixTitle")]


def bullet(text):
    return para("<font color='#157A76'><b>+</b></font>  " + text, "AppendixBullet")


def code(text):
    block = Table([[Preformatted(text, styles["AppendixCode"])]], colWidths=[166 * mm])
    block.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), navy),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    block.spaceAfter = 9
    return block


def table(headings, rows, widths):
    data = [[para(value, "AppendixTableHead") for value in headings]]
    data.extend([[para(str(value), "AppendixTableCell") for value in row] for row in rows])
    result = Table(data, colWidths=widths, repeatRows=1)
    result.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, pale]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, 0), 1, gold),
        ("LINEBELOW", (0, 1), (-1, -1), 0.35, line),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    result.spaceAfter = 9
    return result


original_pages = BASE_PAGE_COUNT


def page_furniture(canvas, document):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(line)
    canvas.line(22 * mm, height - 19 * mm, width - 22 * mm, height - 19 * mm)
    canvas.setFont(bold, 7.6)
    canvas.setFillColor(muted)
    canvas.drawString(22 * mm, height - 15 * mm, "ESWATINI REVENUE COLLECTION  /  CODE GUIDE EXTENSION")
    canvas.line(22 * mm, 18 * mm, width - 22 * mm, 18 * mm)
    canvas.setFont(font, 7.4)
    canvas.drawString(22 * mm, 13 * mm, "Local demonstration system  |  October 2026")
    canvas.drawRightString(width - 22 * mm, 13 * mm, str(original_pages + document.page))
    canvas.restoreState()


story = []

story += heading("PART II  /  LEARN THE CODE", "A friendly tour for someone new to programming")
story += [
    para("The first manual showed how to use the system. This extension slows down and explains the code underneath it. You do not have to memorize every file. Start by understanding one journey: a browser sends a request, Django chooses a handler, the workflow checks the rules, the database saves records, and the browser receives a result."),
    para("Programming is mostly giving names to small jobs and then arranging those jobs in an order. The words look unfamiliar at first. The jobs are ordinary: read a value, check it, save it, and show what happened."),
    para("A first piece of Python", "AppendixH2"),
    code("def add_fees(first_fee, second_fee):\n    total = first_fee + second_fee\n    return total\n\namount = add_fees(500, 80)"),
    table(["Part", "Plain meaning"], [
        ("def", "Start defining a named job, which Python calls a function."),
        ("add_fees", "The name of the job. A clear name tells the reader what it does."),
        ("first_fee", "An input value. Inputs inside the parentheses are called parameters."),
        ("total = ...", "Do the work and keep its result in a named variable."),
        ("return total", "Send the answer back to whoever called this function."),
    ], [38 * mm, 128 * mm]),
    para("Python uses indentation to show which lines belong together. The indented lines below <b>def</b> are the body of the function. If the indentation is wrong, Python may not know which lines belong to the job."),
    PageBreak(),
]

story += heading("01  /  REQUESTS AND ENDPOINTS", "A service window with an address")
story += [
    para("An endpoint is a particular address where a program can ask a server to do something. Imagine a building with service windows. The address tells you which window to visit. The HTTP method tells the window what sort of request you are making."),
    table(["Method", "Usual job", "Example"], [
        ("GET", "Read information", "GET /api/services/"),
        ("POST", "Send information that may create or change a record", "POST /api/payments/process/"),
    ], [24 * mm, 76 * mm, 66 * mm]),
    para("The address <b>/api/payments/process/</b> is an endpoint. The API part means that software can call it and receive structured data. This project uses JSON, which is text arranged as names and values."),
    code("{\n  \"branch_id\": 4,\n  \"service_id\": 12,\n  \"payer_name\": \"Example Payer\",\n  \"payer_id_type\": \"NATIONAL_ID\",\n  \"payer_id_number\": \"DEMO-123\",\n  \"payer_phone\": \"+268 7600 0000\",\n  \"payment_method\": \"CASH\",\n  \"amount_tendered\": \"500.00\"\n}"),
    para("The server reads each named value. The service ID and branch ID are row numbers from the local database, so the numbers above only work if those records exist. The server checks the fee itself; a browser cannot decide the official amount by changing its own screen."),
    para("What comes back?", "AppendixH2"),
    code("{\n  \"status\": \"SUCCESS\",\n  \"transaction\": {\"prn\": \"PRN-202610-ABC123\"},\n  \"receipt\": {\"receipt_number\": \"EPTC-REC-2026-ABCDEF12\"},\n  \"change_returned\": 0\n}"),
    para("The response is the server telling the caller what it recorded. <b>201</b> means a new record was created successfully. <b>400</b> means the request needs correction. <b>404</b> means something was not found. <b>409</b> means the current payment state conflicts with the request. <b>422</b> means the server understood the request but rejected the payment amount."),
    PageBreak(),
]

story += heading("02  /  HOW DJANGO CHOOSES THE CODE", "From URL to Python function")
story += [
    para("A request begins in the browser. Django compares its address with the route lists. A matching route sends the request to one Python function. That function is called a <b>view</b>. A view decides whether it needs to read records, save records, or show a page."),
    code("Browser form\n    |\n    v\nrecords/urls.py          /counter/ -> post_office_counter\n    |\n    v\nrecords/views.py         read submitted form values\n    |\n    v\nrecords/workflow.py     check payment rules and save records\n    |\n    v\nrecords/models.py       describe database records\n    |\n    v\nHTML receipt page or JSON response"),
    table(["File", "Question it answers"], [
        ("config/urls.py", "Which group of routes should get this address?"),
        ("records/urls.py", "Which page function handles the browser address?"),
        ("records/api_urls.py", "Which API handler handles a JSON address?"),
        ("records/views.py", "How does a browser page handle this request?"),
        ("records/api_views.py", "How does an API return JSON for this request?"),
        ("records/workflow.py", "What rules must be true before a payment is accepted?"),
        ("templates/records/", "What HTML should the browser display?"),
    ], [51 * mm, 115 * mm]),
    para("A browser form normally uses <b>POST</b> when it is sending information that changes the database. A page refresh uses <b>GET</b> to ask for information. Django's CSRF token is an extra check on browser forms. It helps make sure a form submission came from a page served by this site."),
    para("The REST API and the browser pages share the workflow rules. That is useful because a teller should not get one fee rule on the website and a different fee rule through the API."),
    PageBreak(),
]

story += heading("03  /  DATABASE RECORDS", "A model is a form for one kind of row")
story += [
    para("A database is a collection of organized tables. A <b>model</b> is Django's Python description of one table. Each object made from that model corresponds to one row. For example, one <b>PaymentObligation</b> object is one request to pay for one service."),
    code("class PaymentObligation(models.Model):\n    prn = models.CharField(max_length=40, unique=True)\n    service = models.ForeignKey(ServiceItem, on_delete=models.CASCADE)\n    payer = models.ForeignKey(CitizenProfile, on_delete=models.CASCADE)\n    amount_due = models.DecimalField(max_digits=10, decimal_places=2)\n    status = models.CharField(max_length=20, default='PENDING')"),
    table(["Code word", "Meaning in this example"], [
        ("class", "Create a named model type."),
        ("CharField", "Store a short piece of text."),
        ("ForeignKey", "Link this row to another row. A service can have many obligations."),
        ("DecimalField", "Store a money-like amount with a fixed number of decimal places."),
        ("unique=True", "Do not allow another row to reuse this PRN."),
    ], [43 * mm, 123 * mm]),
    para("A <b>migration</b> is a saved instruction for changing the shape of the database. If Python says a model has a new field, the database needs a migration before it can store that field. This project has two migration files: the first creates the tables; the second aligns existing table fields with the current models."),
    para("Why use Decimal for money?", "AppendixH2"),
    para("A normal computer decimal number is often stored in a binary format that cannot represent every cent exactly. That can produce awkward values such as 0.30000000004 after adding money. Python's <b>Decimal</b> and Django's <b>DecimalField</b> keep money arithmetic in decimal form, where cents behave like cents."),
    PageBreak(),
]

story += heading("04  /  ONE PAYMENT THROUGH THE CODE", "Read the important path slowly")
story += [
    para("Open <b>records/views.py</b> and find <b>post_office_counter</b>. This is the browser view. It checks whether the browser submitted the payment form and then gathers those fields into a <b>Tender</b> value."),
    code("payment, receipt = collect_payment(Tender(\n    branch_id=int(request.POST.get('branch_id') or 0),\n    service_id=int(request.POST.get('service_id') or 0) or None,\n    prn=request.POST.get('prn', ''),\n    amount=Decimal(request.POST.get('amount_tendered', '0')),\n    method=request.POST.get('payment_method', 'CASH'),\n    teller_name=request.POST.get('teller_name', ''),\n    teller_username='eptc.teller',\n))"),
    para("<b>request.POST</b> is the set of values sent by the browser form. <b>.get('field')</b> asks for one value by its form name. <b>Decimal(...)</b> turns the typed amount into exact decimal money. <b>Tender(...)</b> bundles the payment details into one clearly named package."),
    para("The API view builds the same Tender package from JSON. Both views then call the same function, <b>collect_payment</b>, in records/workflow.py. That function looks up the active branch and the active service, checks the PRN if one was supplied, and compares the amount with the saved obligation."),
    para("A condition is a question that chooses what happens next:", "AppendixH2"),
    code("if tender.amount < due:\n    raise WorkflowError(\n        'Payment is below the required fee.',\n        'FLAGGED_UNDERPAYMENT',\n        422,\n        due,\n        due - tender.amount,\n    )"),
    para("Read <b>if</b> as 'when this is true'. If the offered amount is below the saved fee, the function raises a <b>WorkflowError</b>. The browser view turns it into a message. The API view turns it into JSON with an HTTP status. In both cases no payment record is made."),
    PageBreak(),
]

story += heading("05  /  KEEPING A PAYMENT TOGETHER", "Why the transaction wrapper matters")
story += [
    para("After validation, the workflow creates a transaction, marks the obligation paid, creates the receipt, and writes an audit entry. If only the first two steps succeeded, the application would be left in a confusing state: money recorded but no receipt."),
    code("@transaction.atomic\ndef collect_payment(tender: Tender):\n    ...\n    payment = PaymentTransaction.objects.create(...)\n    obligation.status = 'PAID'\n    obligation.save(...)\n    receipt = OfficialReceipt.objects.create(...)\n    SystemAuditLog.objects.create(...)\n    return payment, receipt"),
    para("<b>@transaction.atomic</b> asks the database to treat these writes as one unit. If an error occurs before the function finishes, Django rolls the database work back. A database transaction here is a safety boundary. A <b>PaymentTransaction</b> is a separate thing: it is the row describing the payment."),
    para("This code also has a uniqueness rule linking one payment transaction to one obligation. It prevents the ordinary application flow from paying the same PRN twice. On a production database, a simultaneous double-click still needs careful concurrency handling and a payment-provider idempotency key."),
    para("What happens after the receipt?", "AppendixH2"),
    table(["Action", "What changes"], [
        ("ERS reconciliation", "Accepted unbatched transactions get a batch number and reconciliation timestamp."),
        ("Ministry issues a service", "The receipt status becomes SERVICE_ISSUED and the obligation becomes FULFILLED."),
        ("Treasury transfer", "Nothing is transferred. The local demonstration stops before this external action."),
    ], [47 * mm, 119 * mm]),
    para("The payment methods on the screen describe what a teller says they collected. No bank or mobile-money system confirms that money moved. The sample receipt's verification token is a generated reference string, not a cryptographic signature."),
    PageBreak(),
]

story += heading("06  /  TESTS AS SMALL PROOFS", "How to read the checks")
story += [
    para("A test is a small program that sets up a known situation and checks what the application does. Django runs each test with a temporary database, so the test records do not mix with the saved demo database."),
    code("python manage.py check\npython manage.py makemigrations --check --dry-run\npython manage.py test"),
    table(["Command", "What it checks"], [
        ("check", "Django can load the project and its settings."),
        ("makemigrations --check --dry-run", "The model definitions match the checked-in migration files."),
        ("test", "The saved checks for the models, API, and browser workflow pass."),
    ], [74 * mm, 92 * mm]),
    para("A useful payment test does not only check that the page returned a success status. It checks the saved state too: one transaction exists, the obligation is paid, the receipt points to that transaction, and an extra attempt with the same PRN cannot make another payment."),
    para("Tests are not a certificate that every possible situation is correct. They are examples that the computer repeats exactly. A test for cash change does not automatically prove that mobile-money overpayment is rejected; that needs its own case."),
    para("The current application tests cover accepted and rejected payments, PRN and receipt lookup, the service catalogue and session context, reconciliation rules, and the browser journey through ministry fulfillment."),
    PageBreak(),
]

story += heading("07  /  GIT FOR A TEAM", "How to share your changes")
story += [
    para("Git is a history book for project files. A <b>commit</b> is one named checkpoint. GitHub stores a shared copy online. The local project is already connected to the repository shown in the project README."),
    code("git status\ngit switch -c revenue-demo-update\ngit add -- .gitignore README.md requirements.txt config records templates static docs output/pdf\ngit status\ngit commit -m \"Complete revenue collection demo\"\ngit push -u origin revenue-demo-update"),
    para("Before adding files, use <b>git status</b> to see what has changed. The branch command gives your work its own lane, so it does not immediately change the shared main branch. <b>git add</b> chooses which changes enter the next checkpoint. <b>git commit</b> saves a local checkpoint. <b>git push</b> sends that branch to GitHub. Then open the project on GitHub and create a pull request asking for the branch to be merged into main."),
    para("A teammate can download the shared version by cloning the project. They then create their own Python environment, install the listed packages, migrate the database, and seed sample data. Do not send the SQLite database around as a way to share source changes."),
    code("git clone https://github.com/Al-kides/411.git\ncd 411\npython -m venv .venv\n.venv\\Scripts\\Activate.ps1\npython -m pip install -r requirements.txt\npython manage.py migrate\npython manage.py seed_eswatini_data"),
    para("A merge conflict means two people changed the same part of a file and Git needs a person to choose how those changes fit together. Read both versions, keep the intended change, remove conflict markers, run the checks, and then commit the repaired file."),
    para("Never add `.env`, a real secret key, a real payer database, or personal identity data to GitHub. The demo database and Python virtual environment are ignored by Git."),
    PageBreak(),
]

story += heading("08  /  WHAT THE ASSIGNMENT STILL NEEDS", "Keep the hand-in honest and complete")
story += [
    para("The repository now supports the runnable demo, the user manual, an architecture page with DFDs and a class diagram, a setup README, and automated checks. The larger assignment asks for some separate materials too."),
    table(["Assignment item", "What is present here", "What to do"], [
        ("Inter-institutional process and DFD", "Process diagrams and data-flow dictionary in the app.", "Use the process explanation in the report and verify its sources."),
        ("REST architecture and design", "Target architecture diagram and model class diagram.", "Explain functional and non-functional requirements, patterns, and technology choices in the report."),
        ("Runnable implementation", "Django pages, API, seed data, and tests.", "Commit and push the final source, then demonstrate it on a clean setup."),
        ("User manual", "This manual explains screens, setup, APIs, and code basics.", "Share it with teammates and fix any team-specific details they find."),
        ("Project report PDF", "Not included in the code repository yet.", "Prepare the report sections requested by the brief."),
        ("Presentation slides", "Not included yet.", "Build slides from the report and demo journey."),
        ("8-10 minute video", "Not recorded here.", "Record the presentation and a live run of the full payment flow."),
        ("Team identity details", "Names and student numbers were not supplied.", "Add the real names, student numbers, and profile links before submission."),
    ], [43 * mm, 59 * mm, 64 * mm]),
    para("The GitHub remote can be checked in the project README. A configured remote does not mean the newest local edits have been pushed. Check Git status, commit the final source, and open the online repository to confirm it contains the README, migration, templates, and manual."),
    PageBreak(),
]

story += heading("09  /  FINAL SUBMISSION", "Turn the project into a complete hand-in")
story += [
    table(["Assignment part", "What your team must include"], [
        ("Process research · 3–5 pages", "Explain the organizations, people, roles, activities, information exchanged, requirements, and process diagram. Cite sources in the report."),
        ("System design · 8–12 pages", "Explain functional and non-functional requirements, architecture and communication, design patterns, chosen tools, and a class diagram."),
        ("Implementation · 30%", "Share the source code and supporting README in the GitHub project. Include the project URL and each member's GitHub profile URL."),
        ("Project report · 10%", "Use the required sections: Introduction, Requirement Analysis, System Design, Implementation Details, Conclusion, and References."),
        ("Presentation · 10%", "Make an 8–10 minute recording. Present the report, demonstrate the working flow, and be ready for the class questions."),
    ], [49 * mm, 117 * mm]),
    para("The brief says the compressed Moodle submission must contain the report as a PDF, the source code, the presentation slides, and the presentation video. Put every team member's real name and student number in the submitted materials. One member submits for the team."),
    para("The deadline in the brief is 4 November 2026 at 23:00. It says there are no extensions and allows ten submission attempts. Upload a draft early. After the final upload, download the compressed file, open it, and check that the PDF, slides, video, and source are all present and readable."),
    para("This project folder currently contains the demo and its user manual. It does not contain the assignment report, slides, video, or team identity details yet. Add those real team deliverables before calling the hand-in complete.", "AppendixQuote"),
    PageBreak(),
]

story += heading("10  /  A READING ROUTE", "Where to look when you want to learn more")
story += [
    para("If you want to understand the project without trying to read every file at once, follow this path:"),
    table(["First", "Then", "What you learn"], [
        ("README.md", "Run the app", "What the project does and how to start it."),
        ("records/models.py", "Open the class diagram", "Which facts the database keeps and how they connect."),
        ("records/urls.py", "records/views.py", "How a browser address reaches a Python function."),
        ("records/workflow.py", "records/tests.py", "What rules payments must pass and how those rules are checked."),
        ("records/api_urls.py", "records/api_views.py", "How software asks the same system for JSON data."),
        ("templates/records/", "static/css/style.css", "How browser pages are written and styled."),
    ], [52 * mm, 55 * mm, 59 * mm]),
    para("When you see a new Python expression, ask three questions: What value goes in? What job does this line do? What value or change comes out? That habit usually turns a scary block of code into a list of small steps."),
    para("If a function is hard to understand, read its name, its inputs, and its return value first. Then read the conditions. Then read the database writes. You do not need to understand the whole application at once; follow one request at a time."),
    para("A final honest summary", "AppendixH2"),
    para("The demo is end to end as a local software workflow: a citizen can create a PRN, a teller can record a payment, the app can issue a receipt, ERS can reconcile the record, and a ministry officer can mark service fulfillment. The bridge to real bank, ERS, ministry, and Treasury systems remains proposed work."),
]

SimpleDocTemplate(
    str(TEMP),
    pagesize=A4,
    rightMargin=22 * mm,
    leftMargin=22 * mm,
    topMargin=25 * mm,
    bottomMargin=24 * mm,
    title="Code Guide Extension - Eswatini Revenue Collection",
    author="Codex",
).build(story, onFirstPage=page_furniture, onLaterPages=page_furniture)

writer = PdfWriter()
reader = PdfReader(str(FINAL))
for page in reader.pages[:BASE_PAGE_COUNT]:
    writer.add_page(page)
appendix = PdfReader(str(TEMP))
for page in appendix.pages:
    writer.add_page(page)
writer.add_metadata({
    "/Title": "Eswatini Revenue Collection - Extended User Manual and Beginner Code Guide",
    "/Subject": "User manual, API guide, beginner code explanations, and coursework readiness",
})
with FINAL.open("wb") as stream:
    writer.write(stream)
TEMP.unlink()
print(f"Updated {FINAL} with {len(appendix.pages)} beginner-guide pages")
