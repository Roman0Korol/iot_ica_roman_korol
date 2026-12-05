# Generative AI Usage Log — Individual CA (`Mirror Haven`)

**Student:** Roman Korolovych (`D00280847`)  
**Module:** Software Development IoT (SD3B — 2026–2027)  
**Lecturer:** John Loane  
**Project:** Mirror Haven — Smart IoT Vanity & Routine Mirror  
**AI Tool Used:** Antigravity (Google DeepMind AI coding assistant)  
**Production URL:** [https://mirrorhaven.tech](https://mirrorhaven.tech)

> **Declaration:** Generative AI was used as an architectural sounding board, pair-programming tutor, UI refactoring assistant, and deployment/documentation helper in accordance with the DkIT Open Use Generative AI Policy for this assessment.
>
> **Division of Work:** Under the Open Use policy, AI directly assisted with scaffolding, CSS/SVG styling passes, AWS CLI/EC2 provisioning commands, and Fritzing-style diagram generation when directed by the student. The student defined the hardware/system requirements, physically wired the Raspberry Pi 3B+ breadboard and isolated `5V` servo bus, directed multiple simplifications to align with lecturer reference repositories (including reverting over-engineered UI/JS experiments), reviewed and self-tested core authentication security (`backend/auth.py`, Session 7), audited security against the CA specification (Session 9), and verified the live end-to-end system on `romanpi.local` and `https://mirrorhaven.tech`.
>
> **Repository Tracking & Transcripts:** Early in Session 1, `.git/info/exclude` was configured to keep local IDE/agent tooling configs (`AGENTS.md`, `.agents/`, `.gemini/`) out of GitHub. Both `AI_Chat_Log.md` and complete, unaltered, secret-redacted Markdown transcripts for every session (`./ai_chat_transcripts/`) are included directly in the GitHub repository and Moodle submission so the lecturer can inspect every prompt and response in full (Antigravity stores chats locally rather than via a public share URL).

## Full Transcripts Index

| Session | Date | Focus | Full Transcript |
| :--- | :--- | :--- | :--- |
| **Session 1** | 9 Nov 2026 | Architecture Planning & Hardware Discovery | [session-01-architecture-and-hardware-discovery.md](./ai_chat_transcripts/session-01-architecture-and-hardware-discovery.md) |
| **Session 2** | 9 Nov 2026 | Modular Structure & Step 1 (Database/Schemas) | [session-02-structure-and-step1-database.md](./ai_chat_transcripts/session-02-structure-and-step1-database.md) |
| **Session 3** | 9–11 Nov 2026 | Step 2 (Auth, Analytics, FastAPI & Domain/SSL) | [session-03-step2-auth-analytics-and-domain.md](./ai_chat_transcripts/session-03-step2-auth-analytics-and-domain.md) |
| **Session 4** | 11–12 Nov 2026 | Step 3A–3E (Templates, Mirror Kiosk & Weather) | [session-04-step3-frontend-kiosk-and-weather.md](./ai_chat_transcripts/session-04-step3-frontend-kiosk-and-weather.md) |
| **Session 5** | 12–13 Nov 2026 | Step 4 (Docker, Mosquitto & Checkpoint Prep) | [session-05-step4-docker-mosquitto-and-checkpoint.md](./ai_chat_transcripts/session-05-step4-docker-mosquitto-and-checkpoint.md) |
| **Session 6** | 24–25 Nov 2026 | Control Hub UX Polish & JS Simplification | [session-06-control-hub-ux-and-js-simplification.md](./ai_chat_transcripts/session-06-control-hub-ux-and-js-simplification.md) |
| **Session 7** | 27 Nov 2026 | Deep-Dive Security Quiz (`backend/auth.py`) | [session-07-auth-security-quiz.md](./ai_chat_transcripts/session-07-auth-security-quiz.md) |
| **Session 8** | 27 Nov – 1 Dec 2026 | Graphite Dark UI Polish & Reverting Experiments | [session-08-graphite-dark-ui-polish.md](./ai_chat_transcripts/session-08-graphite-dark-ui-polish.md) |
| **Sessions 9 & 10** | 1–5 Dec 2026 | AWS EC2 Deploy, Brief Audit, Pi MQTTS & Docs | [session-09-10-aws-deployment-pi-mqtts-and-docs.md](./ai_chat_transcripts/session-09-10-aws-deployment-pi-mqtts-and-docs.md) |

---

## Session 1 — 9 November 2026: Architecture Planning & Hardware Discovery
**Full Transcript:** [session-01-architecture-and-hardware-discovery.md](./ai_chat_transcripts/session-01-architecture-and-hardware-discovery.md)

### Purpose & Outcome
- Conducted a structured requirements interview to align the Mirror Haven concept with the IoT CA specification and lecturer reference repositories (`sd3a_iot_26_aws`, `sd3a_iot_pi_26`, `sd3b_iot_26`, `sd3b_26_iot_pi`).
- Defined the Raspberry Pi GPIO pinout (`GPIO 23` PIR, `GPIO 24` 3-pin active-low buzzer on `3.3V`, `GPIO 25` vanity LED, `GPIO 12` Servo 1 ON, `GPIO 13` Servo 2 OFF) with a mutually exclusive press-retract-detach interlock.
- Scaffolded the `iot_ica_roman_korol` repo, `.gitignore` security guardrails, `pyproject.toml`, and `README.md`.

### Actual Chat Excerpts
- **Student:** *"I have an Indivual Ca, my idea is going to be a smart mirror that uses a rasberry pi 3b+ with motion sensor for sensing, led to connect light to it, buzzer for alarm and 2 servo motors to control an on/off switch..."*
  - **AI Response:** Proposed architectural options for the dual-servo switch mechanism, single FastAPI hub serving both `/` and `/mirror`, MQTT topic hierarchy, and security boundaries.
- **Student:** *"Q1: Accept Option A (Servo 1 presses the physical ON side and Servo 2 presses the physical OFF side of the main switch in a coordinated pair, while PIR drives the vanity LED + presence telemetry and the Buzzer handles alarms to wake up)."*
- **Student:** *"Q1: Yes — use BCM pins 23 (PIR), 24 (Buzzer), 25 (LED), 12 (Servo 1 - ON), and 13 (Servo 2 - OFF) with a mutually-exclusive press-retract-detach interlock. now for the buzzer i dont have pwm i have an active low buzzer with 3 pins"*
  - **AI Response:** Adjusted the hardware design to `Buzzer(24, active_high=False, initial_value=False)` wired to `3.3V` (Pin 1) rather than `5V` to prevent PNP transistor latch-on.
- **Student:** *"Q1: Yes — configure MQTT LWT on sensors/pi/status (retain=True) so the dashboard accurately shows both Cloud Server status and Raspberry Pi 3B+ connection status."*
- **Student:** *"Change the name to Mirror Haven"*

---

## Session 2 — 9 November 2026: Modular Structure & Step 1 (Database & Schemas)
**Full Transcript:** [session-02-structure-and-step1-database.md](./ai_chat_transcripts/session-02-structure-and-step1-database.md)

### Purpose & Outcome
- Reorganized the project into modular folders (`backend/`, `frontend/`, `hardware/`, `docs/`, and root `main.py`).
- Implemented and verified SQLAlchemy 2.0 (`backend/database.py`, `backend/models.py`) and Pydantic v2 validation schemas (`backend/schemas.py`) through step-by-step guided coding.

### Actual Chat Excerpts
- **Student:** *"There will be a checkpoint soon so my lecturer can see my progress ( I will be marked on progress with the front end, progress with the backend and API, progress with the database, domain name, and AWS/Cloud set up.) where do i begin"*
  - **AI Response:** Built a 5-step milestone sequence prioritizing Database → Backend/Auth/API → Frontend → Docker/Broker → AWS Domain & Pi Edge Client while awaiting servo delivery.
- **Student:** *"Lets start step 1 again let me code and you use ai-hero skill for tutoring"*
- **Student:** *"fix my file structure it doesnt look neat and also have a front end folder backend folder hardware folder and main files"*
- **Student:** *"explain why user response has model_config ect why its like that"*
  - **AI Response:** Explained Pydantic v2 `ConfigDict(from_attributes=True)` for converting SQLAlchemy ORM objects into safe API response payloads without leaking `password_hash`.
- **Student:** *"if dev accidentally wrote class UserResponse(UserCreate): the unhashed password would also be submitted in the response, schemas is done and saved"*

---

## Session 3 — 9–11 November 2026: Step 2 (Auth, Analytics, FastAPI/MQTT) & Domain/SSL Research
**Full Transcript:** [session-03-step2-auth-analytics-and-domain.md](./ai_chat_transcripts/session-03-step2-auth-analytics-and-domain.md)

### Purpose & Outcome
- Implemented `backend/auth.py` (Bcrypt hashing via `pwdlib`, HMAC-SHA256 signed session cookies, `get_current_user` 401 guard), `backend/analytics.py` (MLO3 real-time routine analytics), and `main.py` (FastAPI lifespan, `FastMQTT` subscriber on `sensors/+/status`, actuator publishing, dual HTML/JSON exception handlers).
- Researched domain registration (`mirrorhaven.tech` on Name.com) and free HTTPS automation via Let's Encrypt + Certbot.

### Actual Chat Excerpts
- **Student:** *"Continue Mirror Haven from Step 2A (backend/auth.py)"*
- **Student:** *"is this using bcrypt?"* / *"what is password_hasher = PasswordHash.recommended() and 'dev-only-fallback-secret-change-in-prod'"*
  - **AI Response:** Explained `pwdlib` with explicit `BcryptHasher()` vs Argon2 defaults, and why secrets must come from `.env`.
- **Student:** *"explain compute_routine_analytics"* / *"explain compute_routine_analytics better"*
  - **AI Response:** Broke down how the 60-second sliding presence window and buzzer-to-PIR alarm dismissal latency are computed from SQLite `Reading` timestamps.
- **Student:** *"i cant do anything in docs it just says 401 unauthorized"*
  - **AI Response:** Confirmed this meant `get_current_user` was successfully blocking unauthenticated API calls until a valid login session cookie was set.
- **Student:** *"Double checking, all our code alligns with johnloane s code on github"*
- **Student:** *"find me the cheapest and best sounding domain for mirror haven"* → *"do i need ssl?"* → *"im gonna use lets encrypt, do i need certbot?"*
  - **AI Response:** Explained Let's Encrypt 90-day free certificates and automated renewal with Certbot instead of paid registrar SSL upsells.

---

## Session 4 — 11–12 November 2026: Step 3A–3E (Templates, Control Dashboard, Mirror Kiosk & Weather)
**Full Transcript:** [session-04-step3-frontend-kiosk-and-weather.md](./ai_chat_transcripts/session-04-step3-frontend-kiosk-and-weather.md)

### Purpose & Outcome
- Built Jinja2 templates (`layout.html`, `login.html`, `index.html`, `mirror.html`, `error.html`), separated CSS into `frontend/static/css/main.css` and `mirror.css`, replaced emojis with crisp inline SVGs, and added live `1s` `/keep_alive` polling.
- Built the monochrome `#000000` / `#FFFFFF` smart mirror kiosk view (`/mirror`) with 60-second burn-in dimming and a server-cached Open-Meteo weather proxy (`backend/weather.py`, `GET /api/weather`, 10-minute cache with stale fallback).

### Actual Chat Excerpts
- **Student:** *"Lets begin step 3A"* → *"is login supposed to be in /docs?"* → *"why does /docs work now when it didnt before i added login page"*
  - **AI Response:** Explained `include_in_schema=False` on HTML routes and why signing in via `/login` stores the `HttpOnly` session cookie in the browser, authorizing subsequent Swagger requests.
- **Student:** *"Firstly mirror background should be black and text should be white, also i want css seperatly in css folder and i dont really like current css its too plain use a different template, dont use emojis use svgs instead it will look cleaner"*
- **Student:** *"I dont like the layout of the dashboard that much make it a lot cleaner, while still useing a bootstrap template change it so it looks a lot cleaner thats the theme of this website"*
- **Student:** *"add a very simple rotate button, (nothing else) for landscape or portrait"* → *"is the pi supposed to show up yet or not? or is that coded later"*

---

## Session 5 — 12–13 November 2026: Step 4 (Docker, Mosquitto Auth/ACLs & Checkpoint Prep)
**Full Transcript:** [session-05-step4-docker-mosquitto-and-checkpoint.md](./ai_chat_transcripts/session-05-step4-docker-mosquitto-and-checkpoint.md)

### Purpose & Outcome
- Authored `Dockerfile` (`python:3.14-slim` + `uv`), `.dockerignore`, Mosquitto config (`allow_anonymous false`, `password_file`, directional `acl`), and `docker-compose.yml`.
- Prepared for the in-class progress checkpoint by verifying SQLite persistence, live HTTP requests in terminal logs, and `/keep_alive` polling.

### Actual Chat Excerpts
- **Student:** *"Im ready for the next step"* → *"It wont work as binding default would only allow traffic from local host? im ready for step 4b, i have also purchased mirrohaven.tech for hosting on"*
  - **AI Response:** Confirmed why Uvicorn inside Docker must bind `0.0.0.0:8000` rather than `127.0.0.1`, and configured Mosquitto listeners + ACLs (`mirror_pi` vs `fastapi_server`).
- **Student:** *"Double check the recent code added alligns with johnloane"*
- **Student:** *"where is my database"* → *"show the http stuff in terminal"* → *"im going to present this now for the checkpoint what i have currently what do i do"* → *"how does the backend work"*
  - **AI Response:** Walked through the live data flow from browser → FastAPI → SQLAlchemy (`data/readings.db`) → Jinja2/JSON responses for the checkpoint demo.

---

## Session 6 — 24–25 November 2026: Control Hub UX Polish & JS Simplification
**Full Transcript:** [session-06-control-hub-ux-and-js-simplification.md](./ai_chat_transcripts/session-06-control-hub-ux-and-js-simplification.md)

### Purpose & Outcome
- Refined the Control Hub layout into a compact dark-only studio grid (`main.css`), removed unused light/dark theme switching (`theme.js`), and split frontend JavaScript cleanly into `frontend/static/js/main.js` (Control Hub) and `frontend/static/js/mirror.js` (`/mirror` kiosk).
- Replaced redundant 5-second `/api/readings` polling with event-driven change detection inside `keepAlive()`, and renamed variables to clear `camelCase` identifiers.

### Actual Chat Excerpts
- **Student:** *"/unslop i would like an ios 27 front end design"* → *"Looks clean now just adjust the layout of the page so it looks clean without changing the actual looks of it"* → *"now there is way too much empty space"*
- **Student:** *"What would you improve about the current layout"* → *"Full pass"*
- **Student:** *"remove dark mode light mode actually"*
- **Student:** *"i realised my main.js looks too complicated how can i massivly reduce its size while keeping main must have functionality and keeping johnloane (github code style and his notes)"*
  - **AI Response:** Split and dramatically simplified `main.js` and `mirror.js` into flat, readable functions using event-driven readings refreshes.
- **Student:** *"for both main and mirror js use meaningful variable names instead of 1 letter names and use camelcase for it and things like ledStatus ect"*

---

## Session 7 — 27 November 2026: Deep-Dive Security Review Quiz (`backend/auth.py`)
**Full Transcript:** [session-07-auth-security-quiz.md](./ai_chat_transcripts/session-07-auth-security-quiz.md)

### Purpose & Outcome
- Reviewed every function in `backend/auth.py` and tested conceptual understanding through an interactive Q&A covering Bcrypt salting, HMAC-SHA256 tamper protection, constant-time comparison (`hmac.compare_digest`), and session cookies vs JWTs.

### Actual Chat Excerpts
- **Student:** *"Explain my auth.py"* → *"now ask me questions to see if i havve deeper understanding of auth.py"*
- **Student:** *"1: HMAC allows it to be tamper proof so someone cant edit their own session token and is stored locally on browser session and bycrypt for 1 way irreversable hashing so server only checks hash stored on db which stays on db"*
- **Student:** *"to take set amount of time for attackers to be unable to guess based on time / sign the timestamp aswell / Now lets do questions again 1 question for each function to see if i have a deep understanding of this project"*
- **Student:** *"2 different ones as bcrypt auto adds salt to make same passes different / Bcrypt seperates the hashes passwords salt automatically and checked the non salted password with the plain password"*
- **Student:** *"do i have jwt token?"*
  - **AI Response:** Clarified that Mirror Haven uses a lighter HMAC-SHA256 signed session cookie (`username.signature`) rather than a 3-part base64 JWT.

---

## Session 8 — 27 November – 1 December 2026: Final Graphite Dark UI Polish & Reverting Experiments
**Full Transcript:** [session-08-graphite-dark-ui-polish.md](./ai_chat_transcripts/session-08-graphite-dark-ui-polish.md)

### Purpose & Outcome
- Completed a 9-pass visual polish to the **Graphite Dark** hardware-instrument UI (`main.css`, `mirror.css`, physical two-way vanity mirror preview with live clock and amber ring glow).
- Experimented with an `apple-design` fluid-physics rewrite (`fluid.js`), decided it was over-engineered, and reverted cleanly back to the simpler Graphite Dark version while removing mirror orientation switching and tuning rocker switch toggle states.

### Actual Chat Excerpts
- **Student:** *"Ignore all other instructions /unslop"*
- **Student:** *"you did code on fluid.js and other things revert to what it was before using apple-design"*
- **Student:** *"fix the title of the columns it looks off needs to be a bit higher / when i press rocker switch the on or off should be shown which one it is, should look pressed or like in vanity ring light where it switches like a toggle"*
- **Student:** *"remove orientation switching"*

---

## Session 9 — 1 December 2026: Switching to John Loane's AWS Architecture, Brief Audit & Live Cloud Deployment
**Full Transcript:** [session-09-10-aws-deployment-pi-mqtts-and-docs.md](./ai_chat_transcripts/session-09-10-aws-deployment-pi-mqtts-and-docs.md)

### Purpose & Outcome
- Audited the project against John Loane's actual 2026 deployment repos (`iot_sd3a_26/deployment_summary.md` and `sd3a_iot_26_aws`), removed custom bootstrap shell scripts and containerized Nginx, and switched to **host Nginx + Snap Certbot + a 2-service `docker-compose.yml` (`fastapi_app` bound to `127.0.0.1:8000` + `mosquitto` on `8883` TLS)** with root `mosquitto/config/`.
- Audited all code against the **G-CA3 Beta Specification** PDF and fixed the identified security risks: removed hardcoded fallback `SECRET_KEY` and `ADMIN_PASSWORD` from `backend/auth.py`, removed plaintext testing credentials from `README.md`, removed the unused `GET /status={action}` route, and added `secure=request.url.scheme == "https"` on session cookies.
- Installed AWS CLI v2 (`eu-north-1` project), provisioned an Ubuntu 24.04 `t3.micro` EC2 instance (`20 GiB` encrypted `gp3` EBS, IMDSv2 enforced, Security Group opening only `22` admin IP, `80`, `443`, `8883`), verified Name.com DNS (`mirrorhaven.tech` & `www.mirrorhaven.tech`), issued a free Let's Encrypt HTTPS certificate via `certbot --nginx`, generated production Mosquitto `passwd` + TLS `8883` certs, and deployed live at `https://mirrorhaven.tech`.

### Actual Chat Excerpts
- **Student:** *"does john use init_security.sh why do you"* → *"I want everything to be johns way switch it to johns way"*
  - **AI Response:** Fetched John Loane's `deployment_summary.md` and `sd3a_iot_26_aws` from GitHub, deleted custom scripts and `backend/nginx/`, moved Mosquitto config to root `mosquitto/config/`, and simplified `docker-compose.yml` to 2 services behind host Nginx + Snap Certbot.
- **Student:** *"does everything in my code follow this brief"* *(uploaded G-CA3 Beta Specification PDF)*
  - **AI Response:** Identified hardcoded fallback credentials in `backend/auth.py` and `README.md`, unused `GET /status={action}`, empty `docs/`, missing Pi client, and stale `AI_Chat_Log.md`.
- **Student:** *"What do you need to fix secutity wise in auth.py main and readme"* → *"yes fix all"*
- **Student:** *"should we switch to routers like john has?"*
  - **AI Response:** Advised keeping `main.py` flat (matching John's `sd3a_iot_26_aws/main.py`) to avoid unnecessary refactoring risk ahead of the deadline.

---

## Session 10 — 4–5 December 2026: Servo Wiring, Raspberry Pi MQTTS Edge Client (`Step 5B`) & Documentation
**Full Transcript:** [session-09-10-aws-deployment-pi-mqtts-and-docs.md](./ai_chat_transcripts/session-09-10-aws-deployment-pi-mqtts-and-docs.md)

### Purpose & Outcome
- Restored `/docs` in `main.py` (while keeping all `/api/*` and actuator endpoints protected with `401` auth), updated the EC2 Security Group for a changed public IP, and redeployed.
- Added Servo 1 (`GPIO 12`, Pin 32, GND Pin 30) and Servo 2 (`GPIO 13`, Pin 33, GND Pin 34) onto the existing breadboard via an **isolated `5V` bus on Row 26 (`f26–h26` from Pi Pin 4)** so the servos never touch the `3.3V` breadboard rail.
- Built `hardware/hardware.py` and `hardware/pi_client.py`, verified on Windows via `gpiozero` `MockFactory(pin_class=MockPWMPin)`, deployed to `romanpi.local` as a persistent `systemd --user` service (`mirror-haven-pi.service` with `Linger=yes`), and verified live **TLSv1.3 (`TLS_AES_256_GCM_SHA384`)** MQTTS connection to `mirrorhaven.tech:8883`.
- Refactored `hardware/hardware.py` and `hardware/pi_client.py` to match John Loane's simple flat `sensors.py` / `pirbuzzer_mqtt.py` structure, linked the ring light directly to the dual servos (so `auto` PIR motion and light toggles actuate `servo_on`/`servo_off`), and stripped unnecessary comments.
- Authored `docs/architecture.md` (end-to-end Mermaid diagram, 5-layer security-at-rest/in-transit table, MQTT ACL matrix) and generated a pin-accurate Fritzing-style wiring diagram (`docs/fritzing_wiring.png` & `docs/fritzing_wiring.svg`), refined to remove clutter per student review.

### Actual Chat Excerpts
- **Student:** *"put /docs back in before we do anything"*
- **Student:** *"I got my servos, heres my current wiring just add the servos onto existing wiring"* → *"put it simply where does servo 1 connect on breadboard/pi and where does second one connect"*
  - **AI Response:** Mapped Pi Pin 4 (`5V`) → Row `f26`, Servo 1 (`g26`, Pin 30 GND, Pin 32 `GPIO 12`), and Servo 2 (`h26`, Pin 34 GND, Pin 33 `GPIO 13`), isolating `5V` servo power from the `3.3V` rail.
- **Student:** *"make it a lot simpler and also use john loanes code on his github do it as simply as possible but so far everything works, also the ring light is diretly connected to servos, when it turns on auto servos turn on"*
  - **AI Response:** Rewrote `hardware/hardware.py` (`86` lines) and `hardware/pi_client.py` (`214` lines) into flat functions (`on_connect`, `on_message`, `beep`, `press_switch`, `motion_loop`), coupled `set_ring_light()` directly to `servo_on`/`servo_off`, re-verified locally and deployed live to `romanpi.local`.
- **Student:** *"Yes start with docs"* → *"i dont have a fritzing sketch can you make one for me?"* → *"remove unnessesary comments keep it simple and clear"* → *"remove all of these"* *(uploaded 7 cropped diagram elements)*
  - **AI Response:** Created `docs/architecture.md`, stripped redundant comments/docstrings from Python modules, and generated + cleaned `docs/fritzing_wiring.png` & `docs/fritzing_wiring.svg`.
- **Student:** *"Update ai chat log and include the actual chats in each one if you can my lecturer may want to read it"*
  - **AI Response:** Compiled chronological Sessions 1–10 with verified prompts, outcomes, and zero sensitive credentials.
