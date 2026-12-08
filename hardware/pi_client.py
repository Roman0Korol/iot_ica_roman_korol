from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import threading
import time

from dotenv import load_dotenv
import paho.mqtt.client as mqtt

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hardware.hardware import SmartMirrorHardware

hw: SmartMirrorHardware | None = None
client: mqtt.Client | None = None
switch_lock = threading.Lock()
led_mode = "auto"
switch_is_on = False
alarm_active = False
last_motion = False
last_motion_time = 0.0
start_time = time.monotonic()
led_auto_timeout = 30.0
heartbeat_interval = 30.0


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def publish(topic: str, payload: dict, retain: bool = False):
    if client is not None and client.is_connected():
        client.publish(topic, json.dumps(payload), qos=1, retain=retain)


def actuate_switch(action: str, sync_led: bool = False):
    global switch_is_on
    target_state = action == "on"
    switch_is_on = target_state

    def _run():
        global switch_is_on
        assert hw is not None
        with switch_lock:
            servo_name = hw.press_switch(action)
            switch_is_on = target_state
            if sync_led:
                hw.led.on() if target_state else hw.led.off()
                publish("sensors/led/status", {"value": 1 if target_state else 0, "mode": led_mode})
            publish("sensors/switch/status", {"value": 1 if target_state else 0, "servo": servo_name})
            print(f"[SWITCH] {servo_name} -> {action}", flush=True)

    threading.Thread(target=_run, daemon=True).start()


def set_ring_light(turn_on: bool, mode: str):
    assert hw is not None
    if turn_on:
        hw.led.on()
        publish("sensors/led/status", {"value": 1, "mode": mode})
        if not switch_is_on:
            actuate_switch("on")
    else:
        hw.led.off()
        publish("sensors/led/status", {"value": 0, "mode": mode})
        if switch_is_on:
            actuate_switch("off")


def on_connect(mqtt_client, userdata, flags, reason_code, properties):
    print(f"[MQTT] Connected with result code {reason_code}", flush=True)
    if reason_code != 0:
        return
    mqtt_client.subscribe("actuators/+/command", qos=1)
    publish("sensors/pi/status", {"value": 1, "uptime": int(time.monotonic() - start_time)}, retain=True)


def on_message(mqtt_client, userdata, msg):
    global led_mode, alarm_active, last_motion_time
    assert hw is not None

    parts = msg.topic.split("/")
    if len(parts) != 3 or parts[0] != "actuators":
        return

    device = parts[1].lower()
    try:
        action = str(json.loads(msg.payload.decode()).get("action", "")).lower()
    except Exception:
        return

    print(f"[CMD] {device} -> {action}", flush=True)

    if device == "led":
        if action == "on":
            led_mode = "manual"
            set_ring_light(True, "manual")
        elif action == "off":
            led_mode = "manual"
            set_ring_light(False, "manual")
        elif action == "auto":
            led_mode = "auto"
            if hw.pir.is_active:
                last_motion_time = time.monotonic()
                set_ring_light(True, "auto")
            else:
                set_ring_light(False, "auto")

    elif device == "switch" and action in ("on", "off"):
        led_mode = "manual"
        actuate_switch(action, sync_led=True)

    elif device == "buzzer":
        if action in ("on", "alarm"):
            alarm_active = True
            publish("sensors/buzzer/status", {"value": 1, "reason": action})
        elif action == "off":
            alarm_active = False
            hw.buzzer.off()
            publish("sensors/buzzer/status", {"value": 0, "reason": "manual"})


def motion_loop():
    global alarm_active, last_motion, last_motion_time
    assert hw is not None

    last_heartbeat = time.monotonic()

    while True:
        now = time.monotonic()
        motion = bool(hw.pir.is_active)

        if motion and not last_motion:
            print("[PIR] Motion detected", flush=True)
            last_motion_time = now
            publish("sensors/pir/status", {"value": 1, "timestamp": utc_now()})

            if alarm_active:
                alarm_active = False
                hw.buzzer.off()
                publish("sensors/buzzer/status", {"value": 0, "reason": "pir_dismissed"})
                print("[BUZZER] Alarm dismissed by PIR", flush=True)

            if led_mode == "auto" and (not hw.led.is_lit or not switch_is_on):
                set_ring_light(True, "auto")

        elif motion:
            last_motion_time = now

        elif not motion and last_motion:
            print("[PIR] Motion cleared", flush=True)
            publish("sensors/pir/status", {"value": 0, "timestamp": utc_now()})

        last_motion = motion

        if led_mode == "auto" and not motion and (hw.led.is_lit or switch_is_on):
            if now - last_motion_time >= led_auto_timeout:
                print("[LED] Auto timeout -> turning ring light & servo OFF", flush=True)
                set_ring_light(False, "auto")

        if alarm_active:
            hw.beep(2)

        if now - last_heartbeat >= heartbeat_interval:
            publish("sensors/pi/status", {"value": 1, "uptime": int(now - start_time)}, retain=True)
            last_heartbeat = now

        time.sleep(0.5)


def main():
    global hw, client, led_auto_timeout, heartbeat_interval

    load_dotenv()
    host = os.getenv("PI_MQTT_HOST", "mirrorhaven.tech").strip()
    port = int(os.getenv("PI_MQTT_PORT", "8883"))
    username = os.getenv("PI_MQTT_USERNAME", "mirror_pi").strip()
    password = os.getenv("PI_MQTT_PASSWORD", "")
    ca_certs = os.getenv("PI_MQTT_TLS_CA", "./certs/ca.crt" if port == 8883 else "").strip()
    led_auto_timeout = float(os.getenv("LED_AUTO_TIMEOUT", "30"))
    heartbeat_interval = float(os.getenv("HEARTBEAT_INTERVAL", "30"))
    use_mock = "--mock" in sys.argv or os.getenv("USE_MOCK_GPIO", "false").lower() == "true"

    if not password:
        raise RuntimeError("PI_MQTT_PASSWORD must be set in .env")

    hw = SmartMirrorHardware(use_mock=use_mock)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="mirror-haven-pi")
    client.max_queued_messages_set(20)
    client.username_pw_set(username, password)
    client.will_set("sensors/pi/status", json.dumps({"value": 0}), qos=1, retain=True)
    if port == 8883 or ca_certs:
        client.tls_set(ca_certs=ca_certs or None)
    client.on_connect = on_connect
    client.on_message = on_message

    print(f"[BOOT] Connecting to {host}:{port} as {username}...", flush=True)
    client.connect(host, port, keepalive=60)
    client.loop_start()

    try:
        motion_loop()
    except KeyboardInterrupt:
        print("[SHUTDOWN] Exiting...", flush=True)
    finally:
        publish("sensors/pi/status", {"value": 0}, retain=True)
        time.sleep(0.2)
        client.loop_stop()
        client.disconnect()
        hw.close()


if __name__ == "__main__":
    main()
