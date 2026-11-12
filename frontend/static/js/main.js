/* =====================================================================
   Mirror Haven — shared client script
   Loaded by index.html (Control Dashboard) and mirror.html (Kiosk).
   Every DOM write is null-safe, so each page only updates the IDs it has.
   ===================================================================== */
'use strict';

const POLL_MS = 1000;      // /keep_alive heartbeat
const READINGS_MS = 5000;  // /api/readings activity table refresh

let polling = true;

/* ---------- Tiny DOM helpers ---------- */
const $ = (id) => document.getElementById(id);

function setText(id, text) {
  const el = $(id);
  if (el) el.textContent = text;
}

// Status pill contract: CSS colours the dot from data-state.
function setStatus(id, state, text) {
  const el = $(id);
  if (!el) return;
  el.dataset.state = state;
  el.textContent = text;
}

function capitalize(word) {
  return word ? word.charAt(0).toUpperCase() + word.slice(1) : '';
}

/* ---------- Formatting (mirrors the Jinja macros) ---------- */
function formatDuration(seconds) {
  const total = Math.round(Number(seconds) || 0);
  if (total < 60) return `${total}s`;
  const mins = Math.floor(total / 60);
  const secs = String(total % 60).padStart(2, '0');
  return `${mins}m ${secs}s`;
}

// SQLite drops the timezone, so a naive ISO string is really UTC.
function parseTimestamp(value) {
  if (!value) return null;
  const iso = /([zZ]|[+-]\d{2}:?\d{2})$/.test(value) ? value : `${value}Z`;
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? null : date;
}

function formatClock(date) {
  return date.toLocaleTimeString('en-IE', {
    hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
  });
}

function formatStamp(date) {
  if (!date) return '--';
  const day = date.toLocaleDateString('en-IE', { day: '2-digit', month: 'short' });
  return `${day}, ${formatClock(date)}`;
}

function describeReading(sensor, value) {
  const active = Number(value) >= 1;
  switch (sensor) {
    case 'pir': return active ? 'Motion' : 'Standby';
    case 'buzzer': return active ? 'Alarm' : 'Silent';
    case 'led':
    case 'switch': return active ? 'On' : 'Off';
    default: return String(value);
  }
}

/* ---------- Render /keep_alive state ---------- */
// Which segment should look pressed — always taken from server truth.
const ACTIVE_ACTION = {
  led: (d) => (d.led_mode === 'auto' ? 'auto' : d.led ? 'on' : 'off'),
  switch: (d) => (d.switch ? 'on' : 'off'),
  buzzer: (d) => (d.buzzer ? 'alarm' : 'off'),
};

function renderSegments(data) {
  document.querySelectorAll('.segmented[data-device]').forEach((group) => {
    const pick = ACTIVE_ACTION[group.dataset.device];
    if (!pick) return;
    const active = pick(data);
    group.querySelectorAll('button[data-action]').forEach((btn) => {
      btn.setAttribute('aria-pressed', String(btn.dataset.action === active));
    });
  });
}

function renderAnalytics(a) {
  setText('analytics-motion', String(a.total_motion_events ?? 0));
  setText('analytics-session', formatDuration(a.active_session_seconds));
  setText(
    'analytics-latency',
    a.last_alarm_latency_seconds == null
      ? '--'
      : `${Number(a.last_alarm_latency_seconds).toFixed(1)}s`,
  );
  const seen = parseTimestamp(a.last_seen_timestamp);
  setText('analytics-last-seen', seen ? formatClock(seen) : '--');
}

const IDLE_MS = 60000;  // fade the glass after 60s without motion
const mirror = { present: false, alarm: false, lastMotionAt: Date.now() };

function timeOfDayGreeting(hour) {
  if (hour < 12) return 'Good morning';
  if (hour < 18) return 'Good afternoon';
  return 'Good evening';
}

function renderGreeting() {
  const el = $('mirror-greeting');
  if (!el) return;
  const greeting = timeOfDayGreeting(new Date().getHours());
  const name = capitalize(document.body.dataset.username || '');
  el.textContent = mirror.present && name ? `${greeting}, ${name}` : greeting;
  el.classList.toggle('is-present', mirror.present);
}

// Burn-in care: dim everything except the clock when nobody is there.
// Never dim while the wake-up alarm is ringing.
function updateIdle() {
  const idle = !mirror.present && !mirror.alarm && Date.now() - mirror.lastMotionAt > IDLE_MS;
  document.body.classList.toggle('is-idle', idle);
}

