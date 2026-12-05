# Session 4 — Step 3A–3E Templates, Mirror Kiosk & Weather (11–12 Nov 2026)

Back to [AI_Chat_Log.md](../AI_Chat_Log.md)

> Redacted full conversation transcript exported from local Antigravity IDE logs (internal tool JSON and sensitive credentials omitted).

---

## Thread `8db74459`

### Student (2026-11-11 15:29:25 UTC)

Lets begin step 3A

---

### AI Assistant (2026-11-11 15:30:20 UTC)

Let's dive into **Step 3A**, where we build two foundational Jinja2 templates:
1. **`frontend/templates/layout.html`** — The base Bootstrap 5 frame and navigation bar.
2. **`frontend/templates/login.html`** — The sign-in form that connects to `POST /login` in `main.py`.

---

### 🧠 Mental Model: Picture Frame & Reverse Address Lookup

Think of `layout.html` as a **reusable wooden picture frame** with two empty slots (`{% block content %}` and `{% block scripts %}`). Every page (`login.html`, `index.html`, `error.html`) slides its own canvas into that frame so you never duplicate the Bootstrap CSS/JS imports, navbar, or footer.

Inside the template, instead of hardcoding URLs like `/static/css/main.css` or `/login`, John Loane uses `{{ url_for('route_function_name') }}`—like looking up a contact by **name** in your phonebook rather than memorizing their phone number, so if a URL path ever changes in `main.py`, every link updates automatically.

---

### 🔍 Predict-Run-Observe Challenge

Before writing `layout.html`, inspect how `main.py` mounts static files and defines the dashboard route:

```python
# In main.py:
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard_page(request: Request, db: DBSession):
    ...
```

Now look at these two lines in a Jinja2 template:
```html
<!-- Line A -->
<a href="{{ url_for('dashboard_page') }}">Dashboard</a>

<!-- Line B (Spot the Bug!) -->
<link rel="stylesheet" href="{{ url_for('static', filename='css/main.css') }}">
```

❓ **Predict**:
1. What URL string will **Line A** generate?
2. **Spot the Bug**: In Flask, **Line B** uses `filename='css/main.css'`, but in **FastAPI / Starlette** (`Jinja2Templates`), what happens when `Line B` renders—and what keyword argument does FastAPI's `static` mount expect instead?

---

### 🛠️ Code to Write: `frontend/templates/layout.html`

Create `frontend/templates/layout.html` and type in this base layout:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {% if title %}
      <title>Mirror Haven — {{ title }}</title>
    {% else %}
      <title>Mirror Haven IoT Hub</title>
    {% endif %}
    <link
      href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
      rel="stylesheet"
      integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH"
      crossorigin="anonymous">
    <link rel="stylesheet" type="text/css" href="{{ url_for('static', path='css/main.css') }}">
  </head>
  <body class="bg-light d-flex flex-column min-vh-100">
    <header>
      <nav class="navbar navbar-expand-lg navbar-dark bg-dark border-bottom border-secondary shadow-sm">
        <div class="container">
          <a class="navbar-brand fw-bold" href="{{ url_for('dashboard_page') }}">
            🪞 Mirror Haven
          </a>
          <button
            class="navbar-toggler"
            type="button"
            data-bs-toggle="collapse"
            data-bs-target="#navbarNav"
            aria-controls="navbarNav"
            aria-expanded="false"
            aria-label="Toggle navigation">
            <span class="navbar-toggler-icon"></span>
          </button>
          <div class="collapse navbar-collapse" id="navbarNav">
            <ul class="navbar-nav me-auto">
              {% if user %}
                <li class="nav-item">
                  <a class="nav-link" href="{{ url_for('dashboard_page') }}">Control Dashboard</a>
                </li>
                <li class="nav-item">
                  <a class="nav-link" href="{{ url_for('mirror_kiosk_page') }}">Smart Mirror Kiosk</a>
                </li>
              {% endif %}
            </ul>
            <div class="navbar-nav">
              {% if user %}
                <span class="nav-item nav-link text-light me-2">
                  Signed in as <strong>{{ user.username }}</strong>
                </span>
                <a class="btn btn-outline-light btn-sm my-auto" href="{{ url_for('logout') }}">Logout</a>
              {% else %}
                <a class="btn btn-outline-light btn-sm my-auto" href="{{ url_for('login_page') }}">Sign In</a>
              {% endif %}
            </div>
          </div>
        </div>
      </nav>
    </header>

    <main role="main" class="container py-4 flex-grow-1">
      {% block content %}{% endblock %}
    </main>

    <footer class="bg-dark text-secondary text-center py-3 mt-auto border-top border-secondary">
      <div class="container small">
        Mirror Haven Smart IoT Vanity &amp; Routine Hub &bull; DkIT Year 3 IoT Development
      </div>
    </footer>

    <script
      src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"
      integrity="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz"
      crossorigin="anonymous"></script>
    {% block scripts %}{% endblock %}
  </body>
</html>
```

Once you have created `frontend/templates/layout.html` and shared your prediction on the two questions above, we will move straight into `frontend/templates/login.html`!

---

### Student (2026-11-11 15:40:16 UTC)

Line a will generate frontend/static
i dont know

---

### AI Assistant (2026-11-11 15:40:53 UTC)

### 🎯 Concept Breakdown: The Answers

#### 1. Line A: `url_for('dashboard_page')`
`url_for` takes the **name of the Python function** inside your FastAPI routes (`main.py`).
In `main.py`:
```python
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard_page(request: Request, db: DBSession):
```
Because `dashboard_page` is mapped to `@app.get("/")`, `url_for('dashboard_page')` produces:
```text
"/"
```
(It links straight to the root dashboard URL, not `frontend/static`).

---

#### 2. Line B: Flask vs FastAPI / Starlette (`path` vs `filename`)
- In **Flask**, static assets are resolved with:
  `url_for('static', filename='css/main.css')`
- In **FastAPI (Starlette)**, `app.mount("/static", ...)` requires the keyword parameter **`path`**, **not** `filename`:
  `url_for('static', path='css/main.css')`

If you mistakenly write `filename=` in FastAPI, Starlette raises a runtime routing exception:
`NoMatchFound: No route exists for the name "static" and params "filename"`.

---

### 📦 Step 3A Checklist: Two Files to Create

#### File 1: `frontend/templates/layout.html`
Create the file `frontend/templates/layout.html` (if you haven't yet) with the snippet from our previous message.

---

#### File 2: `frontend/templates/login.html`

### 🧠 Mental Model: The Order Form & Postbox
When a user signs in, `login.html` is like a paper order form:
1. `method="POST"` packages the form contents inside the HTTP request body so passwords never leak in the browser URL bar.
2. `action="{{ url_for('login_submit') }}"` targets the `login_submit` function in `main.py` (`POST /login`).
3. The `<input name="username">` and `<input name="password">` field names **must match exactly** with `username: str = Form(...)` and `password: str = Form(...)` in `main.py`—otherwise FastAPI rejects it with HTTP 422.

Create `frontend/templates/login.html`:

```html
{% extends "layout.html" %}

{% block content %}
<div class="row justify-content-center">
  <div class="col-12 col-sm-10 col-md-8 col-lg-5">
    <div class="card shadow-sm border-0 mt-4">
      <div class="card-header bg-dark text-white text-center py-3">
        <h4 class="mb-0 fw-bold">🪞 Mirror Haven Sign In</h4>
      </div>
      <div class="card-body p-4">
        {% if error %}
          <div class="alert alert-danger alert-dismissible fade show" role="alert">
            {{ error }}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
          </div>
        {% endif %}

        <form method="POST" action="{{ url_for('login_submit') }}">
          <div class="mb-3">
            <label for="username" class="form-label fw-semibold">Username</label>
            <input
              type="text"
              class="form-control"
              id="username"
              name="username"
              placeholder="e.g. admin"
              required
              autofocus>
          </div>
          <div class="mb-3">
            <label for="password" class="form-label fw-semibold">Password</label>
            <input
              type="password"
              class="form-control"
              id="password"
              name="password"
              placeholder="Enter password"
              required>
          </div>
          <div class="d-grid gap-2 mt-4">
            <button type="submit" class="btn btn-primary fw-semibold py-2">
              Sign In to Hub
            </button>
          </div>
        </form>
      </div>
      <div class="card-footer bg-light text-center py-2 text-muted small">
        Default Hub Admin: <code>admin</code> / <code>password</code>
      </div>
    </div>
  </div>
</div>
{% endblock content %}
```

---

Let me know once you have saved both `frontend/templates/layout.html` and `frontend/templates/login.html`, and we will test the live `/login` page together in the browser!

---

### Student (2026-11-11 15:48:54 UTC)

Done

---

### AI Assistant (2026-11-11 15:50:00 UTC)

I have verified your files and started a quick verification check on the `/login` route. I'll let you know as soon as the test finishes!

---

### AI Assistant (2026-11-11 15:51:45 UTC)

### ✅ Step 3A Complete & Verified!

The runtime verification confirms:
1. `GET /login` returns **HTTP 200** with the Bootstrap 5 base frame and navigation bar.
2. Submitting the form with `roman` / `[REDACTED]` returns **HTTP 303 (See Other)** redirecting to `/` and sets the tamper-proof `mirror_haven_session` cookie.

Both `AI_Chat_Log.md` and Obsidian `07 Checkpoint Roadmap and Current Progress.md` have been updated.

---

### 🚀 Next Up: Step 3B — `frontend/templates/index.html` (Control Dashboard)

The Control Dashboard (`index.html`) is the nerve center of Mirror Haven. It extends `layout.html` and organizes the UI into four distinct panels:

```mermaid
flowchart TD
    Layout["layout.html (Bootstrap 5 Frame)"] --> Index["index.html (Control Dashboard)"]
    Index --> Panel1["1. Live Status Badges (Cloud Hub + Pi 3B+ Online/Offline)"]
    Index --> Panel2["2. Actuator Controls (Vanity LED Auto/On/Off, Rocker Switch, Alarm Buzzer)"]
    Index --> Panel3["3. Routine Analytics Cards (Motion Events, Active Time, Alarm Latency)"]
    Index --> Panel4["4. Live Telemetry Readings Table (Recent 20 Sensor Events)"]
```

#### 🧠 Mental Model: The Cockpit Instrument Panel
- **Status Badges**: Traffic lights telling you if AWS is up and if `romanpi.local` is currently connected to Mosquitto.
- **Actuator Switches**: Remote buttons to turn on the mirror vanity light, toggle the physical rocker switch (dual servos), or test the wake-up buzzer.
- **Analytics Cards**: Real-time smart mirror statistics (session duration, wake-up alarm response time) extracted from our MLO3 stream processor.
- **Telemetry Table**: A flight recorder log showing the last 20 readings persisted in SQLite.

---

### 🔍 Spot-the-Seam Challenge

In `main.py`, `dashboard_page` renders `index.html` with this context:

```python
return templates.TemplateResponse(
    request,
    "index.html",
    {
        "title": "Control Dashboard",
        "user": user,
        "data": data,
        "readings": readings,
        "analytics": analytics,
    },
)
```

And in `frontend/static/js/main.js` (which we'll write in Step 3D), JavaScript runs a 1-second heartbeat loop fetching `/keep_alive`:

```javascript
fetch('/keep_alive')
  .then(res => res.json())
  .then(data => {
      // Updates DOM elements with IDs like:
      // document.getElementById('pir-status')
      // document.getElementById('led-status')
  });
