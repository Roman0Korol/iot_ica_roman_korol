
'use strict';

const SESSION_TIMEOUT_MS = 60000;
const WEATHER_REFRESH_MS = 10 * 60 * 1000;
const WEATHER_ICONS = new Set([
  'sun', 'moon', 'cloud', 'cloud-sun', 'cloud-moon',
  'fog', 'drizzle', 'rain', 'snow', 'storm',
]);

const mirrorState = {
  pirStatus: false,
  buzzerStatus: false,
  lastMotionAt: 0,
  lastSeenTimestamp: null,
  lastMotionCount: null,
  initialized: false,
};

function getElement(elementId) {
  return document.getElementById(elementId);
}

function setStatusBadge(elementId, stateName, labelText) {
  const statusBadge = getElement(elementId);
  if (statusBadge) {
    statusBadge.dataset.state = stateName;
    statusBadge.textContent = labelText;
  }
}

function parseUtcMs(isoTimestamp) {
  if (!isoTimestamp) return 0;
  const utcString = /([zZ]|[+-]\d{2}:?\d{2})$/.test(isoTimestamp)
    ? isoTimestamp
    : `${isoTimestamp}Z`;
  const parsedMs = Date.parse(utcString);
  return Number.isNaN(parsedMs) ? 0 : parsedMs;
}

function isSessionActive() {
  return mirrorState.pirStatus
    || (mirrorState.lastMotionAt > 0 && Date.now() - mirrorState.lastMotionAt <= SESSION_TIMEOUT_MS);
}

function formatDuration(durationSeconds) {
  const totalSeconds = Math.round(Number(durationSeconds) || 0);
  if (totalSeconds < 60) return `${totalSeconds}s`;
  const minutes = Math.floor(totalSeconds / 60);
  const remainingSeconds = String(totalSeconds % 60).padStart(2, '0');
  return `${minutes}m ${remainingSeconds}s`;
}

function updateClockAndIdle() {
  const currentTime = new Date();
  const currentHour = currentTime.getHours();
  const sessionActive = isSessionActive();

  document.querySelector('[data-clock="hh"]').textContent = String(currentHour).padStart(2, '0');
  document.querySelector('[data-clock="mm"]').textContent = String(currentTime.getMinutes()).padStart(2, '0');
  getElement('mirror-date').textContent = currentTime.toLocaleDateString('en-IE', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  });

  const greetingText = currentHour < 12 ? 'Good morning' : currentHour < 18 ? 'Good afternoon' : 'Good evening';
  const rawUsername = document.body.dataset.username || '';
  const displayName = rawUsername ? rawUsername[0].toUpperCase() + rawUsername.slice(1) : '';
  const greetingHeading = getElement('mirror-greeting');
  greetingHeading.textContent = sessionActive && displayName
    ? `${greetingText}, ${displayName}`
    : greetingText;
  greetingHeading.classList.toggle('is-present', sessionActive);

  if (mirrorState.initialized) {
    setStatusBadge('pir-status', sessionActive ? 'motion' : 'standby', sessionActive ? 'Motion' : 'Standby');
    // Burn-in care: fade display after 60s without motion (never while alarming)
    const isIdle = !sessionActive && !mirrorState.buzzerStatus;
    document.body.classList.toggle('is-idle', isIdle);
  }
}