function renderMirror(data) {
  if (!$('mirror-clock')) return;  // dashboard page: nothing to do

  mirror.present = Boolean(data.pir);
  mirror.alarm = Boolean(data.buzzer);
  if (mirror.present) mirror.lastMotionAt = Date.now();

  const banner = $('mirror-alarm-banner');
  if (banner) banner.classList.toggle('d-none', !mirror.alarm);

  renderGreeting();
  updateIdle();
}

function renderState(data) {
  setStatus('hub-status', 'online', 'Online');
  setStatus('pi-status', data.pi_online ? 'online' : 'offline', data.pi_online ? 'Online' : 'Offline');
  setStatus('pir-status', data.pir ? 'motion' : 'standby', data.pir ? 'Motion' : 'Standby');

  const mode = data.led_mode === 'auto' ? 'Auto' : 'Manual';
  setStatus('led-status', data.led ? 'on' : 'off', `${data.led ? 'On' : 'Off'} · ${mode}`);
  setStatus('switch-status', data.switch ? 'on' : 'off', data.switch ? 'On' : 'Off');
  setStatus('buzzer-status', data.buzzer ? 'alarm' : 'silent', data.buzzer ? 'Alarming' : 'Silent');

  renderSegments(data);
  renderAnalytics(data.analytics || {});
  renderMirror(data);
}

function goToLogin() {
  polling = false;
  window.location.assign('/login');
}

/* ---------- 1s heartbeat (setTimeout chain = no overlapping requests) ---------- */
async function pollKeepAlive() {
  try {
    const res = await fetch('/keep_alive', { cache: 'no-store', headers: { Accept: 'application/json' } });
    if (res.status === 401) return goToLogin();
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    renderState(await res.json());
  } catch (err) {
    console.warn('[keep_alive]', err);
    setStatus('hub-status', 'offline', 'Offline');
  } finally {
    if (polling) setTimeout(pollKeepAlive, POLL_MS);
  }
}

/* ---------- Activity table (textContent only = XSS-safe) ---------- */
function makeCell(text, className = '') {
  const td = document.createElement('td');
  td.textContent = text;
  if (className) td.className = className;
  return td;
}

function buildReadingRow(reading) {
  const tr = document.createElement('tr');

  const chipCell = document.createElement('td');
  const chip = document.createElement('span');
  chip.className = 'sensor-chip';
  chip.textContent = reading.sensor;
  chipCell.append(chip);

  tr.append(
    makeCell(`#${reading.id}`, 'ps-4 text-muted-mh'),
    chipCell,
    makeCell(describeReading(reading.sensor, reading.content), 'fw-medium'),
    makeCell(formatStamp(parseTimestamp(reading.date_timestamp)), 'pe-4 text-end text-muted-mh'),
  );
  return tr;
}

function buildEmptyRow() {
  const tr = document.createElement('tr');
  const td = makeCell('No telemetry yet. Use a control above to log the first event.', 'text-center text-muted-mh py-5');
  td.colSpan = 4;
  tr.append(td);
  return tr;
}

async function loadReadings() {
  const body = $('readings-body');
  if (!body) return;
  try {
    const res = await fetch('/api/readings?limit=20', { cache: 'no-store', headers: { Accept: 'application/json' } });
    if (res.status === 401) return goToLogin();
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const readings = await res.json();
    body.replaceChildren(...(readings.length ? readings.map(buildReadingRow) : [buildEmptyRow()]));
  } catch (err) {
    console.warn('[readings]', err);
  }
}

async function readingsLoop() {
  await loadReadings();
  if (polling && $('readings-body')) setTimeout(readingsLoop, READINGS_MS);
}

/* ---------- Actuator commands: POST /actuators/{device}/{action} ---------- */
async function sendCommand(device, action) {
  const group = document.querySelector(`.segmented[data-device="${device}"]`);
  group?.classList.remove('is-error');
  group?.classList.add('is-busy');
  group?.setAttribute('aria-busy', 'true');

  try {
    const res = await fetch(`/actuators/${encodeURIComponent(device)}/${encodeURIComponent(action)}`, {
      method: 'POST',
      headers: { Accept: 'application/json' },
    });
    if (res.status === 401) return goToLogin();
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    renderState(await res.json());
    loadReadings();
  } catch (err) {
    console.error(`[sendCommand] ${device}/${action}`, err);
    if (group) {
      group.classList.add('is-error');
      setTimeout(() => group.classList.remove('is-error'), 1200);
    }
  } finally {
    group?.classList.remove('is-busy');
    group?.removeAttribute('aria-busy');
  }
}