```

❓ **Question**:
Why is it beneficial for Jinja2 to render the initial values (e.g. `{{ data['pir'] }}` and `{{ data['led'] }}`) into the HTML **first**, rather than having the page load completely blank and waiting for JavaScript to fetch `/keep_alive`?

Whenever you're ready, let me know your thoughts and we'll craft `frontend/templates/index.html`!

---

### Student (2026-11-11 16:09:05 UTC)

add in readme how to run this project

---

### AI Assistant (2026-11-11 16:09:39 UTC)

I have added a complete, step-by-step **"🚀 Running the Project"** guide to `README.md`.

### 📋 What Was Added:
1. **Prerequisites**: Clear instructions for Python 3.13+/3.14 and installing `uv` on Windows PowerShell and Linux/macOS.
2. **Environment Setup**: Copying `.env.example` to `.env` with default testing credentials (`roman` / `[REDACTED]`).
3. **Local Development**:
   - `uv sync` to install dependencies.
   - `uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000` to run the web server.
   - Direct links to `/login`, `/`, `/mirror`, and Swagger `/docs`.
   - Clear note explaining the graceful HTTP-only fallback if Mosquitto is offline.
4. **Full Cloud Stack (Docker Compose)**: Commands for `docker compose up -d --build`, viewing logs, and shutting down.
5. **Edge Client**: Commands for launching the Raspberry Pi daemon (`uv run python -m hardware.pi_client`) and Windows mock factory note.

Whenever you're ready, we can return to **Step 3B** (`frontend/templates/index.html`)!

---

### Student (2026-11-11 16:11:39 UTC)

for now the readme is just to run it locally for me

---

### AI Assistant (2026-11-11 16:11:59 UTC)

I have updated `README.md` to focus strictly on running the project locally on your machine:

1. **Local `.env` Check**: Copy `.env.example` using PowerShell `Copy-Item`.
2. **Start Server**:
   ```powershell
   uv sync
   uv run uvicorn main:app --reload --port 8000
   ```
3. **Open in Browser**: Direct links to `/login` (with credentials `roman` / `[REDACTED]`), `/` (Dashboard), `/mirror` (Kiosk), and `/docs`.
4. Kept Docker and Pi edge commands out of the way until we reach Steps 4 & 5.

---

### Student (2026-11-11 16:13:09 UTC)

run it for me

---

### AI Assistant (2026-11-11 16:13:43 UTC)

Your FastAPI server is now **live and running with hot-reload** in the background! 🚀

### 🌐 Open in Your Browser:
- **Sign In Page**: [http://127.0.0.1:8000/login](http://127.0.0.1:8000/login)
- **Interactive API Docs (Swagger)**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 🔑 Test Sign In:
- **Username**: `roman`
- **Password**: `[REDACTED]`

*(Note: We updated the command in `README.md` to `uv run python -m uvicorn main:app --reload --port 8000` to avoid Windows script trampoline path issues with OneDrive spaces).*

Go ahead and test opening [http://127.0.0.1:8000/login](http://127.0.0.1:8000/login) in your browser!

---

### Student (2026-11-11 16:16:40 UTC)

is login supposed to be in /docs?

---

### AI Assistant (2026-11-11 16:16:40 UTC)

**No, it is hidden by design!**

In `main.py`, both `/login` routes have:

```python
@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
@app.post("/login", response_class=HTMLResponse, include_in_schema=False)
```

---

### 🧠 Mental Model: The Front Door vs. The API Menu

Think of your application as having two distinct entrances:
1. **The Front Door (Human Web Pages)**:
   - Routes like `/login`, `/logout`, `/`, and `/mirror`.
   - They return rendered **HTML web pages** for a person in a web browser.
2. **The Kitchen Order Counter (REST API / Swagger `/docs`)**:
   - Routes like `/api/users`, `/api/readings`, `/api/analytics`, and `/keep_alive`.
   - They return structured **JSON data** for mobile apps, IoT daemons, or client scripts.

---

### Why we use `include_in_schema=False`
Swagger `/docs` automatically scans your FastAPI app to generate an interactive API catalog for developers. 

If we didn't add `include_in_schema=False`:
- Swagger would try to document HTML template responses and form redirects alongside your JSON API.
- Setting `include_in_schema=False` keeps `/docs` clean and focused exclusively on your **programmable REST API** endpoints, which matches John Loane's reference architecture.

If you ever want an HTML route to show up in `/docs`, you simply remove `include_in_schema=False`!

---

### Student (2026-11-11 16:18:47 UTC)

why does /docs work now when it didnt before i added login page

---

### AI Assistant (2026-11-11 16:18:47 UTC)

There are **two main reasons** why `/docs` works cleanly now:

---

### 1. The Server Was Actually Launched
Before Step 3A, we were verifying our Python code directly using one-off script checks. The long-running **Uvicorn server process** was not actually listening on port `8000` until we started it with:
```powershell
uv run python -m uvicorn main:app --reload --port 8000
```
Before this, visiting `http://127.0.0.1:8000` would just give a browser error: *"This site can’t be reached (Connection refused)"*.

---

### 2. The Missing Template Crash (`TemplateNotFound`)
In `main.py`, any unauthenticated request to `/` redirects straight to `/login`:

```python
if not username:
    return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
```

Before you created `frontend/templates/login.html`:
- If you navigated to `http://127.0.0.1:8000/`, FastAPI tried to render `login.html`.
- Because the file did not exist on your computer yet, Jinja2 crashed with an internal **`TemplateNotFound: login.html`** 500 server error!
- Now that `layout.html` and `login.html` are created, the web server can render the page smoothly.

---

### 3. Bonus: Cookie-Protected Endpoints in Swagger
Inside `/docs`, endpoints like `/api/readings` and `/keep_alive` have:
```python
_current_user: CurrentUser  # requires authenticated session
```
Before you had a login page, you couldn't log in from your browser to obtain the `mirror_haven_session` cookie, so clicking **"Try it out"** inside `/docs` would return `401 Unauthorized`. Now that you can sign in at `/login`, your browser sends the cookie along, allowing `/docs` to test those protected routes!

---

### Student (2026-11-11 20:34:41 UTC)

Whats next step

---

### AI Assistant (2026-11-11 20:35:14 UTC)

The next step is **Step 3B — Building the Control Dashboard (`frontend/templates/index.html`)**!

Right now, when you log in at `/login`, FastAPI redirects you to `/` (`dashboard_page`), which tries to render `index.html`. Creating `index.html` will bring your main dashboard to life.

---

### 🧠 Mental Model: Server Snapshot + Live Heartbeat IDs

Think of `index.html` like a **digital scoreboard at a stadium**:
1. **Instant Server Snapshot (Jinja2)**: The moment you open `/`, Jinja2 prints the current scores (`data.pir`, `data.led`, `analytics`, and the last 20 `readings`) directly into the HTML so there is zero blank-screen flicker.
2. **Live Wiring Hooks (`id="..."`)**: Every badge and metric has a specific HTML `id` (`id="pi-status"`, `id="pir-status"`, `id="led-status"`, `id="analytics-motion"`). In Step 3D, our 1-second JavaScript `/keep_alive` heartbeat will grab those exact IDs to flip badge colors in real time without refreshing the page.

---

### 🔍 Predict-Run-Observe Challenge

Look at how our Jinja2 loop renders the SQLite `readings` table inside `index.html`:

```html
{% for reading in readings %}
  <tr>
    <td><code>#{{ reading.id }}</code></td>
    <td><span class="badge bg-dark text-uppercase">{{ reading.sensor }}</span></td>
    <td>{{ reading.content }}</td>
    <td class="text-muted small">{{ reading.date_timestamp.strftime('%Y-%m-%d %H:%M:%S') }}</td>
  </tr>
{% else %}
  <tr>
    <td colspan="4" class="text-center text-muted py-4">
      No telemetry readings recorded yet.
    </td>
  </tr>
{% endfor %}
```

❓ **Predict**:
In Python, `for ... else:` runs the `else` block when a loop finishes normally without hitting a `break`.
In **Jinja2**, when does the `{% else %}` block inside a `{% for reading in readings %}` loop execute?

---

### 🛠️ Code to Write: `frontend/templates/index.html`

Create `frontend/templates/index.html` and add the Control Dashboard template:

