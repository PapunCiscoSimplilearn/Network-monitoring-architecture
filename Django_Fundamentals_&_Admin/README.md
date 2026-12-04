# NetPulse: Django Fundamentals & Admin

An independent Django application for maintaining a network device inventory. It uses its own SQLite database and does not use the earlier FastAPI/React application or its database. The status is a manually maintained inventory field, not a live connectivity probe.

## Setup

Open this folder as its own VS Code workspace. Python 3.10 or later is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

On Windows PowerShell, use `python -m venv .venv` and activate with `.\.venv\Scripts\Activate.ps1`; then use the remaining commands above. If PowerShell blocks activation, follow your organization's execution-policy guidance. Create your own superuser interactively; never share or commit your password. This is a local development configuration, not a production deployment.

Routes: [dashboard](http://127.0.0.1:8085/), [inventory](http://127.0.0.1:8085/devices/) and [admin](http://127.0.0.1:8085/admin/). The Add device button opens the Admin creation form and requires an authorized login.

## Project, App And MTV

The `netpulse_django` project holds site-wide settings and URL routing; the `devices` app owns the device model, admin, views and templates. A request follows: browser -> URL -> view -> model/ORM -> SQLite -> template -> browser. The view computes summary counts and inventory filters from the database, and templates render the results as HTML.

## Admin And Migrations

Sign in to Admin to add, change or delete devices, or search and filter the list. After editing a model, run:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
```

Migrations describe and apply schema changes; the Django ORM maps Python model operations to SQL against this project's `db.sqlite3`.

## Sample Data And ORM

```bash
python manage.py seed_devices
python manage.py seed_devices
```

The command uses `get_or_create` by device ID and never updates or deletes existing records. On a fresh database the first run creates 15 devices and the second creates 0. The dashboard shows 15 total, 11 online, 4 offline and 5 locations. Existing records, including IDs that match the samples, can change these totals.

Try the ORM in `python manage.py shell`:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status='Online')
Device.objects.filter(device_type='Router')
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='router')
```

`all()` selects rows, `count()` counts them, and `filter()` adds SQL conditions; `icontains` is a case-insensitive substring match. QuerySets are generally evaluated when their results are needed.

## Verification And Evidence

```bash
python manage.py check
python manage.py test
```

Tests use a separate temporary test database, not your inventory. Capture screenshots of:

- Admin Devices list showing Add and Change actions.
- Dashboard counts (15 / 11 / 4 / 5 on an otherwise empty database).
- Inventory search and status/type filter results, and the Add device form.
- First and second seed outputs and passing test results.

Before seeding a fresh database, the dashboard should show zero for all four counts. Adding records manually changes the totals.