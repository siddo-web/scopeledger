# ScopeLedger

A full-stack project scope and change request management workspace for agencies and freelancers. Keep baseline budgets, proposed scope, approval decisions and revised project costs in one place.

![Dashboard](docs/dashboard.png)

## Features

- Multiple projects and independent change registers
- Draft → submitted → approved/rejected workflow with decision history
- Integer-cent monetary calculations and server-derived budget summaries
- Search, status filters and CSV export (with formula-injection protection)
- Responsive desktop dashboard and stacked mobile request list
- Real SQLite persistence, validated JSON API and transactional status changes
- Tailwind CSS 4.1.10 compiled locally, with custom CSS tokens and component styles

## Quick start

Requires Python 3.10+; no third-party Python packages needed for local use. The compiled stylesheet is included, so Node.js is not needed to run the application.

```sh
python app.py
```

Open http://127.0.0.1:8000. Sample records are seeded by default when the database is empty. Set `SCOPE_SEED=0` before starting for an empty workspace.

### Rebuild CSS

With Node.js 20+ and npm, run `npm install` followed by `npm run build:css`. Edit `frontend/styles.css` (Tailwind `@apply` and custom styles); do not edit generated `static/styles.css` directly. The Tailwind version is pinned in package.json. No browser CDN is used.

### Configuration

Environment variables: `HOST` (127.0.0.1), `PORT` (8000), `SCOPE_DB` (scopeledger.db beside app.py), `SCOPE_SEED` (1). `.env.example` documents settings; Python reads the process environment, not the file automatically.

## Architecture

`static/app.js` renders the workspace and calls same-origin JSON endpoints. `app.py` routes WSGI requests and enforces content type, request size, same-origin write checks and a restrictive CSP. `store.py` validates inputs, computes cost from integer cents and uses parameterized SQLite queries. `schema.sql` defines projects, requests and events. State changes and event inserts occur in one transaction. There is no authentication or actual client approval portal: the operator records decisions manually.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/projects | List projects |
| POST | /api/projects | Create project (name, client, budget in dollars) |
| GET | /api/projects/{id} | Project, requests, history and summary (money in cents) |
| POST | /api/projects/{id}/requests | Create draft (title, description, hours, rate in dollars) |
| POST | /api/requests/{id}/transition | Record status and optional note |

## Tests

```sh
python -m unittest discover -s tests -p 'test_app.py' -v
node --check static/app.js
```

Optional Chromium browser checks: install Playwright (`pip install playwright`, `playwright install chromium`) and set `CHROMIUM_PATH` to the Chromium executable (default `/usr/bin/chromium`), then `python tests/browser_check.py`. The browser harness loads the actual HTML/CSS/JS and bridges fetch to the real WSGI application with a temporary SQLite database. It tests project creation, approval, budget recalculation, filters, export and mobile overflow. It does not test actual HTTP navigation, public hosting or a full accessibility audit.

## Deployment

For a disposable portfolio demo only, create a Render Python Web Service from the repository. Use build command `pip install gunicorn`, start command `gunicorn 'app:from_env()' --bind 0.0.0.0:$PORT`, and environment `SCOPE_SEED=1`. The precompiled CSS is committed. A free instance may reset the SQLite database when restarted, redeployed or suspended. Use fictional data only: public instances are shared and writable, with no authentication. For actual business use, implement authentication, role-based permissions, tenant isolation, backups and persistent storage before exposing the system. GitHub Pages cannot run this backend.

Live demo: not deployed yet. Add the verified URL after publishing.

## Screenshots

[Request detail](docs/request-detail.png) · [Mobile workspace](docs/mobile.png)

Screenshots are captured from the actual application with fictional seed data using the browser harness.

## Suggested commits

- feat: implement SQLite project and request workflow
- feat: build responsive Tailwind dashboard
- test: cover API validation and approval transitions
- docs: add screenshots and deployment instructions

## License

MIT (included; review before publication).