```html
{% extends "layout.html" %}

{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
  <div>
    <h2 class="fw-bold mb-0">🎛️ Mirror Haven Control Dashboard</h2>
    <p class="text-muted mb-0">Live edge telemetry, actuator controls, and routine stream analytics</p>
  </div>
  <div>
    <a href="{{ url_for('mirror_kiosk_page') }}" class="btn btn-dark">
      🪞 Open Mirror Kiosk View
    </a>
  </div>
</div>

<!-- 1. System & Sensor Live Status Badges -->
<div class="row g-3 mb-4">
  <div class="col-6 col-md-4 col-lg-2">
    <div class="card shadow-sm border-0 h-100 text-center">
      <div class="card-body py-3">
        <div class="text-muted small fw-semibold mb-1">Cloud Hub</div>
        <span id="hub-status" class="badge bg-success fs-6">Online</span>
      </div>
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="card shadow-sm border-0 h-100 text-center">
      <div class="card-body py-3">
        <div class="text-muted small fw-semibold mb-1">Pi 3B+ Edge</div>
        {% if data.pi_online %}
          <span id="pi-status" class="badge bg-success fs-6">Online</span>
        {% else %}
          <span id="pi-status" class="badge bg-secondary fs-6">Offline</span>
        {% endif %}
      </div>
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="card shadow-sm border-0 h-100 text-center">
      <div class="card-body py-3">
        <div class="text-muted small fw-semibold mb-1">PIR Presence</div>
        {% if data.pir %}
          <span id="pir-status" class="badge bg-warning text-dark fs-6">Motion Detected</span>
        {% else %}
          <span id="pir-status" class="badge bg-secondary fs-6">Clear</span>
        {% endif %}
      </div>
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="card shadow-sm border-0 h-100 text-center">
      <div class="card-body py-3">
        <div class="text-muted small fw-semibold mb-1">Vanity Light</div>
        {% if data.led %}
          <span id="led-status" class="badge bg-info text-dark fs-6">ON ({{ data.led_mode | upper }})</span>
        {% else %}
          <span id="led-status" class="badge bg-secondary fs-6">OFF ({{ data.led_mode | upper }})</span>
        {% endif %}
      </div>
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="card shadow-sm border-0 h-100 text-center">
      <div class="card-body py-3">
        <div class="text-muted small fw-semibold mb-1">Rocker Switch</div>
        {% if data.switch %}
          <span id="switch-status" class="badge bg-primary fs-6">ON</span>
        {% else %}
          <span id="switch-status" class="badge bg-secondary fs-6">OFF</span>
        {% endif %}
      </div>
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="card shadow-sm border-0 h-100 text-center">
      <div class="card-body py-3">
        <div class="text-muted small fw-semibold mb-1">Wake-Up Buzzer</div>
        {% if data.buzzer %}
          <span id="buzzer-status" class="badge bg-danger fs-6">ALARMING</span>
        {% else %}
          <span id="buzzer-status" class="badge bg-secondary fs-6">Silent</span>
        {% endif %}
      </div>
    </div>
  </div>
</div>

<!-- 2. Remote Actuator Controls -->
<div class="row g-4 mb-4">
  <div class="col-md-4">
    <div class="card shadow-sm border-0 h-100">
      <div class="card-header bg-dark text-white fw-semibold">
        💡 Vanity Ring Light (BCM 25)
      </div>
      <div class="card-body d-flex flex-column justify-content-between">
        <p class="text-muted small mb-3">
          In <strong>AUTO</strong> mode, PIR motion illuminates the mirror for 30s. Manual override locks the state.
        </p>
        <div class="btn-group w-100" role="group">
          <button type="button" class="btn btn-outline-primary" onclick="sendCommand('led', 'auto')">Auto</button>
          <button type="button" class="btn btn-outline-success" onclick="sendCommand('led', 'on')">Force ON</button>
          <button type="button" class="btn btn-outline-secondary" onclick="sendCommand('led', 'off')">Force OFF</button>
        </div>
      </div>
    </div>
  </div>

  <div class="col-md-4">
    <div class="card shadow-sm border-0 h-100">
      <div class="card-header bg-dark text-white fw-semibold">
        ⚙️ Dual-Servo Rocker Switch (BCM 12 &amp; 13)
      </div>
      <div class="card-body d-flex flex-column justify-content-between">
        <p class="text-muted small mb-3">
          Actuates Servo 1 (ON press) or Servo 2 (OFF press) with automatic retract-and-detach PWM protection.
        </p>
        <div class="btn-group w-100" role="group">
          <button type="button" class="btn btn-outline-primary" onclick="sendCommand('switch', 'on')">Press ON</button>
          <button type="button" class="btn btn-outline-secondary" onclick="sendCommand('switch', 'off')">Press OFF</button>
        </div>
      </div>
    </div>
  </div>

  <div class="col-md-4">
    <div class="card shadow-sm border-0 h-100">
      <div class="card-header bg-dark text-white fw-semibold">
        🔔 Active-Low Wake-Up Buzzer (BCM 24)
      </div>
      <div class="card-body d-flex flex-column justify-content-between">
        <p class="text-muted small mb-3">
          Trigger a wake-up alarm test or silence an active alarm. Stepping in front of the mirror also silences it.
        </p>
        <div class="btn-group w-100" role="group">
          <button type="button" class="btn btn-outline-danger" onclick="sendCommand('buzzer', 'alarm')">Trigger Alarm</button>
          <button type="button" class="btn btn-outline-secondary" onclick="sendCommand('buzzer', 'off')">Silence</button>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- 3. Real-Time Routine Stream Analytics (MLO3) -->
<div class="card shadow-sm border-0 mb-4">
  <div class="card-header bg-dark text-white fw-semibold">
    📊 Real-Time Routine Stream Analytics (MLO3)
  </div>
  <div class="card-body">
    <div class="row text-center g-3">
      <div class="col-md-3">
        <div class="p-3 bg-light rounded">
          <div class="text-muted small">Total Motion Events</div>
          <div id="analytics-motion" class="fs-3 fw-bold text-dark">{{ analytics.total_motion_events }}</div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="p-3 bg-light rounded">
          <div class="text-muted small">Active Mirror Session Time</div>
          <div id="analytics-session" class="fs-3 fw-bold text-primary">{{ analytics.active_session_seconds }}s</div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="p-3 bg-light rounded">
          <div class="text-muted small">Wake-Up Response Latency</div>
          <div id="analytics-latency" class="fs-3 fw-bold text-success">
            {% if analytics.last_alarm_latency_seconds is not none %}
              {{ analytics.last_alarm_latency_seconds }}s
            {% else %}
              N/A
            {% endif %}
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="p-3 bg-light rounded">
          <div class="text-muted small">Last Presence Detected</div>
          <div id="analytics-last-seen" class="fs-6 fw-semibold text-secondary mt-2">
            {% if analytics.last_seen_timestamp %}
              {{ analytics.last_seen_timestamp.strftime('%Y-%m-%d %H:%M:%S UTC') if analytics.last_seen_timestamp.strftime is defined else analytics.last_seen_timestamp }}
            {% else %}
              No activity yet
            {% endif %}
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- 4. Recent Telemetry Readings Table -->
<div class="card shadow-sm border-0">
  <div class="card-header bg-dark text-white fw-semibold d-flex justify-content-between align-items-center">
    <span>📜 Recent Telemetry Readings (SQLite Log)</span>
    <span class="badge bg-secondary">Latest 20</span>
  </div>
  <div class="card-body p-0">
    <div class="table-responsive">
      <table class="table table-hover table-striped mb-0 align-middle">
        <thead class="table-light">
          <tr>
            <th>ID</th>
            <th>Sensor / Actuator</th>
            <th>Value</th>
            <th>Timestamp (UTC)</th>
          </tr>
        </thead>
        <tbody>
          {% for reading in readings %}
            <tr>
              <td><code>#{{ reading.id }}</code></td>
              <td><span class="badge bg-dark text-uppercase">{{ reading.sensor }}</span></td>
              <td>{{ reading.content }}</td>
              <td class="text-muted small">{{ reading.date_timestamp.strftime('%Y-%m-%d %H:%M:%S') }}</td>
            </tr>
          {% else %}
            <tr>
              <td colspan="4" class="text-center text-muted py-4">
                No telemetry readings recorded yet. Trigger an actuator above to log your first event!
              </td>
            </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>
{% endblock content %}

{% block scripts %}
<script src="{{ url_for('static', path='js/main.js') }}"></script>
{% endblock scripts %}
```

Save `frontend/templates/index.html`, let me know your answer to the `{% for ... %}{% else %}` question, and tell me when you're ready to verify it!

---

### AI Assistant (2026-11-11 20:36:16 UTC)

The Obsidian checkpoint note (`07 Checkpoint Roadmap and Current Progress.md`) is also synced with the active pending code for **Step 3B**.

Let me know your prediction on how Jinja2's `{% for ... %}{% else %}` works and once you've saved `frontend/templates/index.html`!

---

### Student (2026-11-11 20:39:03 UTC)

When there is no readings?

---

### AI Assistant (2026-11-11 20:39:42 UTC)

Spot on! In Jinja2, `{% for item in list %}{% else %}` runs the `{% else %}` block **only when the list is empty** (`readings == []`), saving you from wrapping the loop in a separate `{% if readings %}` check.

I see you've also created and saved `frontend/templates/index.html` — I've just launched a quick verification check on `/` and will report back in a moment as soon as it finishes!

---

### AI Assistant (2026-11-11 20:40:23 UTC)

### ✅ Step 3B Complete & Verified!

The runtime verification confirmed:
- `GET /` (authenticated) returns **HTTP 200**
- Renders the **Mirror Haven Control Dashboard** heading, live status badges, actuator controls, MLO3 routine analytics cards, and the SQLite telemetry table!

---

### 🚀 Next Up: Step 3C — Smart Mirror Kiosk (`mirror.html`) & Error Page (`error.html`)

In Step 3C we create the remaining two Jinja2 templates:
1. **`frontend/templates/mirror.html`** — The dedicated **Smart Mirror Kiosk** view (`GET /mirror`).
2. **`frontend/templates/error.html`** — John Loane's friendly HTML exception card for 404/422/500 browser errors.

---

### 🧠 Mental Model: Two-Way Mirror Glass (`#000000` vs `#FFFFFF`)

A physical smart mirror places a monitor behind a sheet of **two-way acrylic/glass**:
- Any pixel that is **pure black (`#000000`)** emits zero light, acting like a normal reflective mirror.
- Any pixel that is **bright white (`#FFFFFF`)** shines through the glass so appears to float in mid-air over your reflection.

Notice that `mirror.html` is **standalone** (it does **not** use `{% extends "layout.html" %}`) because a bright top navigation bar and footer would ruin the illusion on the physical mirror!

---

### 🔍 Spot-the-Detail Challenge

Look at how the Wake-Up Alarm banner is rendered in `mirror.html`:

```html
<div id="mirror-alarm-banner" class="{% if not data.buzzer %}d-none{% endif %} mb-4">
  <span class="badge bg-danger fs-2 px-4 py-3">🔔 WAKE-UP ALARM ACTIVE — STEP TO MIRROR</span>
</div>
```

❓ **Predict**:
What does Bootstrap's `d-none` CSS class do when `data.buzzer` is `0`, and why do we still render the `<div id="mirror-alarm-banner">` into the DOM instead of wrapping the entire `<div>` inside `{% if data.buzzer %}`?

---

### 🛠️ Code to Write (Step 3C)

#### 1. Create `frontend/templates/mirror.html`:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Mirror Haven — {{ title }}</title>
    <link
      href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
      rel="stylesheet"
      integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH"
      crossorigin="anonymous">
    <link rel="stylesheet" type="text/css" href="{{ url_for('static', path='css/main.css') }}">
  </head>
  <body class="mirror-kiosk d-flex flex-column justify-content-between min-vh-100 p-4">
    <!-- Top Row: Clock & Connectivity -->
    <div class="d-flex justify-content-between align-items-start">
      <div>
        <div id="mirror-clock" class="display-1 fw-light">--:--</div>
        <div id="mirror-date" class="fs-4 text-secondary">Loading date...</div>
      </div>
      <div class="text-end">
        <div class="mb-2">
          <span class="text-secondary small me-2">PI 3B+ EDGE</span>
          {% if data.pi_online %}
            <span id="pi-status" class="badge bg-light text-dark">ONLINE</span>
          {% else %}
            <span id="pi-status" class="badge border border-secondary text-secondary">OFFLINE</span>
          {% endif %}
        </div>
        <div class="mb-2">
          <span class="text-secondary small me-2">PRESENCE</span>
          {% if data.pir %}
            <span id="pir-status" class="badge bg-light text-dark">ACTIVE</span>
          {% else %}
            <span id="pir-status" class="badge border border-secondary text-secondary">STANDBY</span>
          {% endif %}
        </div>
        <div>
          <span class="text-secondary small me-2">VANITY LED</span>
          {% if data.led %}
            <span id="led-status" class="badge bg-light text-dark">ON ({{ data.led_mode | upper }})</span>
          {% else %}
            <span id="led-status" class="badge border border-secondary text-secondary">OFF ({{ data.led_mode | upper }})</span>
          {% endif %}
        </div>
      </div>
    </div>

    <!-- Center Row: Greeting & Wake-Up Alarm Banner -->
    <div class="text-center my-auto">
      <div id="mirror-alarm-banner" class="{% if not data.buzzer %}d-none{% endif %} mb-4">
        <span class="badge bg-danger fs-2 px-4 py-3">🔔 WAKE-UP ALARM ACTIVE — STEP TO MIRROR</span>
      </div>
      <h1 id="mirror-greeting" class="display-4 fw-light">
        {% if data.pir %}
          Welcome back, {{ user.username | capitalize }}
        {% else %}
          Mirror Haven Standby
        {% endif %}
      </h1>
      <p class="text-secondary fs-5">Smart Vanity &amp; Daily Routine Assistant</p>
    </div>

    <!-- Bottom Row: Routine Stream Metrics & Exit Link -->
    <div class="d-flex justify-content-between align-items-end border-top border-dark pt-3">
      <div class="d-flex gap-5">
        <div>
          <div class="text-secondary small text-uppercase">Session Time</div>
          <div id="analytics-session" class="fs-3 fw-light">{{ analytics.active_session_seconds }}s</div>
        </div>
        <div>
          <div class="text-secondary small text-uppercase">Motion Events</div>
          <div id="analytics-motion" class="fs-3 fw-light">{{ analytics.total_motion_events }}</div>
        </div>
        <div>
          <div class="text-secondary small text-uppercase">Wake-Up Latency</div>
          <div id="analytics-latency" class="fs-3 fw-light">
            {% if analytics.last_alarm_latency_seconds is not none %}
              {{ analytics.last_alarm_latency_seconds }}s
            {% else %}
              --
            {% endif %}
          </div>
        </div>
      </div>
      <div>
        <a href="{{ url_for('dashboard_page') }}" class="btn btn-outline-secondary btn-sm">
          Exit Kiosk
        </a>
      </div>
    </div>

    <script src="{{ url_for('static', path='js/main.js') }}"></script>
  </body>
