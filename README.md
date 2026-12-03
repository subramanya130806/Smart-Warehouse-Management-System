# ECWMS — Electronics Components Warehouse Management System

A smart warehouse web application for electronics laboratories: **barcode-driven** stock
management for parts like MCUs, chip resistors, sensors and connectors. Built with
**Flask 3 + SQLAlchemy + SQLite**, it scans barcodes through **two capture paths** — a
USB hand-held scanner (keyboard wedge) **and** any webcam/phone camera decoded
server-side with **pyzbar (Code 128)** — and keeps an append-only audit trail of every
movement.

![Dashboard](docs/screenshots/01_dashboard.png)

## Features

| Module | What it does |
| --- | --- |
| **Dashboard** | KPI cards (parts, units, stock value, 24 h activity), low-stock watchlist, recent movements |
| **Scan Station** | USB keyboard-wedge input + camera capture (`getUserMedia` → JPEG frame → pyzbar), beep feedback, action shortcuts |
| **Components** | Full CRUD with unique part numbers, search/filter/pagination, per-part detail with history |
| **Barcode labels** | Code 128 PNG per component + printable batch sheet (up to 48 labels) |
| **Inbound / Outbound** | Two-phase scan-then-confirm movement forms; over-picks are rejected server-side |
| **Movement history** | Filters (text, type, time window) + one-click **CSV export** |
| **Low-stock alerts** | Per-part reorder points flagged on the dashboard and inventory list |
| **Manage** | Categories, suppliers and storage locations (zone-shelf-bin) |

Every component's **part number is its barcode payload**, so a scan is a primary-key-style
lookup — no mapping table, no ambiguity.

## Screenshots

| | |
| --- | --- |
| ![Scan station](docs/screenshots/03_scan_station.png) | ![Camera mode](docs/screenshots/03b_scan_camera_mode.png) |
| ![Inbound](docs/screenshots/04_inbound_scan.png) | ![Component detail](docs/screenshots/06_component_detail.png) |

More sample outputs live in [`docs/screenshots/`](docs/screenshots/) (9 images):
dashboard, component list, scan station (USB + camera), inbound and outbound
scans, component detail, barcode label and movement history.

## Quick start

```bash
# 1. Clone and enter the project
git clone https://github.com/subramanya130806/ecwms.git && cd ecwms

# 2. Virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Dependencies (system lib only needed for *camera* decoding)
pip install -r requirements.txt
sudo apt install libzbar0          # Debian/Ubuntu; macOS: brew install zbar

# 4. Create the database with 60 realistic demo components
python seed.py                     # --reset rebuilds an existing database

# 5. Run
python run.py                      # http://127.0.0.1:5000
HOST=0.0.0.0 python run.py         # expose on the LAN for phone cameras
```

> USB scanner mode works **without** libzbar; only the camera decode path needs it.

### Scanning with a USB hand-held scanner

Configure the scanner in HID keyboard / keyboard-wedge mode (the factory default of
most models). Focus the scan field on any movement or scan page, pull the trigger — the
device types the payload and presses Enter, and the page resolves it via
`GET /api/scan/lookup`.

### Scanning with a camera

Open **Scan Station → Camera**, press *Start camera*, frame the barcode inside the
reticle and press *Capture & decode* (or enable *Auto mode*, 1.2 s interval). Frames are
JPEG-encoded in the browser and decoded at `POST /api/scan/decode` with pyzbar.

## Barcode pipeline

```text
USB path     scanner decodes label → HID keyboard types payload + Enter → GET /api/scan/lookup
Camera path  getUserMedia preview → canvas JPEG (manual / 1.2 s auto) → POST /api/scan/decode → pyzbar
Both paths   match components.part_number → JSON {component, next_url} → inbound / outbound / detail
```

## API endpoints

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/api/scan/lookup?code=` | GET / POST | Resolve a barcode payload to a component |
| `/api/scan/decode` | POST | Decode a camera frame (`{image: "data:image/jpeg;base64,..."}`) |
| `/components/<id>/label.png` | GET | Code 128 label PNG (cacheable) |
| `/stock/inbound` · `/stock/outbound` | GET / POST | Movement forms |
| `/stock/history` · `/stock/history/export.csv` | GET | Filterable log + CSV export |
| `/manage/<kind>` | GET / POST | Categories, suppliers, locations |

## Project structure

```text
ecwms/
├── run.py                  # development entry point
├── config.py               # dev / testing / production configs
├── seed.py                 # demo data: 60 parts, 211 movements
├── app/
│   ├── __init__.py         # application factory
│   ├── models.py           # 5 tables + Component.apply_movement() business rules
│   ├── barcode_utils.py    # Code 128 PNG generation (python-barcode)
│   ├── scanner.py          # pyzbar decoding with clean error handling
│   ├── routes/             # main, components, stock, scan, manage blueprints
│   ├── templates/          # 11 Jinja2 templates (offline, no CDN)
│   └── static/             # one stylesheet + scan-station JS
├── tests/                  # 40 pytest tests, isolated temp database
└── docs/                   # app screenshots (9 images)
```

## Testing

```bash
python -m pytest tests/ -v        # 40 passed
```

| Module | Tests | Focus |
| --- | --- | --- |
| `test_models.py` | 12 | Uniqueness, stock math, audit logging |
| `test_barcode.py` | 10 | Code 128 round trip, scan APIs, label endpoint |
| `test_routes.py` | 14 | Pages, CRUD, movement flows, CSV export |
| `test_stock.py` | 4 | Receive→pick lifecycle, negative-stock guard, KPIs |

Tests that require libzbar skip automatically on hosts without it.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `ECWMS_ENV` | `development` | development / testing / production |
| `ECWMS_SECRET_KEY` | dev key | Change in production |
| `ECWMS_DATABASE_URI` | `sqlite:///ecwms.db` | Any SQLAlchemy URI |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | `HOST=0.0.0.0` for LAN scanning |

## Roadmap

- Session-based authentication with receiver / inventory-manager roles
- CSRF tokens (Flask-WTF) before any internet-exposed deployment
- Consumption analytics and reorder-point suggestions from the transaction log
- Multi-warehouse scope and BOM picking for small production cells
- GitHub Actions CI running the pytest suite on every push

## License

[MIT](LICENSE) — free to use, modify and deploy in your own lab.
