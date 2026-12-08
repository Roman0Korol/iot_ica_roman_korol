'use strict';

const SENSOR_LABELS = {
  pir: 'PIR sensor',
  led: 'Ring light',
  switch: 'Rocker switch',
  buzzer: 'Wake-up alarm',
};

let lastEventKey = '';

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

function formatClockTime(isoTimestamp) {
  if (!isoTimestamp) return '';
  const utcString = /([zZ]|[+-]\d{2}:?\d{2})$/.test(isoTimestamp) ? isoTimestamp : `${isoTimestamp}Z`;
  const parsedDate = new Date(utcString);
  return Number.isNaN(parsedDate.getTime())
    ? ''
    : parsedDate.toLocaleTimeString('en-IE', { hour12: false });
}

function formatDuration(durationSeconds) {
  const totalSeconds = Math.round(Number(durationSeconds) || 0);
  if (totalSeconds < 60) return `${totalSeconds}s`;
  const minutes = Math.floor(totalSeconds / 60);
  const remainingSeconds = String(totalSeconds % 60).padStart(2, '0');
  return `${minutes}m ${remainingSeconds}s`;
}

function formatLastMotion(isoTimestamp) {
  const formattedTime = formatClockTime(isoTimestamp);
  return formattedTime ? `Last motion ${formattedTime}` : 'No motion logged yet';
}

function updateVanityClock() {
  const clockElement = getElement('vanity-clock');
  if (!clockElement) return;
  const now = new Date();
  const hours = String(now.getHours()).padStart(2, '0');
  const minutes = String(now.getMinutes()).padStart(2, '0');
  clockElement.textContent = `${hours}:${minutes}`;
}

/* ---------- Update Control Hub UI from /keep_alive JSON ---------- */
function updateDashboard(statusData) {
  const analytics = statusData.analytics || {};
  const piStatus = Boolean(statusData.pi_online);
  const pirStatus = Boolean(statusData.pir);
  const ledStatus = Boolean(statusData.led);
  const ledMode = statusData.led_mode === 'auto' ? 'Auto' : 'Manual';
  const switchStatus = Boolean(statusData.switch);
  const buzzerStatus = Boolean(statusData.buzzer);

  setStatusBadge('hub-status', 'online', 'Online');
  setStatusBadge('pi-status', piStatus ? 'online' : 'offline', piStatus ? 'Online' : 'Offline');
  setStatusBadge('pir-status', pirStatus ? 'motion' : 'standby', pirStatus ? 'Motion' : 'Standby');
  setStatusBadge('led-status', ledStatus ? 'on' : 'off', `${ledStatus ? 'On' : 'Off'} · ${ledMode}`);
  setStatusBadge('switch-status', switchStatus ? 'on' : 'off', switchStatus ? 'On' : 'Off');
  setStatusBadge('buzzer-status', buzzerStatus ? 'alarm' : 'silent', buzzerStatus ? 'Alarming' : 'Silent');

  // Vanity mirror preview & hardware status copy
  const vanityCard = getElement('vanity-preview');
  if (vanityCard) {
    vanityCard.dataset.pi = piStatus ? 'online' : 'offline';
    vanityCard.dataset.led = ledStatus ? 'on' : 'off';
    vanityCard.dataset.presence = pirStatus ? 'motion' : 'standby';
    vanityCard.dataset.alarm = buzzerStatus ? 'alarm' : 'silent';
  }
  getElement('vanity-ring-label').textContent = buzzerStatus
    ? 'Alarm active'
    : ledStatus
      ? 'Ring light on'
      : !piStatus
        ? 'Pi offline'
        : 'Ring light off';
  getElement('vanity-state-headline').textContent = !piStatus
    ? 'Pi 3B+ unreachable'
    : buzzerStatus
      ? 'Wake-up alarm active'
      : pirStatus
        ? 'Presence at the mirror'
        : 'Mirror in standby';
  getElement('vanity-state-detail').textContent = !piStatus
    ? formatLastMotion(analytics.last_seen_timestamp)
    : buzzerStatus
      ? 'Step to the PIR sensor or silence below'
      : ledStatus
        ? `${ledMode} ring illumination active`
        : 'Waiting for PIR motion';
  getElement('vanity-mode-foot').textContent = ledMode;
  getElement('vanity-switch-foot').textContent = switchStatus ? 'On' : 'Off';

  // Ring light & Rocker switch segmented highlights + Wake-up alarm CTA
  const activeLedAction = statusData.led_mode === 'auto' ? 'auto' : ledStatus ? 'on' : 'off';
  document.querySelectorAll('[data-device="led"] button').forEach((segmentButton) => {
    segmentButton.setAttribute('aria-pressed', String(segmentButton.dataset.action === activeLedAction));
  });

  const activeSwitchAction = switchStatus ? 'on' : 'off';
  document.querySelectorAll('[data-device="switch"] button').forEach((segmentButton) => {
    segmentButton.setAttribute('aria-pressed', String(segmentButton.dataset.action === activeSwitchAction));
  });

  const alarmButton = getElement('alarm-action-btn');
  alarmButton.dataset.action = buzzerStatus ? 'off' : 'alarm';
  alarmButton.dataset.state = buzzerStatus ? 'alarming' : 'idle';
  alarmButton.textContent = buzzerStatus ? 'Silence alarm' : 'Trigger alarm';

  // Routine telemetry KPIs
  getElement('analytics-motion').textContent = String(analytics.total_motion_events ?? 0);
  getElement('analytics-session').textContent = formatDuration(analytics.active_session_seconds);
  getElement('analytics-latency').textContent = analytics.last_alarm_latency_seconds == null
    ? '--'
    : `${Number(analytics.last_alarm_latency_seconds).toFixed(1)}s`;
  getElement('analytics-last-seen').textContent = formatClockTime(analytics.last_seen_timestamp) || '--';

  // Refresh Activity table only when hardware state or telemetry changes
  const currentEventKey = `${statusData.reading_version ?? 0}|${statusData.pir}|${statusData.led}|${statusData.switch}|${statusData.buzzer}|${analytics.total_motion_events ?? 0}|${analytics.last_seen_timestamp ?? ''}`;
  if (currentEventKey !== lastEventKey) {
    lastEventKey = currentEventKey;
    loadReadings();
  }
}