</html>
```

---

#### 2. Create `frontend/templates/error.html`:

```html
{% extends "layout.html" %}

{% block content %}
<div class="row justify-content-center mt-5">
  <div class="col-md-6 text-center">
    <div class="card shadow-sm border-0 p-4">
      <div class="card-body">
        <h1 class="display-3 fw-bold text-danger mb-2">{{ status_code }}</h1>
        <h4 class="fw-semibold mb-3">Oops! Something went wrong</h4>
        <p class="text-muted mb-4">{{ message }}</p>
        <a href="{{ url_for('dashboard_page') }}" class="btn btn-dark px-4">
          Return to Dashboard
        </a>
      </div>
    </div>
  </div>
</div>
{% endblock content %}
```

Let me know your prediction on `d-none` and tell me once both `mirror.html` and `error.html` are saved!

---

### AI Assistant (2026-11-11 20:42:29 UTC)

The Obsidian checkpoint note (`07 Checkpoint Roadmap and Current Progress.md`) is now updated to mark **Step 3B** complete and queue the **Step 3C** snippets.

Let me know your prediction on the `d-none` question and once you've saved `mirror.html` and `error.html`!

---

### Student (2026-11-11 20:47:56 UTC)

Firstly mirror background should be black and text should be white, also i want css seperatly in css folder and i dont really like current css its too plain use a different template, dont use emojis use svgs instead it will look cleaner

---

### AI Assistant (2026-11-11 20:48:20 UTC)

Good catch! Here is why `/mirror` had a white background just now:
`mirror.html` was linking to `frontend/static/css/main.css` for the `.mirror-kiosk` class, which we hadn't created yet!

Let's fix that properly right now by:
1. **Separating the CSS cleanly into `frontend/static/css/`**:
   - **`frontend/static/css/main.css`**: A sleek, modern **Dark Slate & Cyan IoT Hub theme** (`#0b0f19` background, frosted glass cards `#111827`, crisp borders, glowing status indicators) instead of plain default Bootstrap white/grey cards.
   - **`frontend/static/css/mirror.css`**: A dedicated **Smart Mirror Kiosk stylesheet** enforcing a pure `#000000` OLED black background and crisp `#FFFFFF` high-contrast typography.
2. **Replacing every emoji with clean, razor-sharp inline SVG icons** across all templates (`layout.html`, `login.html`, `index.html`, `mirror.html`, and `error.html`).

---

### 🧠 Mental Model: External Stylesheets & `currentColor` SVGs

Inline `<svg>` tags with `stroke="currentColor"` act like **chameleons**: instead of fixed colors or blurry OS emojis, the vector icon automatically inherits the exact text color and hover state of the button, badge, or heading it sits inside.

---

### 🛠️ Part 1: Create the Two Dedicated CSS Files in `frontend/static/css/`

#### 1. Create `frontend/static/css/main.css` (Modern Dark Slate IoT Theme)

```css
:root {
  --bg-body: #0b0f19;
  --bg-surface: #111827;
  --bg-elevated: #1e293b;
  --border-subtle: rgba(255, 255, 255, 0.08);
  --text-main: #f8fafc;
  --text-muted: #94a3b8;
  --accent-cyan: #38bdf8;
  --accent-indigo: #6366f1;
}

body.hub-body {
  background-color: var(--bg-body);
  background-image: radial-gradient(circle at 50% 0%, rgba(56, 189, 248, 0.08), transparent 60%);
  color: var(--text-main);
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}

.hub-navbar {
  background-color: rgba(17, 24, 39, 0.88);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border-subtle);
}

.hub-card {
  background-color: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 0.85rem;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.45);
  color: var(--text-main);
  transition: transform 0.15s ease, border-color 0.15s ease;
}

.hub-card:hover {
  border-color: rgba(56, 189, 248, 0.25);
}

.hub-card-header {
  background-color: rgba(30, 41, 59, 0.55);
  border-bottom: 1px solid var(--border-subtle);
  padding: 0.9rem 1.25rem;
  font-weight: 600;
  color: var(--text-main);
  border-top-left-radius: 0.85rem;
  border-top-right-radius: 0.85rem;
}

.metric-tile {
  background-color: var(--bg-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: 0.75rem;
  padding: 1.1rem;
}

.hub-label {
  color: var(--text-muted);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.hub-input {
  background-color: var(--bg-elevated);
  border: 1px solid rgba(255, 255, 255, 0.14);
  color: var(--text-main);
}

.hub-input:focus {
  background-color: var(--bg-elevated);
  border-color: var(--accent-cyan);
  color: var(--text-main);
  box-shadow: 0 0 0 0.2rem rgba(56, 189, 248, 0.2);
}

.hub-input::placeholder {
  color: #64748b;
}

.hub-table {
  --bs-table-bg: transparent;
  --bs-table-color: var(--text-main);
  --bs-table-border-color: var(--border-subtle);
  --bs-table-striped-bg: rgba(255, 255, 255, 0.02);
  --bs-table-striped-color: var(--text-main);
  --bs-table-hover-bg: rgba(56, 189, 248, 0.06);
  --bs-table-hover-color: var(--text-main);
}

.hub-footer {
  background-color: var(--bg-surface);
  border-top: 1px solid var(--border-subtle);
  color: var(--text-muted);
}

.icon-svg {
  width: 1.15rem;
  height: 1.15rem;
  vertical-align: -0.18em;
  stroke-width: 2;
}

.icon-svg-lg {
  width: 1.4rem;
  height: 1.4rem;
  vertical-align: -0.22em;
  stroke-width: 2;
}
```

---

#### 2. Create `frontend/static/css/mirror.css` (Pure `#000000` Black & `#FFFFFF` White Kiosk CSS)

```css
/* Dedicated Two-Way Smart Mirror Stylesheet */
html,
body.mirror-kiosk {
  background-color: #000000 !important;
  color: #ffffff !important;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  min-height: 100vh;
  margin: 0;
  overflow-x: hidden;
  user-select: none;
}

.mirror-clock {
  font-size: 5.5rem;
  font-weight: 200;
  letter-spacing: -0.03em;
  line-height: 1;
  color: #ffffff;
}

.mirror-date {
  font-size: 1.35rem;
  font-weight: 300;
  color: #a1a1aa;
  letter-spacing: 0.03em;
}

.mirror-greeting {
  font-size: 3.25rem;
  font-weight: 200;
  letter-spacing: 0.02em;
  color: #ffffff;
}

.mirror-subtitle {
  font-size: 1.1rem;
  font-weight: 300;
  color: #71717a;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.mirror-label {
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #71717a;
}

.mirror-pill-active {
  background-color: #ffffff !important;
  color: #000000 !important;
  font-weight: 700;
  letter-spacing: 0.06em;
  padding: 0.35em 0.75em;
  border-radius: 999px;
}

.mirror-pill-standby {
  background-color: #000000 !important;
  color: #71717a !important;
  border: 1px solid #3f3f46 !important;
  font-weight: 500;
  letter-spacing: 0.06em;
  padding: 0.35em 0.75em;
  border-radius: 999px;
}

.mirror-alarm-banner {
  background-color: #000000;
  color: #ffffff;
  border: 2px solid #ffffff;
  border-radius: 0.75rem;
  padding: 1rem 2rem;
  display: inline-flex;
  align-items: center;
  gap: 0.75rem;
  font-size: 1.5rem;
  font-weight: 600;
  letter-spacing: 0.05em;
  animation: mirror-pulse 1.2s infinite ease-in-out;
}

@keyframes mirror-pulse {
  0%, 100% {
    opacity: 1;
    box-shadow: 0 0 25px rgba(255, 255, 255, 0.35);
  }
  50% {
    opacity: 0.45;
    box-shadow: 0 0 4px rgba(255, 255, 255, 0.05);
  }
}

.mirror-divider {
  border-top: 1px solid #27272a;
}

.mirror-metric-value {
  font-size: 2rem;
  font-weight: 200;
  color: #ffffff;
}

.mirror-exit-btn {
  color: #52525b;
  border: 1px solid #27272a;
  background: transparent;
  font-size: 0.8rem;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  transition: all 0.2s ease;
}

.mirror-exit-btn:hover {
  color: #ffffff;
  border-color: #ffffff;
  background: transparent;
}
```

---

### 🛠️ Part 2: Update the Templates with Clean SVGs (Zero Emojis)

