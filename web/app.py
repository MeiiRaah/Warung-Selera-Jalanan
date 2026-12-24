import json, os, sqlite3, threading, time, uuid
from datetime import datetime, timezone
from flask import Flask, jsonify, redirect, render_template, request, url_for
import paho.mqtt.client as mqtt

app = Flask(__name__)
STALL_NAME = os.getenv("STALL_NAME", "Warung Selera Jalanan")
DB_PATH = os.getenv("DB_PATH", "/data/orders.db")
MQTT_HOST = os.getenv("MQTT_HOST", "broker")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "stall")
MQTT_PASS = os.getenv("MQTT_PASS", "change-me")
TOPIC_PREFIX = os.getenv("TOPIC_PREFIX", "stall")
FRIDGE_ID = os.getenv("FRIDGE_ID", "fridge-01")

MENU = [
    {"name":"Nasi Lemak Ayam","price":8.50,"kind":"food"},
    {"name":"Nasi Goreng Kampung","price":9.00,"kind":"food"},
    {"name":"Mee Goreng Mamak","price":8.00,"kind":"food"},
    {"name":"Roti Canai (2 pcs)","price":3.00,"kind":"food"},
    {"name":"Chicken Chop","price":13.00,"kind":"food"},
    {"name":"Burger Special","price":7.50,"kind":"food"},
    {"name":"Teh Tarik","price":2.50,"kind":"drink"},
    {"name":"Milo Ais","price":3.50,"kind":"drink"},
    {"name":"Sirap Limau","price":2.80,"kind":"drink"},
    {"name":"Kopi O Ais","price":2.50,"kind":"drink"},
]
latest_fridge = {"tempC": None, "doorOpen": False, "updated": "Waiting for first reading"}
latest_status = {}

def db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY, customer TEXT NOT NULL, address TEXT NOT NULL,
            items TEXT NOT NULL, total REAL NOT NULL, status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")

def mqtt_worker():
    while True:
        try:
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="stall-web")
            if MQTT_USER:
                client.username_pw_set(MQTT_USER, MQTT_PASS)
            def on_connect(c, userdata, flags, reason_code, properties):
                if reason_code == 0:
                    c.subscribe(f"{TOPIC_PREFIX}/fridge/{FRIDGE_ID}/#")
                    c.subscribe(f"{TOPIC_PREFIX}/orders/+/status")
            def on_message(c, userdata, msg):
                global latest_fridge
                try:
                    payload = json.loads(msg.payload.decode())
                except Exception:
                    return
                if msg.topic.endswith("/telemetry"):
                    latest_fridge = {**payload, "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
                elif msg.topic.endswith("/status"):
                    oid = msg.topic.split("/")[-2]
                    latest_status[oid] = payload.get("status")
                    with db() as conn:
                        conn.execute("UPDATE orders SET status=? WHERE id=?", (latest_status[oid], oid))
            client.on_connect = on_connect
            client.on_message = on_message
            client.connect(MQTT_HOST, MQTT_PORT, 30)
            client.loop_forever()
        except Exception:
            time.sleep(5)

@app.before_request
def ensure_db():
    init_db()

@app.route("/")
def home():
    with db() as conn:
        orders = conn.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 10").fetchall()
    return render_template("index.html", stall_name=STALL_NAME, menu=MENU, orders=orders)

@app.post("/order")
def order():
    customer = request.form.get("customer", "").strip()
    address = request.form.get("address", "").strip()
    selected = request.form.getlist("item")
    if not customer or not address or not selected:
        return "Please enter your name, address and select at least one item.", 400
    chosen = [m for m in MENU if m["name"] in selected]
    if not chosen:
        return "Invalid menu selection.", 400
    oid = uuid.uuid4().hex[:8]
    total = round(sum(m["price"] for m in chosen), 2)
    created = datetime.now(timezone.utc).isoformat()
    with db() as conn:
        conn.execute("INSERT INTO orders VALUES (?,?,?,?,?,?,?)",
                     (oid, customer, address, json.dumps(chosen), total, "placed", created))
    payload = {"orderId": oid, "customer": customer, "items": chosen, "address": address}
    try:
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"order-{oid}")
        if MQTT_USER: c.username_pw_set(MQTT_USER, MQTT_PASS)
        c.connect(MQTT_HOST, MQTT_PORT, 10)
        c.publish(f"{TOPIC_PREFIX}/orders/new", json.dumps(payload), qos=1)
        c.disconnect()
    except Exception:
        app.logger.warning("Order saved locally; MQTT broker is not available yet.")
    return redirect(url_for("home", ordered=oid))

@app.route("/fridge")
def fridge():
    return render_template("fridge.html", stall_name=STALL_NAME, reading=latest_fridge)

@app.route("/delivery")
def delivery():
    with db() as conn:
        orders = conn.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 20").fetchall()
    return render_template("delivery.html", stall_name=STALL_NAME, orders=orders)

@app.get("/health")
def health():
    try:
        with db() as conn:
            conn.execute("SELECT 1")
        return jsonify(status="healthy"), 200
    except Exception as exc:
        return jsonify(status="unhealthy", error=str(exc)), 500

if os.getenv("START_MQTT_LISTENER", "true").lower() == "true":
    threading.Thread(target=mqtt_worker, daemon=True).start()