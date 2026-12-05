# Session 7 — Deep-Dive Security Review Quiz on auth.py (27 Nov 2026)

Back to [AI_Chat_Log.md](../AI_Chat_Log.md)

> Redacted full conversation transcript exported from local Antigravity IDE logs (internal tool JSON and sensitive credentials omitted).

---

### Student (2026-11-27 11:30:11 UTC)

Explain my auth.py

---

### AI Assistant (2026-11-27 11:30:43 UTC)

### The Big Picture (Mental Model)

Think of `auth.py` as the **security desk and bouncer** for Mirror Haven. It has four jobs: scrambling passwords so they can't be stolen in plain text (**one-way blender**), stamping a tamper-proof login cookie (**concert wristband with secret UV ink**), checking that cookie on every protected API call (**the bouncer**), and making sure an admin account exists when the app boots.

---

### Section-by-Section Walkthrough

#### 1. Configuration & Hasher Setup — `auth.py`
- `load_dotenv()` pulls `SECRET_KEY` and admin credentials from your local `.env` file into `os.environ`.
- `SESSION_COOKIE_NAME = "mirror_haven_session"` is the single source of truth for the cookie name shared with `main.py`.
- `PasswordHash((BcryptHasher(),))` sets up `pwdlib` with Bcrypt—a deliberately slow hashing algorithm that automatically generates and embeds a unique random salt per password.

#### 2. Password Hashing — `auth.py`
- `hash_password(password)` runs the plain-text password through Bcrypt before storing it in SQLite (`user.password_hash`). Even if someone steals the `.db` file, they cannot reverse the hash.
- `verify_password(plain_password, hashed_password)` extracts the salt from the stored hash, re-hashes the login attempt, and returns `True`/`False`. Used on `POST /login` in `main.py`.

#### 3. Signed Session Tokens (HMAC-SHA256) — `auth.py`
- `create_session_token(username)` hashes `username` mixed with `SECRET_KEY` using HMAC-SHA256 and returns `f"{username}.{signature}"`. Because only your server knows `SECRET_KEY`, a user can read their username in the cookie, but they **cannot** edit it to `admin.<signature>` without invalidating the stamp.
- `verify_session_token(token)`:
  - Guards against missing/malformed cookies (`if not token or "." not in token`).
  - Splits with `token.rsplit(".", 1)` (from the **right**) so a username containing a dot (e.g., `roman.korol`) still splits cleanly into `("roman.korol", signature)`.
  - Recomputes the expected signature and compares them with `hmac.compare_digest(signature, expected)` instead of `==`. `compare_digest` always takes the same amount of time regardless of where two strings differ, preventing timing attacks.

#### 4. The FastAPI Route Bouncer — `auth.py`
- `get_current_user(request, db)` reads the `mirror_haven_session` cookie, verifies its HMAC signature, and then confirms that user **still exists in SQLite** (so deleting a user immediately kills their old cookie).
- If either check fails, it raises `401 Unauthorized` before the route handler ever runs.
- In `main.py`, you alias this as `CurrentUser = Annotated[User, Depends(get_current_user)]`:
  - **API / polling routes** (`/keep_alive`, `/api/*`, `/status=...`) inject `CurrentUser` → unauthenticated calls get a clean `401` (which your frontend JS catches to redirect to `/login`).
  - **HTML page routes** (``/`` and ``/mirror``) call `verify_session_token` manually instead so unauthenticated browser visits get a `303` redirect to `/login` rather than an error page.

#### 5. Startup Admin Seeder — `auth.py`
- `ensure_admin_user(db)` is idempotent: it checks if `ADMIN_USERNAME` exists in `user`; if not, it hashes `ADMIN_PASSWORD` and inserts the row. Called during app startup in `lifespan` (`main.py`) and when attributing incoming MQTT sensor readings to a user (`main.py`).

---

### How Does This Break? (3 Real Seams to Watch Before Step 5 Deployment)