/* ---------- 1s /keep_alive heartbeat ---------- */
async function keepAlive() {
  const syncIndicator = getElement('activity-sync-status');
  const syncText = getElement('activity-sync-text');

  try {
    const response = await fetch('/keep_alive', { cache: 'no-store' });
    if (response.status === 401) return window.location.assign('/login');
    if (!response.ok) throw new Error(response.status);
    updateDashboard(await response.json());
    if (syncIndicator) syncIndicator.dataset.state = 'live';
    if (syncText) syncText.textContent = 'Live';
  } catch {
    setStatusBadge('hub-status', 'offline', 'Offline');
    if (syncIndicator) syncIndicator.dataset.state = 'offline';
    if (syncText) syncText.textContent = 'Offline';
  }
  setTimeout(keepAlive, 1000);
}

/* ---------- Activity log table (event-driven refresh, XSS-safe textContent) ---------- */
async function loadReadings() {
  const readingsBody = getElement('readings-body');
  if (!readingsBody) return;

  try {
    const response = await fetch('/api/readings?limit=20', { cache: 'no-store' });
    if (!response.ok) return;
    const readingsList = await response.json();

    const tableRows = readingsList.map((reading) => {
      const isActive = Number(reading.content) >= 1;
      const tableRow = document.createElement('tr');
      if (reading.id != null) tableRow.title = `Event #${reading.id}`;

      const deviceCell = document.createElement('td');
      const deviceLabel = document.createElement('span');
      deviceLabel.className = 'device-label';
      deviceLabel.dataset.sensor = reading.sensor;
      deviceLabel.dataset.active = String(isActive);
      deviceLabel.textContent = SENSOR_LABELS[reading.sensor] || reading.sensor;
      deviceCell.append(deviceLabel);

      const stateCell = document.createElement('td');
      const stateText = document.createElement('span');
      stateText.className = 'state-text';
      stateText.dataset.tone = !isActive
        ? 'off'
        : reading.sensor === 'buzzer'
          ? 'alarm'
          : reading.sensor === 'pir'
            ? 'motion'
            : 'on';
      stateText.textContent = reading.sensor === 'pir'
        ? (isActive ? 'Motion' : 'Standby')
        : reading.sensor === 'buzzer'
          ? (isActive ? 'Alarm' : 'Silent')
          : (isActive ? 'On' : 'Off');
      stateCell.append(stateText);

      const timeCell = document.createElement('td');
      timeCell.className = 'activity-time mono text-end';
      timeCell.textContent = formatClockTime(reading.date_timestamp) || '--';

      tableRow.append(deviceCell, stateCell, timeCell);
      return tableRow;
    });

    if (tableRows.length) readingsBody.replaceChildren(...tableRows);
  } catch {
    // Keep existing server-rendered rows if fetch fails
  }
}