#### 1. Update `frontend/templates/mirror.html` (Links `css/mirror.css` + SVG icons)

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Mirror Haven — {{ title }}</title>
    <link
      href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
      rel="stylesheet"
      integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH"
      crossorigin="anonymous">
    <link rel="stylesheet" type="text/css" href="{{ url_for('static', path='css/mirror.css') }}">
  </head>
  <body class="mirror-kiosk d-flex flex-column justify-content-between min-vh-100 p-4 p-md-5">
    <!-- Top Row: Clock & Telemetry Status -->
    <div class="d-flex justify-content-between align-items-start">
      <div>
        <div id="mirror-clock" class="mirror-clock">--:--</div>
        <div id="mirror-date" class="mirror-date mt-1">Loading date...</div>
      </div>

      <div class="text-end d-flex flex-column gap-2">
        <div class="d-flex align-items-center justify-content-end gap-2">
          <span class="mirror-label">PI 3B+ EDGE</span>
          {% if data.pi_online %}
            <span id="pi-status" class="badge mirror-pill-active">ONLINE</span>
          {% else %}
            <span id="pi-status" class="badge mirror-pill-standby">OFFLINE</span>
          {% endif %}
        </div>
        <div class="d-flex align-items-center justify-content-end gap-2">
          <span class="mirror-label">PRESENCE</span>
          {% if data.pir %}
            <span id="pir-status" class="badge mirror-pill-active">ACTIVE</span>
          {% else %}
            <span id="pir-status" class="badge mirror-pill-standby">STANDBY</span>
          {% endif %}
        </div>
        <div class="d-flex align-items-center justify-content-end gap-2">
          <span class="mirror-label">VANITY LED</span>
          {% if data.led %}
            <span id="led-status" class="badge mirror-pill-active">ON ({{ data.led_mode | upper }})</span>
          {% else %}
            <span id="led-status" class="badge mirror-pill-standby">OFF ({{ data.led_mode | upper }})</span>
          {% endif %}
        </div>
      </div>
    </div>

    <!-- Center Row: Greeting & Wake-Up Alarm Banner -->
    <div class="text-center my-auto py-5">
      <div id="mirror-alarm-banner" class="{% if not data.buzzer %}d-none{% endif %} mb-4">
        <div class="mirror-alarm-banner">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>
            <path d="M13.73 21a2 2 0 0 1-3.46 0"></path>
          </svg>
          <span>WAKE-UP ALARM ACTIVE — STEP TO MIRROR</span>
        </div>
      </div>
      <h1 id="mirror-greeting" class="mirror-greeting mb-2">
        {% if data.pir %}
          Welcome back, {{ user.username | capitalize }}
        {% else %}
          Mirror Haven Standby
        {% endif %}
      </h1>
      <p class="mirror-subtitle mb-0">Smart Vanity &amp; Daily Routine Assistant</p>
    </div>

    <!-- Bottom Row: Routine Stream Metrics & Exit Link -->
    <div class="d-flex justify-content-between align-items-end mirror-divider pt-4">
      <div class="d-flex gap-5">
        <div>
          <div class="mirror-label mb-1">Session Time</div>
          <div id="analytics-session" class="mirror-metric-value">{{ analytics.active_session_seconds }}s</div>
        </div>
        <div>
          <div class="mirror-label mb-1">Motion Events</div>
          <div id="analytics-motion" class="mirror-metric-value">{{ analytics.total_motion_events }}</div>
        </div>
        <div>
          <div class="mirror-label mb-1">Wake-Up Latency</div>
          <div id="analytics-latency" class="mirror-metric-value">
            {% if analytics.last_alarm_latency_seconds is not none %}
              {{ analytics.last_alarm_latency_seconds }}s
            {% else %}
              --
            {% endif %}
          </div>
        </div>
      </div>
      <div>
        <a href="{{ url_for('dashboard_page') }}" class="btn mirror-exit-btn px-3 py-2">
          Exit Kiosk
        </a>
      </div>
    </div>

    <script src="{{ url_for('static', path='js/main.js') }}"></script>
  </body>
</html>
```

---

#### 2. Update `frontend/templates/layout.html` (Dark Slate Theme + SVG Brand Icon)

```html
<!doctype html>
<html lang="en" data-bs-theme="dark">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {% if title %}
      <title>Mirror Haven — {{ title }}</title>
    {% else %}
      <title>Mirror Haven IoT Hub</title>
    {% endif %}
    <link
      href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
      rel="stylesheet"
      integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH"
      crossorigin="anonymous">
    <link rel="stylesheet" type="text/css" href="{{ url_for('static', path='css/main.css') }}">
  </head>
  <body class="hub-body d-flex flex-column min-vh-100">
    <header>
      <nav class="navbar navbar-expand-lg navbar-dark hub-navbar sticky-top">
        <div class="container">
          <a class="navbar-brand fw-bold d-flex align-items-center gap-2" href="{{ url_for('dashboard_page') }}">
            <svg class="icon-svg-lg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
              <rect x="5" y="2" width="14" height="20" rx="7"></rect>
              <line x1="9" y1="7" x2="11" y2="5"></line>
              <line x1="9" y1="11" x2="14" y2="6"></line>
            </svg>
            <span>Mirror Haven</span>
          </a>
          <button
            class="navbar-toggler"
            type="button"
            data-bs-toggle="collapse"
            data-bs-target="#navbarNav"
            aria-controls="navbarNav"
            aria-expanded="false"
            aria-label="Toggle navigation">
            <span class="navbar-toggler-icon"></span>
          </button>
          <div class="collapse navbar-collapse" id="navbarNav">
            <ul class="navbar-nav me-auto">
              {% if user %}
                <li class="nav-item">
                  <a class="nav-link" href="{{ url_for('dashboard_page') }}">Control Dashboard</a>
                </li>
                <li class="nav-item">
                  <a class="nav-link" href="{{ url_for('mirror_kiosk_page') }}">Smart Mirror Kiosk</a>
                </li>
              {% endif %}
            </ul>
            <div class="navbar-nav align-items-center gap-2">
              {% if user %}
                <span class="nav-item nav-link text-secondary small">
                  Signed in as <strong class="text-light">{{ user.username }}</strong>
                </span>
                <a class="btn btn-outline-light btn-sm px-3" href="{{ url_for('logout') }}">Logout</a>
              {% else %}
                <a class="btn btn-info btn-sm text-dark fw-semibold px-3" href="{{ url_for('login_page') }}">Sign In</a>
              {% endif %}
            </div>
          </div>
        </div>
      </nav>
    </header>

    <main role="main" class="container py-4 flex-grow-1">
      {% block content %}{% endblock %}
    </main>

    <footer class="hub-footer text-center py-3 mt-auto">
      <div class="container small">
        Mirror Haven Smart IoT Vanity &amp; Routine Hub &bull; DkIT Year 3 IoT Development
      </div>
    </footer>

    <script
      src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"
      integrity="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz"
      crossorigin="anonymous"></script>
    {% block scripts %}{% endblock %}
  </body>
</html>
```

---

#### 3. Update `frontend/templates/login.html` & `frontend/templates/error.html`

**`frontend/templates/login.html`**:
```html
{% extends "layout.html" %}

{% block content %}
<div class="row justify-content-center">
  <div class="col-12 col-sm-10 col-md-8 col-lg-5">
    <div class="hub-card mt-4">
      <div class="hub-card-header text-center py-3 d-flex align-items-center justify-content-center gap-2">
        <svg class="icon-svg-lg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
          <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
          <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
        </svg>
        <h4 class="mb-0 fw-bold">Mirror Haven Sign In</h4>
      </div>
      <div class="card-body p-4">
        {% if error %}
          <div class="alert alert-danger alert-dismissible fade show" role="alert">
            {{ error }}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
          </div>
        {% endif %}

        <form method="POST" action="{{ url_for('login_submit') }}">
          <div class="mb-3">
            <label for="username" class="form-label hub-label">Username</label>
            <input
              type="text"
              class="form-control hub-input"
              id="username"
              name="username"
              placeholder="Enter username"
              required
              autofocus>
          </div>
          <div class="mb-3">
            <label for="password" class="form-label hub-label">Password</label>
            <input
              type="password"
              class="form-control hub-input"
              id="password"
              name="password"
              placeholder="Enter password"
              required>
          </div>
          <div class="d-grid gap-2 mt-4">
            <button type="submit" class="btn btn-info text-dark fw-bold py-2">
              Sign In to Hub
            </button>
          </div>
        </form>
      </div>
      <div class="card-footer text-center py-3 text-secondary small border-top border-secondary border-opacity-25">
        Default Hub Admin: <code>roman</code> / <code>[REDACTED]</code>
      </div>
    </div>
  </div>
</div>
{% endblock content %}
```

**`frontend/templates/error.html`**:
```html
{% extends "layout.html" %}

{% block content %}
<div class="row justify-content-center mt-5">
  <div class="col-md-6 text-center">
    <div class="hub-card p-4">
      <div class="card-body">
        <div class="mb-3 text-danger">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
          </svg>
        </div>
        <h1 class="display-4 fw-bold text-danger mb-2">{{ status_code }}</h1>
        <h4 class="fw-semibold mb-3">Request Error</h4>
        <p class="text-secondary mb-4">{{ message }}</p>
        <a href="{{ url_for('dashboard_page') }}" class="btn btn-info text-dark fw-semibold px-4">
          Return to Dashboard
        </a>
      </div>
    </div>
  </div>
</div>
{% endblock content %}
```

---

#### 4. Update `frontend/templates/index.html` (Clean SVG Icons + Dark Slate Cards)

```html
{% extends "layout.html" %}

{% block content %}
<div class="d-flex flex-wrap justify-content-between align-items-center mb-4 gap-3">
  <div>
    <h2 class="fw-bold mb-1 d-flex align-items-center gap-2">
      <svg class="icon-svg-lg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
        <rect x="3" y="3" width="7" height="9" rx="1"></rect>
        <rect x="14" y="3" width="7" height="5" rx="1"></rect>
        <rect x="14" y="12" width="7" height="9" rx="1"></rect>
        <rect x="3" y="16" width="7" height="5" rx="1"></rect>
      </svg>
      <span>Mirror Haven Control Dashboard</span>
    </h2>
    <p class="text-secondary mb-0">Live edge telemetry, actuator controls, and routine stream analytics</p>
  </div>
  <div>
    <a href="{{ url_for('mirror_kiosk_page') }}" class="btn btn-outline-info d-inline-flex align-items-center gap-2">
      <svg class="icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
        <rect x="2" y="3" width="20" height="14" rx="2" ry="2"></rect>
        <line x1="8" y1="21" x2="16" y2="21"></line>
        <line x1="12" y1="17" x2="12" y2="21"></line>
      </svg>
      <span>Open Mirror Kiosk View</span>
    </a>
  </div>
</div>

<!-- 1. System & Sensor Live Status Badges -->
<div class="row g-3 mb-4">
  <div class="col-6 col-md-4 col-lg-2">
    <div class="hub-card h-100 text-center p-3">
      <div class="hub-label mb-2">Cloud Hub</div>
      <span id="hub-status" class="badge bg-success fs-6">Online</span>
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="hub-card h-100 text-center p-3">
      <div class="hub-label mb-2">Pi 3B+ Edge</div>
      {% if data.pi_online %}
        <span id="pi-status" class="badge bg-success fs-6">Online</span>
      {% else %}
        <span id="pi-status" class="badge bg-secondary fs-6">Offline</span>
      {% endif %}
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="hub-card h-100 text-center p-3">
      <div class="hub-label mb-2">PIR Presence</div>
      {% if data.pir %}
        <span id="pir-status" class="badge bg-warning text-dark fs-6">Motion Detected</span>
      {% else %}
        <span id="pir-status" class="badge bg-secondary fs-6">Clear</span>
      {% endif %}
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="hub-card h-100 text-center p-3">
      <div class="hub-label mb-2">Vanity Light</div>
      {% if data.led %}
        <span id="led-status" class="badge bg-info text-dark fs-6">ON ({{ data.led_mode | upper }})</span>
      {% else %}
        <span id="led-status" class="badge bg-secondary fs-6">OFF ({{ data.led_mode | upper }})</span>
      {% endif %}
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="hub-card h-100 text-center p-3">
      <div class="hub-label mb-2">Rocker Switch</div>
      {% if data.switch %}
        <span id="switch-status" class="badge bg-primary fs-6">ON</span>
      {% else %}
        <span id="switch-status" class="badge bg-secondary fs-6">OFF</span>
      {% endif %}
    </div>
  </div>
  <div class="col-6 col-md-4 col-lg-2">
    <div class="hub-card h-100 text-center p-3">
      <div class="hub-label mb-2">Wake-Up Buzzer</div>
      {% if data.buzzer %}
        <span id="buzzer-status" class="badge bg-danger fs-6">ALARMING</span>
      {% else %}
        <span id="buzzer-status" class="badge bg-secondary fs-6">Silent</span>
      {% endif %}
    </div>
  </div>