/* ---------- Mirror kiosk clock (local, no network) ---------- */
function tickClock() {
  const now = new Date();
  const clock = $('mirror-clock');
  if (clock) {
    const hh = clock.querySelector('[data-clock="hh"]');
    const mm = clock.querySelector('[data-clock="mm"]');
    if (hh) hh.textContent = String(now.getHours()).padStart(2, '0');
    if (mm) mm.textContent = String(now.getMinutes()).padStart(2, '0');
  }
  setText('mirror-date', now.toLocaleDateString('en-IE', { weekday: 'long', day: 'numeric', month: 'long' }));
  renderGreeting();
  updateIdle();
}

/* ---------- Mirror weather: GET /api/weather (server caches Open-Meteo for 10 min) ---------- */
const WEATHER_MS = 10 * 60 * 1000;
const WEATHER_ICONS = new Set([
  'sun', 'moon', 'cloud', 'cloud-sun', 'cloud-moon', 'fog', 'drizzle', 'rain', 'snow', 'storm',
]);

const degrees = (value) => `${Math.round(Number(value))}°`;

function iconHref(icon) {
  return `#wi-${WEATHER_ICONS.has(icon) ? icon : 'cloud'}`;
}

function buildHour(hour) {
  const li = document.createElement('li');
  li.className = 'w-hour';

  const time = document.createElement('span');
  time.className = 'w-hour-time';
  time.textContent = hour.time;

  const svgNS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('class', 'm-icon');
  svg.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS(svgNS, 'use');
  use.setAttribute('href', iconHref(hour.icon));
  svg.append(use);

  const temp = document.createElement('span');
  temp.className = 'w-hour-temp';
  temp.textContent = degrees(hour.temperature);

  li.title = hour.label;
  li.append(time, svg, temp);
  return li;
}

function renderWeather(w) {
  const box = $('mirror-weather');
  if (!box) return;
  $('weather-icon')?.setAttribute('href', iconHref(w.icon));
  setText('weather-temp', degrees(w.temperature));
  setText('weather-label', w.label);
  setText('weather-hilo', `H ${degrees(w.high)} · L ${degrees(w.low)}`);
  setText('weather-feels', `Feels ${degrees(w.feels_like)}`);
  setText('weather-city', w.city);
  $('weather-hourly')?.replaceChildren(...(w.hourly || []).map(buildHour));
  box.classList.toggle('is-stale', Boolean(w.stale));
  box.hidden = false;
}

async function loadWeather() {
  const box = $('mirror-weather');
  if (!box) return;
  try {
    const res = await fetch('/api/weather', { cache: 'no-store', headers: { Accept: 'application/json' } });
    if (res.status === 401) return goToLogin();
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    renderWeather(await res.json());
  } catch (err) {
    // Quiet failure: keep the last good forecast, or stay hidden if none yet.
    console.warn('[weather]', err);
  } finally {
    if (polling) setTimeout(loadWeather, WEATHER_MS);
  }
}

/* ---------- Mirror orientation toggle (landscape / portrait) ---------- */
const ORIENTATION_KEY = 'mh-mirror-orientation';

function applyOrientation(mode) {
  const portrait = mode === 'portrait';
  document.body.classList.toggle('is-portrait', portrait);
  const btn = $('mirror-rotate');
  if (btn) {
    btn.textContent = portrait ? 'Landscape' : 'Portrait';
    btn.setAttribute('aria-pressed', String(portrait));
  }
}

function initOrientation() {
  const btn = $('mirror-rotate');
  if (!btn) return;
  applyOrientation(localStorage.getItem(ORIENTATION_KEY) || 'landscape');
  btn.addEventListener('click', () => {
    const next = document.body.classList.contains('is-portrait') ? 'landscape' : 'portrait';
    localStorage.setItem(ORIENTATION_KEY, next);
    applyOrientation(next);
  });
}

/* ---------- Boot ---------- */
document.addEventListener('DOMContentLoaded', () => {
  if ($('mirror-clock')) {
    initOrientation();
    tickClock();
    setInterval(tickClock, 1000);
    loadWeather();
  }
  pollKeepAlive();
  readingsLoop();
});