/* ---------- 1s /keep_alive heartbeat ---------- */
async function keepAlive() {
  try {
    const response = await fetch('/keep_alive', { cache: 'no-store' });
    if (response.status === 401) return window.location.assign('/login');
    if (!response.ok) throw new Error(response.status);

    const statusData = await response.json();
    const analytics = statusData.analytics || {};
    const piStatus = Boolean(statusData.pi_online);
    const ledStatus = Boolean(statusData.led);
    const ledMode = statusData.led_mode === 'auto' ? 'Auto' : 'Manual';
    const seenTimestamp = analytics.last_seen_timestamp ?? null;
    const motionCount = Number(analytics.total_motion_events ?? 0);

    mirrorState.pirStatus = Boolean(statusData.pir);
    mirrorState.buzzerStatus = Boolean(statusData.buzzer);

    if (!mirrorState.initialized) {
      mirrorState.initialized = true;
      if (mirrorState.pirStatus) {
        mirrorState.lastMotionAt = Date.now();
      } else {
        const seenMs = parseUtcMs(seenTimestamp);
        if (seenMs > 0) {
          const ageMs = Math.max(0, Date.now() - seenMs);
          if (ageMs <= SESSION_TIMEOUT_MS) {
            mirrorState.lastMotionAt = Date.now() - ageMs;
          }
        }
      }
    } else if (
      mirrorState.pirStatus
      || (seenTimestamp && seenTimestamp !== mirrorState.lastSeenTimestamp)
      || motionCount > mirrorState.lastMotionCount
    ) {
      mirrorState.lastMotionAt = Date.now();
    }

    mirrorState.lastSeenTimestamp = seenTimestamp;
    mirrorState.lastMotionCount = motionCount;

    getElement('mirror-alarm-banner').classList.toggle('d-none', !mirrorState.buzzerStatus);
    getElement('analytics-session').textContent = formatDuration(analytics.active_session_seconds);
    getElement('analytics-motion').textContent = String(motionCount);
    getElement('analytics-latency').textContent = analytics.last_alarm_latency_seconds == null
      ? '--'
      : `${Number(analytics.last_alarm_latency_seconds).toFixed(1)}s`;

    setStatusBadge('pi-status', piStatus ? 'online' : 'offline', piStatus ? 'Online' : 'Offline');
    setStatusBadge('led-status', ledStatus ? 'on' : 'off', `${ledStatus ? 'On' : 'Off'} · ${ledMode}`);
    updateClockAndIdle();
  } catch {
    setStatusBadge('pi-status', 'offline', 'Offline');
  }
  setTimeout(keepAlive, 1000);
}

/* ---------- Open-Meteo weather (GET /api/weather, every 10 min) ---------- */
async function loadWeather() {
  const weatherSection = getElement('mirror-weather');
  try {
    const response = await fetch('/api/weather', { cache: 'no-store' });
    if (response.status === 401) return window.location.assign('/login');
    if (!response.ok) throw new Error(response.status);

    const weatherData = await response.json();
    const getIconHref = (iconName) => `#wi-${WEATHER_ICONS.has(iconName) ? iconName : 'cloud'}`;
    const formatDegrees = (tempValue) => `${Math.round(Number(tempValue))}°`;

    getElement('weather-icon').setAttribute('href', getIconHref(weatherData.icon));
    getElement('weather-temp').textContent = formatDegrees(weatherData.temperature);
    getElement('weather-label').textContent = weatherData.label;
    getElement('weather-hilo').textContent = `H ${formatDegrees(weatherData.high)} · L ${formatDegrees(weatherData.low)}`;
    getElement('weather-feels').textContent = `Feels ${formatDegrees(weatherData.feels_like)}`;
    getElement('weather-city').textContent = weatherData.city;

    const svgNamespace = 'http://www.w3.org/2000/svg';
    const hourlyItems = (weatherData.hourly || []).map((forecastHour) => {
      const listItem = document.createElement('li');
      listItem.className = 'w-hour';
      listItem.title = forecastHour.label;

      const hourTime = document.createElement('span');
      hourTime.className = 'w-hour-time';
      hourTime.textContent = forecastHour.time;

      const iconSvg = document.createElementNS(svgNamespace, 'svg');
      iconSvg.setAttribute('class', 'm-icon');
      const iconUse = document.createElementNS(svgNamespace, 'use');
      iconUse.setAttribute('href', getIconHref(forecastHour.icon));
      iconSvg.append(iconUse);

      const hourTemp = document.createElement('span');
      hourTemp.className = 'w-hour-temp';
      hourTemp.textContent = formatDegrees(forecastHour.temperature);

      listItem.append(hourTime, iconSvg, hourTemp);
      return listItem;
    });

    getElement('weather-hourly').replaceChildren(...hourlyItems);
    weatherSection.classList.toggle('is-stale', Boolean(weatherData.stale));
    weatherSection.hidden = false;
  } catch {
    // Keep last good forecast or stay hidden on initial failure
  }
  setTimeout(loadWeather, WEATHER_REFRESH_MS);
}

/* ---------- Boot ---------- */
document.addEventListener('DOMContentLoaded', () => {
  updateClockAndIdle();
  setInterval(updateClockAndIdle, 1000);
  keepAlive();
  loadWeather();
});