</div>

<!-- 2. Remote Actuator Controls -->
<div class="row g-4 mb-4">
  <div class="col-md-4">
    <div class="hub-card h-100 d-flex flex-column">
      <div class="hub-card-header d-flex align-items-center gap-2">
        <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="5"></circle>
          <line x1="12" y1="1" x2="12" y2="3"></line>
          <line x1="12" y1="21" x2="12" y2="23"></line>
          <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line>
          <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line>
          <line x1="1" y1="12" x2="3" y2="12"></line>
          <line x1="21" y1="12" x2="23" y2="12"></line>
        </svg>
        <span>Vanity Ring Light (BCM 25)</span>
      </div>
      <div class="card-body p-4 d-flex flex-column justify-content-between flex-grow-1">
        <p class="text-secondary small mb-3">
          In <strong>AUTO</strong> mode, PIR motion illuminates the mirror for 30s. Manual override locks the state.
        </p>
        <div class="btn-group w-100" role="group">
          <button type="button" class="btn btn-outline-info" onclick="sendCommand('led', 'auto')">Auto</button>
          <button type="button" class="btn btn-outline-success" onclick="sendCommand('led', 'on')">Force ON</button>
          <button type="button" class="btn btn-outline-secondary" onclick="sendCommand('led', 'off')">Force OFF</button>
        </div>
      </div>
    </div>
  </div>

  <div class="col-md-4">
    <div class="hub-card h-100 d-flex flex-column">
      <div class="hub-card-header d-flex align-items-center gap-2">
        <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
          <path d="M18.36 6.64a9 9 0 1 1-12.73 0"></path>
          <line x1="12" y1="2" x2="12" y2="12"></line>
        </svg>
        <span>Dual-Servo Rocker Switch (BCM 12 &amp; 13)</span>
      </div>
      <div class="card-body p-4 d-flex flex-column justify-content-between flex-grow-1">
        <p class="text-secondary small mb-3">
          Actuates Servo 1 (ON press) or Servo 2 (OFF press) with automatic retract-and-detach PWM protection.
        </p>
        <div class="btn-group w-100" role="group">
          <button type="button" class="btn btn-outline-primary" onclick="sendCommand('switch', 'on')">Press ON</button>
          <button type="button" class="btn btn-outline-secondary" onclick="sendCommand('switch', 'off')">Press OFF</button>
        </div>
      </div>
    </div>
  </div>

  <div class="col-md-4">
    <div class="hub-card h-100 d-flex flex-column">
      <div class="hub-card-header d-flex align-items-center gap-2">
        <svg class="icon-svg text-danger" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>
          <path d="M13.73 21a2 2 0 0 1-3.46 0"></path>
        </svg>
        <span>Active-Low Wake-Up Buzzer (BCM 24)</span>
      </div>
      <div class="card-body p-4 d-flex flex-column justify-content-between flex-grow-1">
        <p class="text-secondary small mb-3">
          Trigger a wake-up alarm test or silence an active alarm. Stepping in front of the mirror also silences it.
        </p>
        <div class="btn-group w-100" role="group">
          <button type="button" class="btn btn-outline-danger" onclick="sendCommand('buzzer', 'alarm')">Trigger Alarm</button>
          <button type="button" class="btn btn-outline-secondary" onclick="sendCommand('buzzer', 'off')">Silence</button>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- 3. Real-Time Routine Stream Analytics (MLO3) -->
<div class="hub-card mb-4">
  <div class="hub-card-header d-flex align-items-center gap-2">
    <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
      <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
    </svg>
    <span>Real-Time Routine Stream Analytics (MLO3)</span>
  </div>
  <div class="card-body p-4">
    <div class="row text-center g-3">
      <div class="col-md-3">
        <div class="metric-tile">
          <div class="hub-label mb-1">Total Motion Events</div>
          <div id="analytics-motion" class="fs-3 fw-bold text-light">{{ analytics.total_motion_events }}</div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="metric-tile">
          <div class="hub-label mb-1">Active Mirror Session Time</div>
          <div id="analytics-session" class="fs-3 fw-bold text-info">{{ analytics.active_session_seconds }}s</div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="metric-tile">
          <div class="hub-label mb-1">Wake-Up Response Latency</div>
          <div id="analytics-latency" class="fs-3 fw-bold text-success">
            {% if analytics.last_alarm_latency_seconds is not none %}
              {{ analytics.last_alarm_latency_seconds }}s
            {% else %}
              N/A
            {% endif %}
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="metric-tile">
          <div class="hub-label mb-1">Last Presence Detected</div>
          <div id="analytics-last-seen" class="fs-6 fw-semibold text-secondary mt-2">
            {% if analytics.last_seen_timestamp %}
              {{ analytics.last_seen_timestamp.strftime('%Y-%m-%d %H:%M:%S UTC') if analytics.last_seen_timestamp.strftime is defined else analytics.last_seen_timestamp }}
            {% else %}
              No activity yet
            {% endif %}
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- 4. Recent Telemetry Readings Table -->
<div class="hub-card">
  <div class="hub-card-header d-flex justify-content-between align-items-center">
    <span class="d-flex align-items-center gap-2">
      <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
        <ellipse cx="12" cy="5" rx="9" ry="3"></ellipse>
        <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path>
        <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path>
      </svg>
      <span>Recent Telemetry Readings (SQLite Log)</span>
    </span>
    <span class="badge bg-secondary">Latest 20</span>
  </div>
  <div class="card-body p-0">
    <div class="table-responsive">
      <table class="table hub-table table-hover table-striped mb-0 align-middle">
        <thead>
          <tr>
            <th class="ps-4">ID</th>
            <th>Sensor / Actuator</th>
            <th>Value</th>
            <th class="pe-4">Timestamp (UTC)</th>
          </tr>
        </thead>
        <tbody>
          {% for reading in readings %}
            <tr>
              <td class="ps-4"><code>#{{ reading.id }}</code></td>
              <td><span class="badge bg-info text-dark text-uppercase">{{ reading.sensor }}</span></td>
              <td>{{ reading.content }}</td>
              <td class="text-secondary small pe-4">{{ reading.date_timestamp.strftime('%Y-%m-%d %H:%M:%S') }}</td>
            </tr>
          {% else %}
            <tr>
              <td colspan="4" class="text-center text-secondary py-4">
                No telemetry readings recorded yet. Trigger an actuator above to log your first event.
              </td>
            </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>
{% endblock content %}

{% block scripts %}
<script src="{{ url_for('static', path='js/main.js') }}"></script>
{% endblock scripts %}
```

Once you save `frontend/static/css/main.css`, `frontend/static/css/mirror.css`, and the updated templates, refresh your browser and let me know how the new Dark Slate theme and pure-black `#000000` Mirror Kiosk look!

---

### AI Assistant (2026-11-11 20:54:45 UTC)

The Obsidian checkpoint note (`07 Checkpoint Roadmap and Current Progress.md`) is now synced with the new `main.css`, `mirror.css`, and SVG-based templates.

Let me know once you've saved the CSS files and templates so we can verify them and finish Step 3D (`frontend/static/js/main.js`)!

---

### Student (2026-11-11 20:52:49 UTC)

I dont like the layout of the dashboard that much make it a lot cleaner, while still useing a bootstrap template change it so it looks a lot cleaner thats the theme of this website

---

### AI Assistant (2026-11-11 20:55:33 UTC)

The reason the previous dashboard felt cluttered is that it had **four separate full-width horizontal bands** stacked vertically, and it duplicated each device across two different rows (one card for "Vanity Light Status" in Row 1, and another card for "Vanity Light Controls" in Row 2).

Let's redesign `frontend/templates/index.html` and `frontend/static/css/main.css` into a **minimalist, single-screen Bootstrap 5 layout** where everything sits cleanly above the fold:

1. **Compact Header Bar**: Title on the left; inline **Cloud Hub**, **Pi 3B+ Edge**, and **PIR Presence** status pills + **Mirror Kiosk** button on the right (eliminates the 6-box top row).
2. **4 Top-Level KPI Cards**: The 4 MLO3 Routine Analytics metrics sit as standalone stat cards (no card-inside-a-card nesting).
3. **2-Column Split Workspace (`col-lg-5` + `col-lg-7`)**:
   - **Left Column (`col-lg-5`) — Hardware Controls**: A single unified panel where each actuator (**Vanity Light**, **Rocker Switch**, **Wake-Up Buzzer**) displays its **live status badge right next to its title** and segmented buttons directly below.
   - **Right Column (`col-lg-7`) — Live Telemetry Log**: Sits right beside the controls so you can click a button on the left and watch the log on the right without scrolling.

---

### 🛠️ 1. Update `frontend/static/css/main.css`

```css
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

:root {
  --bg-body: #090d16;
  --bg-surface: #111726;
  --bg-elevated: #172033;
  --border-subtle: rgba(255, 255, 255, 0.07);
  --text-main: #f8fafc;
  --text-muted: #8b9bb4;
  --accent-cyan: #38bdf8;
}

body.hub-body {
  background-color: var(--bg-body);
  color: var(--text-main);
  font-family: 'Inter', system-ui, -apple-system, sans-serif;
  letter-spacing: -0.01em;
}

.hub-navbar {
  background-color: rgba(9, 13, 22, 0.85);
  backdrop-filter: blur(16px);
  border-bottom: 1px solid var(--border-subtle);
}

.hub-card {
  background-color: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 1rem;
  color: var(--text-main);
}

.hub-card-header {
  padding: 1rem 1.35rem;
  border-bottom: 1px solid var(--border-subtle);
  font-weight: 600;
  font-size: 0.92rem;
  color: var(--text-main);
}

.status-pill-bar {
  background-color: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 0.75rem;
  padding: 0.5rem 0.9rem;
}

.control-item {
  padding: 1.25rem 1.35rem;
  border-bottom: 1px solid var(--border-subtle);
}

.control-item:last-child {
  border-bottom: none;
}

.kpi-card {
  background-color: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 1rem;
  padding: 1.2rem 1.35rem;
}

.kpi-value {
  font-size: 1.65rem;
  font-weight: 600;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.hub-label {
  color: var(--text-muted);
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.07em;
}

.hub-input {
  background-color: var(--bg-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: 0.6rem;
  color: var(--text-main);
  padding: 0.6rem 0.85rem;
}

.hub-input:focus {
  background-color: var(--bg-elevated);
  border-color: var(--accent-cyan);
  color: var(--text-main);
  box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.15);
}

.hub-table {
  --bs-table-bg: transparent;
  --bs-table-color: var(--text-main);
  --bs-table-border-color: var(--border-subtle);
  --bs-table-striped-bg: rgba(255, 255, 255, 0.015);
  --bs-table-striped-color: var(--text-main);
  --bs-table-hover-bg: rgba(56, 189, 248, 0.05);
  --bs-table-hover-color: var(--text-main);
  font-size: 0.88rem;
}

.hub-table thead th {
  color: var(--text-muted);
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  border-bottom-width: 1px;
  padding-top: 0.85rem;
  padding-bottom: 0.85rem;
}

.hub-footer {
  border-top: 1px solid var(--border-subtle);
  color: var(--text-muted);
}

.icon-svg {
  width: 1.1rem;
  height: 1.1rem;
  stroke-width: 2;
  flex-shrink: 0;
}

.icon-svg-lg {
  width: 1.35rem;
  height: 1.35rem;
  stroke-width: 2;
  flex-shrink: 0;
}
```

