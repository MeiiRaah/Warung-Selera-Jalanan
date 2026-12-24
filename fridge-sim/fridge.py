import json, os, random, ssl, time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
HOST=os.getenv("MQTT_HOST","broker"); PORT=int(os.getenv("MQTT_PORT","1883"))
USER=os.getenv("MQTT_USER","stall"); PASS=os.getenv("MQTT_PASS","change-me")
TLS=os.getenv("MQTT_TLS","false").lower()=="true"
PREFIX=os.getenv("TOPIC_PREFIX","stall"); FID=os.getenv("FRIDGE_ID","fridge-01")
INTERVAL=float(os.getenv("PUBLISH_INTERVAL_S","5")); BASE=float(os.getenv("BASE_TEMP_C","3.5"))
THRESH=float(os.getenv("ALERT_THRESHOLD_C","5.0"))
while True:
    try:
        c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="fridge-sim")
        if USER: c.username_pw_set(USER,PASS)
        if TLS: c.tls_set(cert_reqs=ssl.CERT_REQUIRED)
        c.connect(HOST,PORT,30); c.loop_start()
        high=0
        
        while True:
            temp = round(BASE + random.uniform(-0.3, 0.3), 2)
            door_open = random.choice([True, False])

            data = {
                "fridgeId": FID,
                "tempC": temp,
                "doorOpen": door_open,
                "ts": datetime.now(timezone.utc).isoformat()
            }

            c.publish(f"{PREFIX}/fridge/{FID}/telemetry", json.dumps(data), qos=1)
            print("TELEMETRY", data, flush=True)

            high = high + 1 if temp > THRESH else 0
            
            if high >= 3:
                alert = {
                    "fridgeId": FID,
                    "tempC": temp,
                    "message": "Temperature above safe threshold for 3 readings",
                    "ts": data["ts"]
                }
                c.publish(f"{PREFIX}/fridge/{FID}/alert", json.dumps(alert), qos=1)
                print("ALERT", alert, flush=True)
                high = 0

            time.sleep(INTERVAL)

    except Exception as e:
        print("ERROR:", e, flush=True)
        time.sleep(5)