1. **Silent insecure fallbacks (`L15`, `L70`)**: If `.env` isn't loaded in Docker/AWS, `os.getenv` silently falls back to `"hope we don't use this in production"` and `"[REDACTED]"` — and that default password is also sitting in your committed Python source code (worth cleaning up given the zero-mark credential guardrail).
2. **No server-side expiry inside the token (`L28-L45`)**: `max_age=86400` in `main.py` only asks the *browser* to delete the cookie after 24 hours. Because the token itself is just `username.signature` with no timestamp, a stolen token stays valid forever until `SECRET_KEY` changes (even after `/logout`).
3. **Cookie transport over HTTPS**: Once Nginx serves `https://mirrorhaven.tech` in Step 5, `set_cookie` in `main.py` doesn't yet pass `secure=True`, meaning a browser could send the cookie if an HTTP downgrade ever occurred.

---

### Quick Check (Spot-the-Edge-Case)

Look at `verify_session_token`:
Suppose Roman clicks **Sign Out** (`/logout`) on a shared lab PC, and `main.py` runs `response.delete_cookie(SESSION_COOKIE_NAME)`. If someone copied his `mirror_haven_session` cookie string out of DevTools *before* he logged out and sends it with `curl` 3 days later, **what will `get_current_user` return—and why?**

---

### Student (2026-11-27 11:36:13 UTC)

now ask me questions to see if i havve deeper understanding of auth.py

---

### AI Assistant (2026-11-27 11:36:13 UTC)

Let’s put your understanding of `auth.py` under a stress test. Answer in your own words (short bullets are fine) — no peeking at the explanation above:

1. **Crypto Design Choice (`L18` vs `L30-L32`)**
   You use **Bcrypt** for passwords and **HMAC-SHA256** for session cookies. Why not use SHA-256 for passwords too, or Bcrypt for every cookie check on `/keep_alive`?

2. **String Parsing Seam (`L39`)**
   In `verify_session_token`, you wrote `token.rsplit(".", 1)`. What specifically goes wrong if you change that to `token.split(".", 1)` or `token.split(".")`?

3. **Two-Step Bouncer (`L51-L64`)**
   Once `verify_session_token(token)` succeeds, you *already* mathematically proved the cookie wasn't forged. Why does `get_current_user` still run a SQLite query (`db.scalar(select(User)...)`) on line 58 instead of just trusting the username?

4. **Spot-the-Bug — Demo Day Gotcha (`L66-L81`)**
   Imagine Mirror Haven has been running on AWS for a week with your SQLite volume mounted. Right before your lecturer demo, you edit `.env` to change `ADMIN_PASSWORD` to a stronger password and restart the container. You go to `/login` and type the **new** password. **What happens, and why?**

5. **Stateless Token Edge Case (`L28-L45`)**
   Two sub-questions:
   - **5a)** If someone steals your `mirror_haven_session` cookie before you click `/logout` and replays it 3 days later with `curl`, does `get_current_user` allow or block them — and why?
   - **5b)** What is the *fastest* way to instantly kick out **every** logged-in user (including that stolen cookie) without touching the database?

Hit me with your answers and we’ll see which seams are rock-solid and which ones need tightening.

---

### Student (2026-11-27 11:44:21 UTC)

1: HMAC allows it to be tamper proof so someone cant edit their own session token and is stored locally on browser session and bycrypt for 1 way irreversable hashing so server only checks hash stored on db which stays on db
2: if a user has . in their username
3: makes sure the session is not expxired and is valid@[c:\IoT Development\iot_ica_roman_korol\backend\auth.py:L58] also i want to ask does my sqlite db store the session in db?
4: idk
5: It will allow them as i dont have anything stopping other users stealing session key and to kick out every logged in user just force a 401 not authorized exception and ask to reloginn?

---

### AI Assistant (2026-11-27 11:44:22 UTC)

That quiz did its job—you nailed the core intuition on tamper-proofing and `rsplit`, and exposed **three exact seams** that are worth locking in before your AWS deployment and viva/demo.