---

### 🛠️ 2. Update `frontend/templates/index.html`

```html
{% extends "layout.html" %}

{% block content %}
<!-- Top Header & Compact System Status Bar -->
<div class="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">
  <div>
    <h3 class="fw-semibold mb-1">Mirror Haven</h3>
    <p class="text-secondary small mb-0">Smart Vanity Control &amp; Real-Time Routine Telemetry</p>
  </div>

  <div class="d-flex flex-wrap align-items-center gap-2">
    <div class="status-pill-bar d-flex align-items-center gap-3">
      <div class="d-flex align-items-center gap-2">
        <span class="hub-label">Hub</span>
        <span id="hub-status" class="badge rounded-pill bg-success">Online</span>
      </div>
      <div class="vr opacity-25"></div>
      <div class="d-flex align-items-center gap-2">
        <span class="hub-label">Pi 3B+</span>
        {% if data.pi_online %}
          <span id="pi-status" class="badge rounded-pill bg-success">Online</span>
        {% else %}
          <span id="pi-status" class="badge rounded-pill bg-secondary">Offline</span>
        {% endif %}
      </div>
      <div class="vr opacity-25"></div>
      <div class="d-flex align-items-center gap-2">
        <span class="hub-label">PIR</span>
        {% if data.pir %}
          <span id="pir-status" class="badge rounded-pill bg-warning text-dark">Motion</span>
        {% else %}
          <span id="pir-status" class="badge rounded-pill bg-secondary">Clear</span>
        {% endif %}
      </div>
    </div>

    <a href="{{ url_for('mirror_kiosk_page') }}" class="btn btn-info text-dark fw-semibold btn-sm px-3 py-2 d-inline-flex align-items-center gap-2 rounded-3">
      <svg class="icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
        <rect x="2" y="3" width="20" height="14" rx="2" ry="2"></rect>
        <line x1="8" y1="21" x2="16" y2="21"></line>
        <line x1="12" y1="17" x2="12" y2="21"></line>
      </svg>
      <span>Mirror Kiosk</span>
    </a>
  </div>
</div>

<!-- Row 1: 4 Clean KPI Metric Cards (MLO3 Stream Analytics) -->
<div class="row g-3 mb-4">
  <div class="col-6 col-lg-3">
    <div class="kpi-card h-100">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <span class="hub-label">Motion Events</span>
        <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
        </svg>
      </div>
      <div id="analytics-motion" class="kpi-value">{{ analytics.total_motion_events }}</div>
    </div>
  </div>

  <div class="col-6 col-lg-3">
    <div class="kpi-card h-100">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <span class="hub-label">Active Session</span>
        <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="10"></circle>
          <polyline points="12 6 12 12 16 14"></polyline>
        </svg>
      </div>
      <div id="analytics-session" class="kpi-value text-info">{{ analytics.active_session_seconds }}s</div>
    </div>
  </div>

  <div class="col-6 col-lg-3">
    <div class="kpi-card h-100">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <span class="hub-label">Wake-Up Latency</span>
        <svg class="icon-svg text-success" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>
          <path d="M13.73 21a2 2 0 0 1-3.46 0"></path>
        </svg>
      </div>
      <div id="analytics-latency" class="kpi-value text-success">
        {% if analytics.last_alarm_latency_seconds is not none %}
          {{ analytics.last_alarm_latency_seconds }}s
        {% else %}
          --
        {% endif %}
      </div>
    </div>
  </div>

  <div class="col-6 col-lg-3">
    <div class="kpi-card h-100">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <span class="hub-label">Last Presence</span>
        <svg class="icon-svg text-secondary" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
          <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
          <circle cx="12" cy="7" r="4"></circle>
        </svg>
      </div>
      <div id="analytics-last-seen" class="small fw-semibold text-light mt-2">
        {% if analytics.last_seen_timestamp %}
          {{ analytics.last_seen_timestamp.strftime('%H:%M:%S UTC') if analytics.last_seen_timestamp.strftime is defined else analytics.last_seen_timestamp }}
        {% else %}
          No activity yet
        {% endif %}
      </div>
    </div>
  </div>
</div>

<!-- Row 2: Two-Column Split Workspace (Left: Controls, Right: Telemetry Log) -->
<div class="row g-4">
  <!-- Left Column: Unified Hardware Controls -->
  <div class="col-lg-5">
    <div class="hub-card">
      <div class="hub-card-header d-flex justify-content-between align-items-center">
        <span class="d-flex align-items-center gap-2">
          <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
            <line x1="4" y1="21" x2="4" y2="14"></line>
            <line x1="4" y1="10" x2="4" y2="3"></line>
            <line x1="12" y1="21" x2="12" y2="12"></line>
            <line x1="12" y1="8" x2="12" y2="3"></line>
            <line x1="20" y1="21" x2="20" y2="16"></line>
            <line x1="20" y1="12" x2="20" y2="3"></line>
            <line x1="1" y1="14" x2="7" y2="14"></line>
            <line x1="9" y1="8" x2="15" y2="8"></line>
            <line x1="17" y1="16" x2="23" y2="16"></line>
          </svg>
          <span>Hardware Actuators</span>
        </span>
        <span class="hub-label">GPIO Edge</span>
      </div>

      <!-- Actuator 1: Vanity Ring Light -->
      <div class="control-item">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <div class="d-flex align-items-center gap-2">
            <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="5"></circle>
              <line x1="12" y1="1" x2="12" y2="3"></line>
              <line x1="12" y1="21" x2="12" y2="23"></line>
              <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line>
              <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line>
              <line x1="1" y1="12" x2="3" y2="12"></line>
              <line x1="21" y1="12" x2="23" y2="12"></line>
            </svg>
            <span class="fw-semibold">Vanity Ring Light</span>
            <code class="small text-secondary">BCM 25</code>
          </div>
          {% if data.led %}
            <span id="led-status" class="badge rounded-pill bg-info text-dark">ON ({{ data.led_mode | upper }})</span>
          {% else %}
            <span id="led-status" class="badge rounded-pill bg-secondary">OFF ({{ data.led_mode | upper }})</span>
          {% endif %}
        </div>
        <p class="text-secondary small mb-3">Auto mode illuminates for 30s on PIR motion.</p>
        <div class="btn-group btn-group-sm w-100" role="group">
          <button type="button" class="btn btn-outline-info" onclick="sendCommand('led', 'auto')">Auto</button>
          <button type="button" class="btn btn-outline-light" onclick="sendCommand('led', 'on')">Force ON</button>
          <button type="button" class="btn btn-outline-secondary" onclick="sendCommand('led', 'off')">Force OFF</button>
        </div>
      </div>

      <!-- Actuator 2: Dual-Servo Rocker Switch -->
      <div class="control-item">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <div class="d-flex align-items-center gap-2">
            <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18.36 6.64a9 9 0 1 1-12.73 0"></path>
              <line x1="12" y1="2" x2="12" y2="12"></line>
            </svg>
            <span class="fw-semibold">Rocker Switch Servos</span>
            <code class="small text-secondary">BCM 12/13</code>
          </div>
          {% if data.switch %}
            <span id="switch-status" class="badge rounded-pill bg-primary">ON</span>
          {% else %}
            <span id="switch-status" class="badge rounded-pill bg-secondary">OFF</span>
          {% endif %}
        </div>
        <p class="text-secondary small mb-3">Coordinated dual-servo press, retract, and PWM detach.</p>
        <div class="btn-group btn-group-sm w-100" role="group">
          <button type="button" class="btn btn-outline-light" onclick="sendCommand('switch', 'on')">Press ON</button>
          <button type="button" class="btn btn-outline-secondary" onclick="sendCommand('switch', 'off')">Press OFF</button>
        </div>
      </div>

      <!-- Actuator 3: Wake-Up Buzzer -->
      <div class="control-item">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <div class="d-flex align-items-center gap-2">
            <svg class="icon-svg text-danger" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>
              <path d="M13.73 21a2 2 0 0 1-3.46 0"></path>
            </svg>
            <span class="fw-semibold">Wake-Up Alarm</span>
            <code class="small text-secondary">BCM 24</code>
          </div>
          {% if data.buzzer %}
            <span id="buzzer-status" class="badge rounded-pill bg-danger">ALARMING</span>
          {% else %}
            <span id="buzzer-status" class="badge rounded-pill bg-secondary">Silent</span>
          {% endif %}
        </div>
        <p class="text-secondary small mb-3">Active-low buzzer silenced via dashboard or stepping to the mirror.</p>
        <div class="btn-group btn-group-sm w-100" role="group">
          <button type="button" class="btn btn-outline-danger" onclick="sendCommand('buzzer', 'alarm')">Trigger Alarm</button>
          <button type="button" class="btn btn-outline-secondary" onclick="sendCommand('buzzer', 'off')">Silence</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Right Column: Recent Telemetry Log -->
  <div class="col-lg-7">
    <div class="hub-card h-100 d-flex flex-column">
      <div class="hub-card-header d-flex justify-content-between align-items-center">
        <span class="d-flex align-items-center gap-2">
          <svg class="icon-svg text-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
            <ellipse cx="12" cy="5" rx="9" ry="3"></ellipse>
            <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path>
            <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path>
          </svg>
          <span>Telemetry Activity Stream</span>
        </span>
        <span class="hub-label">Latest 20 Events</span>
      </div>
      <div class="card-body p-0 flex-grow-1">
        <div class="table-responsive">
          <table class="table hub-table table-hover table-striped mb-0 align-middle">
            <thead>
              <tr>
                <th class="ps-4">Event ID</th>
                <th>Subsystem</th>
                <th>State</th>
                <th class="pe-4 text-end">Timestamp (UTC)</th>
              </tr>
            </thead>
            <tbody>
              {% for reading in readings %}
                <tr>
                  <td class="ps-4 text-secondary"><code>#{{ reading.id }}</code></td>
                  <td>
                    <span class="badge rounded-pill bg-dark border border-secondary border-opacity-50 text-light text-uppercase px-2">
                      {{ reading.sensor }}
                    </span>
                  </td>
                  <td class="fw-medium">{{ reading.content }}</td>
                  <td class="text-secondary small pe-4 text-end">{{ reading.date_timestamp.strftime('%Y-%m-%d %H:%M:%S') }}</td>
                </tr>
              {% else %}
                <tr>
                  <td colspan="4" class="text-center text-secondary py-5">
                    No telemetry events recorded yet. Use the hardware controls on the left to log your first event.
                  </td>
                </tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</div>
{% endblock content %}

{% block scripts %}
<script src="{{ url_for('static', path='js/main.js') }}"></script>
{% endblock scripts %}
```

Save those updates to `frontend/static/css/main.css` and `frontend/templates/index.html`, refresh your browser, and let me know how this cleaner split layout feels!

---

### AI Assistant (2026-11-11 20:58:17 UTC)