/* ---------- Actuator commands: POST /actuators/{device}/{action} ---------- */
async function sendCommand(deviceName, actionName) {
  const controlGroup = document.querySelector(`[data-device="${deviceName}"]`);
  controlGroup?.classList.add('is-busy');

  try {
    const endpoint = `/actuators/${encodeURIComponent(deviceName)}/${encodeURIComponent(actionName)}`;
    const response = await fetch(endpoint, { method: 'POST' });
    if (response.status === 401) return window.location.assign('/login');
    if (!response.ok) throw new Error(response.status);
    updateDashboard(await response.json());
    loadReadings();
  } catch {
    controlGroup?.classList.add('is-error');
    setTimeout(() => controlGroup?.classList.remove('is-error'), 1000);
  } finally {
    controlGroup?.classList.remove('is-busy');
  }
}

/* ---------- Local card preferences (auto-off timeout & wake-up schedule) ---------- */
function initLocalPrefs() {
  const timeoutGroup = getElement('led-timeout-group');
  const applyLedTimeout = (selectedTimeout) => {
    const timeoutLabel = getElement('led-timeout-label');
    if (timeoutLabel) timeoutLabel.textContent = selectedTimeout;
    timeoutGroup?.querySelectorAll('button').forEach((timeoutButton) => {
      timeoutButton.setAttribute('aria-pressed', String(timeoutButton.dataset.timeout === selectedTimeout));
    });
  };
  applyLedTimeout(localStorage.getItem('mh-led-timeout') || '30s');
  timeoutGroup?.addEventListener('click', (clickEvent) => {
    const selectedTimeout = clickEvent.target.closest('button')?.dataset.timeout;
    if (selectedTimeout) {
      localStorage.setItem('mh-led-timeout', selectedTimeout);
      applyLedTimeout(selectedTimeout);
    }
  });

  const scheduleTimeInput = getElement('alarm-schedule-time');
  const scheduleToggleButton = getElement('alarm-schedule-toggle');
  const alarmSchedule = JSON.parse(localStorage.getItem('mh-alarm-schedule') || '{"enabled":false,"time":"07:30"}');
  const syncAlarmSchedule = () => {
    scheduleTimeInput.value = alarmSchedule.time;
    scheduleToggleButton.setAttribute('aria-checked', String(alarmSchedule.enabled));
    getElement('vanity-schedule-foot').textContent = alarmSchedule.enabled ? alarmSchedule.time : 'Off';
    localStorage.setItem('mh-alarm-schedule', JSON.stringify(alarmSchedule));
  };
  if (scheduleTimeInput && scheduleToggleButton) {
    syncAlarmSchedule();
    scheduleToggleButton.addEventListener('click', () => {
      alarmSchedule.enabled = !alarmSchedule.enabled;
      syncAlarmSchedule();
    });
    scheduleTimeInput.addEventListener('change', () => {
      alarmSchedule.time = scheduleTimeInput.value || '07:30';
      syncAlarmSchedule();
    });
  }
}

/* ---------- Boot ---------- */
document.addEventListener('DOMContentLoaded', () => {
  const topbar = document.querySelector('.mh-topbar');
  if (topbar) {
    window.addEventListener('scroll', () => topbar.classList.toggle('is-scrolled', window.scrollY > 4), { passive: true });
  }
  updateVanityClock();
  setInterval(updateVanityClock, 15000);
  initLocalPrefs();
  keepAlive();
});