---

### Grading Your Answers

#### 1. Bcrypt vs. HMAC-SHA256 — **Halfway there (missing the *speed* tradeoff)**
You correctly separated their jobs (tamper-proof cookie vs. one-way DB password). The key insight you missed: **SHA-256 is also one-way**, so why not use it for passwords?
- **Passwords need to be *slow* (Bcrypt)**: If your SQLite file leaks, an attacker tests guesses offline on a GPU. Plain SHA-256 can be brute-forced at **billions of guesses/second**; Bcrypt is intentionally sluggish (tens/hundreds of milliseconds) and adds a random **salt** per user so two identical passwords get completely different hashes.
- **Session cookies need to be *fast* (HMAC-SHA256)**: Your dashboard polls `/keep_alive` **every second**. Running Bcrypt on every single request would cook your server CPU; HMAC-SHA256 verifies in microseconds and can't be brute-forced anyway because `SECRET_KEY` is high-entropy and never leaves the server.

#### 2. `rsplit(".", 1)` — **Spot on**
If a username is `roman.korol`:
- `split(".", 1)` splits at the **first** dot → `("roman", "korol.<sig>")` → signature check always fails.
- `split(".")` returns 3 items → crashes with `ValueError: too many values to unpack` (`500` error).
- `rsplit(".", 1)` splits once from the **right**, and a hex digest never contains dots.

#### 3. Line 58 & Your Question: *"Does my SQLite DB store the session?"* — **Big insight here!**
- **Answer to your question: No.** Your SQLite DB only has two tables (`user` and `reading`). It does **not** store sessions at all—this is called **stateless authentication** (all proof lives inside the signed cookie on the browser).
- Because there is no session table, `L58` is **not** checking session expiry. It does two things instead:
  1. Confirms the **user still exists** in SQLite (so if you delete an account, their old cookie stops working immediately).
  2. Loads the full `User` row (`id`, `username`, `email`, etc.) to hand to your route handler.

#### 4. Demo-Day `ADMIN_PASSWORD` Gotcha — **Walkthrough of `L71-L81`**
Look closely at the `if` condition:
```python
user = db.scalar(select(User).where(User.username == username))
if not user:
    # hashes ADMIN_PASSWORD and inserts the new row
return user
```
Because `"roman"` **already exists** in your persisted SQLite volume, `if not user:` is `False`—it skips the block completely and never updates `password_hash`.
- **Result**: Your **new** `.env` password fails with `401 Invalid username or password`, while the **old** password from a week ago still works. Classic demo-day trap!

#### 5. Stolen Cookie & Global Logout — **5a Right, 5b Needs the Clean Seam**
- **5a (Correct)**: It **allows** the attacker. This connects directly to #3: because SQLite doesn't track sessions and the token has no expiry timestamp inside it, `/logout` only wipes the cookie from *that* browser—the server has no idea the user logged out.
- **5b (The real kill switch)**: Throwing a manual `401` in code would lock everyone out permanently until you edit code again. Instead, **change `SECRET_KEY` in `.env` and restart the container**. Because every cookie is verified against `SECRET_KEY` (`L40-L43`), changing the "secret UV ink" immediately invalidates every single existing wristband—attacker included—and normal `/login` works right away with zero code or DB edits.

---

### 2-Question Follow-Up (Lock It In)

1. In `auth.py`, why did you write `hmac.compare_digest(signature, expected)` instead of simply `if signature == expected:`?
2. If you *wanted* your stateless session cookie to expire on the **server side** after 24 hours—still without creating a sessions table in SQLite—what extra piece of data would you need to bake into `create_session_token` before signing it?

---

### Student (2026-11-27 11:50:19 UTC)

to take set amount of time for attackers to be unable to guess based on time
sign the timestamp aswell

Now lets do questions again 1 question for each function to see if i have a deep understanding of this project

---

### AI Assistant (2026-11-27 11:50:19 UTC)