The Obsidian checkpoint note (`07 Checkpoint Roadmap and Current Progress.md`) is now synced with the new two-column Bootstrap 5 dashboard and stylesheet.

Save the updated `frontend/static/css/main.css` and `frontend/templates/index.html`, refresh your browser, and let me know how it looks!

---

### Student (2026-11-11 21:01:44 UTC)

im starting a new chat give me a detailed prompt to update the layout and css again the theme of the website is to be clean add relevant ideas im open to suggestion

---

### AI Assistant (2026-11-11 21:02:03 UTC)

Here is a copy-pasteable **Session Handoff Prompt** you can drop straight into your new chat. It preserves every DOM ID and Jinja2 variable needed by `main.py`, while giving the next session creative direction and fresh UI/UX ideas to make **Mirror Haven** look ultra-clean and refined:

```markdown
Read `00 Smart Mirror MOC.md` and `07 Checkpoint Roadmap and Current Progress.md` in `IoT-Obsidian-Vault`, plus `main.py` and the files inside `frontend/templates/` and `frontend/static/css/`.

We are on **Step 3 (Frontend UI & JS)** for **Mirror Haven — Smart IoT Vanity & Routine Mirror**.

### 🎯 Goal: Ultra-Clean UI/UX Redesign (`layout.html`, `index.html`, `login.html`, `main.css`) + Step 3D (`main.js`)
I want to redesign our Bootstrap 5 layout and CSS (`frontend/static/css/main.css`) so the Control Dashboard (`index.html`), Navbar (`layout.html`), and Login (`login.html`) feel **effortlessly clean, spacious, and minimalist**—fitting the theme of a luxury Smart Vanity Mirror ("Mirror Haven").

### 🎨 Design Direction & Ideas to Incorporate:
1. **Aesthetic & Color Palette (Suggest 2–3 Clean Directions First)**:
   - Propose clean palette options before we write code—for example:
     - **Option A — "Nordic Daylight / Apple Home"**: Warm alabaster/off-white background (`#F8FAFC`), pure white borderless cards (`#FFFFFF`) with soft diffused shadows, slate typography, and subtle sky/emerald accents.
     - **Option B — "Minimalist Frosted Glass (Linear / Vercel style)"**: Ultra-subtle monochrome surfaces, hairline `1px` borders, generous whitespace, and zero heavy box headers.
2. **Replace Clunky Bootstrap Badges with Minimal Status Dots**:
   - Instead of blocky Bootstrap `.badge` rectangles everywhere, use sleek status pills with a tiny pulsing 8px status dot (`● Online`, `● Standby`, `● Motion`).
3. **Segmented Pill Controls (Apple Home / Smart Thermostat Style)**:
   - Style the actuator buttons (`Auto` / `Force ON` / `Force OFF`) as a seamless recessed pill switcher rather than standard outlined Bootstrap button groups.
4. **Spacious Bento Grid Layout**:
   - Give cards generous internal padding (`p-4`), clean typography hierarchy (`Inter` / `Plus Jakarta Sans`), and remove visual clutter (no unnecessary card-header bars or double borders).
   - Keep **zero emojis**—use crisp, minimal 1.5px stroke inline Lucide/Feather SVGs only.
5. **Pure-Black Smart Mirror Kiosk (`mirror.html` + `mirror.css`)**:
   - Keep `mirror.css` strictly `#000000` background and `#FFFFFF` high-contrast text for the two-way mirror glass, with refined ultra-thin typography.

### 🔒 Required Technical Contracts (Must Keep Intact for `main.py` & `main.js`):
- **Jinja2 Context Variables**: `user`, `data` (`pi_online`, `pir`, `led`, `led_mode`, `switch`, `buzzer`), `analytics` (`total_motion_events`, `active_session_seconds`, `last_alarm_latency_seconds`, `last_seen_timestamp`), and `readings`.
- **DOM IDs for `/keep_alive` Polling**: `#hub-status`, `#pi-status`, `#pir-status`, `#led-status`, `#switch-status`, `#buzzer-status`, `#analytics-motion`, `#analytics-session`, `#analytics-latency`, `#analytics-last-seen`, `#mirror-clock`, `#mirror-date`, `#mirror-greeting`, `#mirror-alarm-banner`.
- **Actuator Trigger Signature**: `sendCommand(device, action)` calling `POST /actuators/{device}/{action}`.

Start by proposing the clean visual theme options and layout structure for my approval, then guide me step-by-step through updating the CSS, HTML templates, and `frontend/static/js/main.js`.
```

I have also queued a sync to `07 Checkpoint Roadmap and Current Progress.md` so the next chat picks up right where we left off!

---

### AI Assistant (2026-11-11 21:03:00 UTC)

`07 Checkpoint Roadmap and Current Progress.md` is now completely synced and ready for your new chat. Paste the prompt above whenever you start your next session!

---

### Student (2026-11-12 15:45:02 UTC)

add a very simple rotate button, (nothing else) for landscape or portrait

---

## Thread `670ae077`

### AI Assistant (2026-11-11 20:36:15 UTC)

The `## 📋 Active Pending Code Snippet` section in ``07 Checkpoint Roadmap and Current Progress.md`` has been updated with the Step 3B `frontend/templates/index.html` template snippet and confirmation sent to the caller.

---

### AI Assistant (2026-11-11 20:42:28 UTC)

``07 Checkpoint Roadmap and Current Progress.md`` has been updated:
- Step 3B is checked off as completed (`- [x]`) and noted under the Completed summary.
- The `## 📋 Active Pending Code Snippet` section now contains the Step 3C templates (`frontend/templates/mirror.html` and `frontend/templates/error.html`).
- Confirmation has been messaged to the parent agent.

---

### AI Assistant (2026-11-11 20:54:45 UTC)

``07 Checkpoint Roadmap and Current Progress.md`` has been updated:
- The `## 📋 Active Pending Code Snippet` section now contains the dedicated stylesheets (`main.css` and `mirror.css`) and all SVG-based templates (`mirror.html`, `layout.html`, `login.html`, `error.html`, `index.html`) with zero emojis.
- Confirmation has been sent back to the parent agent.

---

### AI Assistant (2026-11-11 20:58:17 UTC)

The `## 📋 Active Pending Code Snippet` section in ``07 Checkpoint Roadmap and Current Progress.md`` has been updated with:
- The refined dark-slate stylesheet (``frontend/static/css/main.css``)
- The redesigned ultra-clean two-column dashboard (``frontend/templates/index.html``) with the top status pill bar, 4 top-level MLO3 KPI cards, unified actuator control cards (`col-lg-5`), and side-by-side telemetry stream (`col-lg-7`).

Confirmation has been sent to the parent agent.

---

### AI Assistant (2026-11-11 21:03:00 UTC)

The `> [!IMPORTANT] Active Session Handoff` section in ``07 Checkpoint Roadmap and Current Progress.md`` has been updated:

- **Completed**: Steps 3A, 3B, 3C, and 3D1 are marked complete on disk (`layout.html`, `login.html`, `index.html`, `mirror.html`, `error.html`, `main.css`, and `mirror.css` — with crisp inline SVGs and zero emojis).
- **Git Working Tree**: Lists all untracked template and stylesheet files awaiting Roman's commit.
- **Immediate Focus for New Chat**:
  1. UI/UX redesign into an ultra-clean, minimalist smart-home aesthetic (Apple Home / Linear / Nordic minimalist Glass & Light or Warm Alabaster theme, segmented iOS-style pill toggles, glowing status dots).
  2. Completing ``frontend/static/js/main.js`` for the 1-second `/keep_alive` heartbeat polling and actuator control loop.
- **Directory Tree & Checklists**: Synchronized with the current disk state.

Confirmation has been messaged to the parent agent.

---

## Thread `9b4c99ed`

### Student (2026-11-12 15:45:21 UTC)

add a very simple rotate button for landscape or portrait

---

### AI Assistant (2026-11-12 15:46:27 UTC)

Added the orientation toggle button to the mirror kiosk:

- **Mental Model**: Rotating a landscape viewport into portrait without changing OS display settings is like pinning a poster's top-left corner to the top-right edge of the wall (`left: 100vw; top: 0`), swapping its width and height (`width: 100vh; height: 100vw`), and pivoting it `90deg` clockwise (`transform-origin: top left`) so it swings cleanly into the screen frame.

### Changes Made
1. **`mirror.html`** — Added `<button type="button" id="mirror-rotate" class="mirror-exit-btn" aria-pressed="false">Portrait</button>` next to `Exit`.
2. **`mirror.css`** — Styled `body.is-portrait .mirror-frame` to swap `100vh`/`100vw`, rotate `90deg` clockwise, and stack the top/bottom corners vertically.
3. **`main.js`** — Added `initOrientation()` and `applyOrientation()` to toggle `body.is-portrait`, switch the button label between **Portrait** and **Landscape**, and persist the choice in `localStorage` (`mh-mirror-orientation`).

---

### Student (2026-11-12 15:47:26 UTC)

doesnt work

---

### AI Assistant (2026-11-12 15:49:22 UTC)

Fixed two issues that prevented it from working:

1. **Browser Cache on Static Assets**: The browser was serving the old cached `/static/js/main.js` and `/static/css/mirror.css` even after `mirror.html` reloaded. Added `?v=2` cache-busting query strings in `mirror.html` and wired `onclick="toggleOrientation()"` directly on the button (`mirror.html`) with `toggleOrientation()` in `main.js`.
2. **Portrait Viewport Sizing**: Adjusted `body.is-portrait` in `mirror.css` so the clock and weather scale by `vh` instead of `vw`, keeping all four corners inside the rotated frame without clipping the bottom bar.

Refresh `/mirror` (`F5` or `Ctrl+Shift+R`) and click **Portrait** next to **Exit**. (If you instead wanted an upright vertical mirror preview centered on your laptop screen rather than a 90° sideways rotation for a vertically mounted monitor, let me know and I can switch it to a centered 9:16 portrait frame.)

---

### Student (2026-11-12 15:53:33 UTC)

is the pi supposed to show up yet or not? or is that coded later

---

### AI Assistant (2026-11-12 15:53:45 UTC)

**No, it is not supposed to show up yet—it stays `Offline` by design until Step 4 and 5.**

### Why It's Offline Right Now
- **The Everyday Mental Model**: Think of the web app like a reception desk. The Pi hasn't walked in the door or swiped its badge yet, so the receptionist's screen correctly lists it as **Absent / Offline**.
- **The Code Seam** (`main.py`):
  1. The server in-memory state starts with `"pi_online": False` (`main.py#L52`).
  2. It only turns `True` when an MQTT message arrives on the topic `sensors/pi/status` or any `sensors/+/status` (`main.py#L130-L134`):
     ```python
     if sensor_name == "pi":
         data["pi_online"] = value >= 1.0
     ```

### When It Will Turn Online
1. **Step 4 (Docker & Mosquitto)**: We spin up the Mosquitto MQTT broker container so FastAPI can connect to MQTT instead of falling back to HTTP-only mode.
2. **Step 5 (Raspberry Pi Client)**: We write `hardware/pi_client.py`. When launched on the Pi (or run locally in mock mode), it connects to Mosquitto and publishes heartbeat telemetry every few seconds. Once that first packet hits FastAPI, the pill automatically flips to **Online** with a glowing white dot!

---
