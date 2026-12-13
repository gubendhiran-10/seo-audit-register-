# Implementation Notes — SEO Audit Register

**Assessment:** FS-047 (ES-047) — Full Stack Development  
**Author Role:** Individual Full-Stack Prototype Implementation

---

## 1. Development Approach

The project was built following an incremental three-stage full-stack workflow:

1. **Data Modeling & Persistence Layer (`database.py`):**
   - Designed a normalized `seo_issues` table in SQLite (`seo_audit.db`) with explicit columns for URL, title, description, category, priority, status, and UTC timestamps (`created_at`, `updated_at`).
   - Added an `app_meta` table storing a `seeded` flag so sample fictional records are inserted once on initial setup. If a user deletes all records to verify empty-state handling, restarting the application will not unexpectedly re-insert deleted sample data.
   - All database queries use parameterized `?` placeholders via Python's built-in `sqlite3` module to eliminate SQL injection risks.

2. **REST API, Validation & Security Layer (`app.py`):**
   - Implemented an application factory (`create_app`) supporting custom database paths for isolated automated testing.
   - Built all required RESTful endpoints (`/api/issues`, `/api/issues/<id>`, `/api/issues/<id>/fix`, `/api/dashboard`) returning structured JSON and accurate HTTP status codes (`200`, `201`, `400`, `403`, `404`, `500`).
   - Added input sanitization (`_sanitize_single_line`, `_sanitize_multiline`) and strict validation (`validate_url`, `validate_issue_payload`) checking URL schemes (`http`/`https`), hostnames, string length bounds, and enum membership for categories, priorities, and statuses.
   - Implemented a lightweight Role-Based Access Control (RBAC) toggle (`SEO Auditor` vs. `Viewer`) via Flask session and `X-User-Role` header so read-only viewers are blocked at both the UI and API levels (`403 Forbidden`) without needing real user credentials.

3. **Frontend UI & Interactive Behavior (`templates/`, `static/`):**
   - Styled with a clean blue-and-white palette using responsive CSS Grid and Flexbox layouts, sidebar navigation with mobile drawer toggle, semantic status/priority badges, and accessible confirmation modals.
   - Implemented `static/js/script.js` using `fetch()` against the Flask API and safe DOM construction (`textContent` / `createElement`) to prevent Cross-Site Scripting (XSS) when rendering user-entered titles, URLs, and descriptions.
   - Implemented dual-layer validation so users receive immediate inline feedback before network requests while the backend remains the source of truth.

## 2. Tools & Libraries Used

- **Python 3.12 & Flask 3.1.3:** Lightweight web framework for routing, Jinja2 template rendering, session management, and JSON APIs.
- **SQLite 3:** Zero-configuration relational database stored locally in `seo_audit.db`.
- **HTML5 / CSS3 / Vanilla JavaScript:** Zero external frontend framework overhead, making the codebase beginner-friendly and easy to inspect.
- **Pytest:** Automated API and persistence verification suite covering CRUD, validation, RBAC, and database reload persistence.
- **python-pptx:** Programmatic generation of the 10-slide submission deck (`SEO_Audit_Register_Presentation.pptx`).
- **Git & GitHub:** Version control with `.gitignore` excluding `.venv/` and temporary cache files.

## 3. Key Features Highlight

- **Real-Time Dashboard Metrics:** Summary cards, category/priority distribution bars, and a 5-item Recent Activities feed derived directly from SQLite aggregate queries.
- **One-Click Fix Remediation:** `PATCH /api/issues/<id>/fix` updates status to `Fixed`, refreshes `updated_at`, updates dashboard counts immediately, and preserves state across browser refreshes and server restarts.
- **Dynamic Search & Filtering:** Server-backed filtering (`GET /api/issues?search=...&status=...&priority=...&category=...`) paired with debounced search input and distinct empty states.
- **Safe Error Handling:** Custom Flask error handlers ensure `/api/*` errors always return clean JSON without leaking stack traces.
