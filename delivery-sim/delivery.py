import json, os, ssl, time
import paho.mqtt.client as mqtt
HOST=os.getenv("MQTT_HOST","broker"); PORT=int(os.getenv("MQTT_PORT","1883"))
USER=os.getenv("MQTT_USER","stall"); PASS=os.getenv("MQTT_PASS","change-me")
TLS=os.getenv("MQTT_TLS","false").lower()=="true"; PREFIX=os.getenv("TOPIC_PREFIX","stall")
def on_connect(c,u,f,rc,p=None):
    print("Connected to broker:",rc,flush=True)
    c.subscribe(f"{PREFIX}/orders/new",qos=1)
def on_message(c,u,msg):
    try: order=json.loads(msg.payload.decode()); oid=order["orderId"]
    except Exception as e: print("Invalid order:",e,flush=True); return
    for status in ["placed","preparing","out_for_delivery","delivered"]:
        c.publish(f"{PREFIX}/orders/{oid}/status",json.dumps({"orderId":oid,"status":status}),qos=1)
        print("ORDER",oid,status,flush=True); time.sleep(5)
while True:
    try:
        c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="delivery-sim")
        if USER: c.username_pw_set(USER,PASS)
        if TLS: c.tls_set(cert_reqs=ssl.CERT_REQUIRED)
        c.on_connect=on_connect; c.on_message=on_message
        c.connect(HOST,PORT,30); c.loop_forever()
    except Exception as e: print("Broker unavailable:",e,flush=True); time.sleep(5)
