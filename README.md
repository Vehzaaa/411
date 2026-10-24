# Eswatini Government Revenue Collection Demo

This Django project demonstrates one connected payment journey across a citizen portal, EPTC post office counter, ERS reconciliation desk, and Government ministry screen. It is a coursework prototype that stores the demo workflow in one SQLite database.

## Run the demonstration

Open PowerShell in this folder and run:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_eswatini_data
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in a browser. Leave the terminal running while you use the site. Press `Ctrl+C` to stop the server.

If PowerShell refuses to activate the environment, run the commands using `.venv\Scripts\python.exe` in place of `python`.

The seed command adds sample ministries, fee catalogue entries, 16 post office branches, payer profiles, receipts, and transactions. The fees and sample people are demonstration data; confirm any real service fee or requirement with the responsible institution before using it outside a classroom demo.

## Follow the whole user journey

1. Visit `/citizen/` and create a payment reference number (PRN).
2. Visit `/counter/`, enter the PRN, choose a branch and payment method, then submit the amount due.
3. Open the receipt and search for its PRN or receipt number in the citizen portal.
4. Visit `/ers-admin/` and reconcile the accepted transactions into a batch.
5. Visit `/ministry-gateway/` and mark the service as issued.
6. Visit `/` to see the updated dashboard or download the transaction CSV from the ERS desk.

Cash may exceed the fee and the difference is shown as change. Electronic payment amounts must equal the fee. Underpayments are rejected. An already paid PRN cannot be reused.

## Pages

| Page | Address | Purpose |
| --- | --- | --- |
| Dashboard | `/` | Revenue totals and recent activity |
| Citizen portal | `/citizen/` | Service catalogue, PRN creation, and exact-reference lookup |
| Post office counter | `/counter/` | Capture a walk-in request or collect against a PRN |
| ERS desk | `/ers-admin/` | Review and batch unreconciled transactions |
| Ministry gateway | `/ministry-gateway/` | View ministry receipts and record fulfillment |
| DFD and architecture | `/architecture-dfd/` | Context, process, target REST architecture, class diagram, and data flows |
| API sandbox | `/api-sandbox/` | Make example requests to the JSON API |
| Django admin | `/admin/` | Database administration after creating a Django superuser |

## API routes

All API responses use JSON. GET reads information. POST sends information that may create or change a record.

| Method and route | Purpose |
| --- | --- |
| `GET /api/auth/` | Read the current demonstration session context |
| `POST /api/auth/` | Set an allowed demonstration role and optional active branch |
| `GET /api/services/` | List active services; filter with `?ministry=MHA`, `?category=TRAVEL_DOCS`, or `?search=passport` |
| `GET /api/services/ministries/` | List active ministries |
| `GET /api/services/branches/` | List operational post office branches |
| `POST /api/payments/process/` | Create a walk-in payment or pay an existing PRN |
| `GET /api/payments/verify-prn/?prn=...` | Read a payment obligation |
| `GET /api/payments/receipt/?number=...` | Look up an official receipt |
| `GET /api/transactions/` | List transactions; optional filters include `branch`, `ministry`, `method`, `reconciled`, and `q` |
| `GET /api/reports/` | Read revenue and reconciliation totals |
| `GET /api/admin/` | Read ERS batch and pending reconciliation information |
| `POST /api/admin/` | Reconcile pending accepted transactions |

For a new payment, send `branch_id`, `service_id`, `payer_name`, `payer_id_type`, `payer_id_number`, `payer_phone`, `payment_method`, and `amount_tendered`. To pay a request already created by the citizen, send `branch_id`, `prn`, `payment_method`, and `amount_tendered`.

## Where the code lives

| File | Responsibility |
| --- | --- |
| `config/settings.py` | Django configuration and local development defaults |
| `config/urls.py` | Connects the browser pages, API, and Django admin |
| `records/models.py` | Database record types and their relationships |
| `records/workflow.py` | Shared PRN, payment, receipt, reconciliation, and ministry rules |
| `records/views.py` | Browser page handlers |
| `records/api_views.py` | JSON API handlers |
| `records/serializers.py` | Validates API input and formats API output |
| `records/urls.py`, `records/api_urls.py` | Browser and API route maps |
| `records/migrations/` | Versioned database structure changes |
| `records/management/commands/seed_eswatini_data.py` | Reusable demonstration-data setup |
| `templates/records/` | Browser pages |
| `static/css/style.css` | Shared page styling |
| `records/tests.py` | Checks for model, API, and full browser workflow behavior |

The payment rule is in `records/workflow.py` so the browser counter and REST API follow the same checks. Database writes for a payment and its receipt run as one unit. Money uses Python `Decimal` and Django decimal fields so cents are not calculated with binary floating-point numbers.

## Settings for a hosted environment

The default settings are for a local classroom demonstration. Before hosting, set a private `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=false`, and provide the host names in `DJANGO_ALLOWED_HOSTS` as a comma-separated list. Django stops at startup when debug mode is off and the secret key is missing.

The demo does not log staff into verified organization accounts. The `/api/auth/` endpoint sets a demonstration role in the browser session; it is not authentication or role-based authorization. The payment methods are recorded as sample tender details and are not confirmed by a real mobile-money or card provider. Reconciliation records a batch but does not transfer money to Treasury. Ministry status changes are local database changes rather than live notifications. The diagrams show the proposed integrations and label them as planned.

Do not use this prototype to collect real money or store real citizen identifiers. A live system needs institution-approved service data, real identity and access controls, payment-provider confirmation, ERS and ministry interfaces, Treasury settlement, deployment security, and operational approval.

## GitHub and coursework checklist

The configured repository remote is [github.com/Al-kides/411](https://github.com/Al-kides/411). Check that your own GitHub profile and team membership are correct before submitting. Local changes must be committed and pushed before Moodle can receive the latest code.

The codebase contains the demo, process DFDs, proposed REST architecture, a class diagram, tests, and this setup guide. The assignment also asks for a separate report PDF, presentation slides, and an 8-10 minute recorded presentation. Those files are not currently part of this repository. The submission must also include the real names, student numbers, and GitHub profile links for every team member; those details need to come from the team and must not be guessed.

## Development checks

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The SQLite database, virtual environment, and temporary Python dependencies are local working files. Commit source, templates, migrations, tests, and documentation instead.