Nailed both:
- `hmac.compare_digest` runs in constant time so attackers can't guess the signature byte-by-byte via timing.
- Signing the timestamp alongside the username prevents anyone from editing their expiry date without breaking the HMAC (that's the exact core mechanism behind JWTs).

---

### Round 2: One Deep Question Per Function in `auth.py`

1. **`hash_password` (`L20-L22`)**
   If you call `hash_password("[REDACTED]")` twice in a row, do you get the **same** hash string or **two different** ones—and why?

2. **`verify_password` (`L24-L26`)**
   You don't have a separate `salt` column in your `User` table in `models.py`. So if two hashes of the same password look different, how does `verify_password` still know a login password is correct?

3. **`create_session_token` (`L28-L33`)**
   Why do you call `.encode()` on `SECRET_KEY` and `username` inside `hmac.new(...)`, and what does `.hexdigest()` convert the output into so it can live safely inside an HTTP cookie?

4. **`verify_session_token` (`L35-L45`)**
   Why does `verify_session_token` return `None` when a token is invalid instead of raising `HTTPException(401)` itself? (Hint: compare how `/` and `/mirror` use it vs. how `/keep_alive` uses `get_current_user` in `main.py`.)

5. **`get_current_user` (`L47-L64`)**
   On `/keep_alive`, you never call `get_current_user(request, db)` yourself—you only write `_current_user: CurrentUser`. **Who calls it, where does `db` come from (and get closed), and what does your frontend JS do the instant `get_current_user` raises `401`?**

6. **`ensure_admin_user` (`L66-L81`)**
   In `main.py`, `record_sensor_reading` calls `ensure_admin_user(db)` whenever the Pi publishes a PIR/LED event over MQTT. Why does a hardware sensor reading need a `User` at all, and what does `db.refresh(user)` on `L80` actually do right after `db.commit()`?

---

### Student (2026-11-27 12:00:40 UTC)

2 different ones as bcrypt auto adds salt to make same passes different
Bcrypt seperates the hashes passwords salt automatically and checked the non salted password with the plain password
.encode uses the secret key hsha256 and user to turn it into a token, and hexdigest turns it into a shorted hexcode to live in the http cookie
Im not sure for q 4 or q5 or 6

---

### AI Assistant (2026-11-27 12:00:52 UTC)

Nice work—your crypto instincts on #1–#3 are solid, with two small refinements, and #4–#6 are the exact wiring seams that connect `auth.py` to the rest of your app.

---

### Feedback on #1–#3

1. **`hash_password` — Spot on.** Two different hashes because Bcrypt generates a fresh random salt every time.
2. **`verify_password` — Close, watch one key detail:**
   Bcrypt is **one-way**, so it can *never* pull a "non-salted password" back out of the hash. Instead, the stored string embeds the salt right at the front (`$2b$12$<salt><hash>`). `verify_password` pulls out that salt, **re-hashes the plain-text login password with that exact same salt**, and checks if the two final hashes match.
3. **`create_session_token` — Half right, sharpen `.encode()`:**
   `.encode()` doesn't do the hashing—it just converts Python text (`str`) into raw **UTF-8 `bytes`**, because `hmac.new(...)` only accepts bytes (without `.encode()`, Python raises a `TypeError`). Your `.hexdigest()` answer is right: it turns the 32 raw binary bytes into a clean 64-character hex string (`0-9`, `a-f`) that safely fits in an HTTP cookie with no dots or weird symbols.

---

### The Wiring Seams (#4–#6)

#### 4. `verify_session_token` — Why return `None` instead of raising `401`?
**Mental model: UV scanner vs. bouncer.**
`verify_session_token` is just the UV light that scans the wristband—it only says *"valid username"* or `None`. Letting the **caller** decide what to do makes it reusable in two completely different ways in `main.py`:
- **Browser HTML pages** (``/`` and ``/mirror``) see `None` and smoothly **redirect** you to `/login` (`303 See Other`).
- **API / polling routes** (`/keep_alive`, `/api/*`) go through `get_current_user`, which turns `None` into a **`401 Unauthorized`** response instead.

#### 5. `get_current_user` — Who calls it, where does `db` come from, and what does JS do?
- **Who calls it:** FastAPI itself. Because `CurrentUser = Annotated[User, Depends(get_current_user)]` (`main.py#L109`), FastAPI runs `get_current_user` automatically *before* `/keep_alive` executes.
- **Where `db` comes from & closes:** `get_current_user` asks FastAPI for `Depends(get_db)` (`database.py#L22-L24`). Think of `yield db` like **borrowing a library key**: FastAPI opens `SessionLocal()`, hands `db` to `get_current_user`, and when the request finishes (even if `401` is raised), the `with` block exits and closes the SQLite session automatically.
- **What `main.js` does on `401`:** Look at `main.js#L132`:
  ```js
  if (response.status === 401) return window.location.assign('/login');
  ```
  The `return` stops the 1-second `setTimeout(keepAlive, 1000)` loop immediately and sends the browser straight to `/login`.

#### 6. `ensure_admin_user` — Why do Pi readings need a `User`, and what does `db.refresh(user)` do?
- **Why a `User` is needed:** In `models.py#L32`, `Reading.user_id` is a `ForeignKey("user.id")` with `nullable=False`. SQLite rejects any sensor reading that isn't linked to a real user row. Since an MQTT packet from the Pi has no browser login cookie, `record_sensor_reading` grabs the admin account and stamps `user_id=admin.id`.
- **What `db.refresh(user)` (`auth.py#L80`) does:** Before `db.commit()`, the brand-new Python `User` object doesn't know its database `id` yet (`user.id` is `None`) because SQLite generates that auto-incrementing number on insert. `db.refresh(user)` reads the saved row back from SQLite so `user.id` (e.g. `1`) is populated right away when callers read `admin.id`.

---

### Quick Lock-In Check (30 seconds)
If you want to make #4–#6 stick, try answering these two in one sentence each (or tell me which file you want to grill next, e.g. `main.py` or `analytics.py`):
1. If you deleted `db.refresh(user)` on `L80`, what would `admin.id` be right after the very first boot insert—and which column in `Reading` would complain?
2. Why would using `CurrentUser` (`Depends(get_current_user)`) directly on `GET /` give a worse UX than calling `verify_session_token` manually?

---

### Student (2026-11-27 12:15:53 UTC)

do i have jwt token?

---

### AI Assistant (2026-11-27 12:15:57 UTC)

**No** — you do **not** use a JWT. You have no JWT library installed in `pyproject.toml`.

Instead, `auth.py` uses a **custom HMAC-SHA256 signed session cookie** built purely with Python's standard library (`hmac` + `hashlib`), stored in an `HttpOnly`, `SameSite=lax` browser cookie (`main.py#L177-L183`).

### Your Token vs. a JWT (Same Core Math, Simpler Format)

| | Your Signed Cookie (`auth.py`) | Standard JWT (`PyJWT`) |
| :--- | :--- | :--- |
| **Format** | `username.<hmac_hex>` (2 parts) | `header.payload.signature` (3 Base64 parts) |
| **Crypto** | HMAC-SHA256 with `SECRET_KEY` | Usually the exact same HMAC-SHA256 (`HS256`) |
| **Expiry check** | Browser cookie `max_age=86400` only | Signed `exp` timestamp inside the JSON payload |
| **Extra library** | None (built-in Python) | `pyjwt` / `python-jose` |

For a single FastAPI + Jinja2 web app like Mirror Haven, an **`HttpOnly` signed cookie** is actually a great fit (and safer against XSS than stuffing a JWT into `localStorage`). The only thing a JWT gives you out of the box that you don't have yet is that **server-verified expiry timestamp**—which you could add directly to `create_session_token` in ~5 lines if you ever want to.

---
