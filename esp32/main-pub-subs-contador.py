# main.py  —  ESP32 / MicroPython
# Cliente MQTT: flag (bool) => controla contador 0..9..0 (retain)
#
# Requisitos:
#   - MicroPython no ESP32
#   - Rede Wi-Fi configurável abaixo
#   - Broker MQTT (ex.: Mosquitto)
#   - Módulo umqtt.simple (já vem em builds oficiais; se não, copie para /lib)

import time
import ubinascii
import machine
import network
from umqtt.simple import MQTTClient
from machine import Pin

# ====== CONFIG ======
WIFI_SSID = "PPGEEL"
WIFI_PASS = "HubLS3s2"

MQTT_HOST = "192.168.0.54"

MQTT_PORT = 1883
MQTT_USER = None   # opcional
MQTT_PASS = None   # opcional
CLIENT_ID = b"esp32-mpy-" + ubinascii.hexlify(machine.unique_id())

TOPIC_FLAG    = b'UEA/MPEE/sic/flag__'     # entrada booleana
TOPIC_CONTADOR = b'UEA/MPEE/sic/contador1__' # saída inteira (0..9), com retain

#SUB_TOPIC = b'UEA/MPEE/sic/flag'
#PUB_TOPIC = b'UEA/MPEE/sic/contador1'

PERIOD_MS = 1000                 # período do “tick” do contador
CHECKMSG_INTERVAL_MS = 50        # frequência de check_msg()

# ====== ESTADO ======
flag_known = False
flag_value = False

contador = 0
direction = 1  # 1 = subindo; -1 = descendo
contador_initialized_from_retained = False

last_tick_ms = 0
last_check_ms = 0

# ====== LED Setup =====
led = Pin(2, Pin.OUT)

# ====== WIFI ======
def wifi_connect():
    wlan = network.WLAN(network.STA_IF)
    if not wlan.active():
        wlan.active(True)
    if not wlan.isconnected():
        print("Conectando ao Wi-Fi:", WIFI_SSID)
        wlan.connect(WIFI_SSID, WIFI_PASS)
        t0 = time.ticks_ms()
        while not wlan.isconnected():
            if time.ticks_diff(time.ticks_ms(), t0) > 15000:
                raise RuntimeError("Timeout Wi-Fi")
            time.sleep_ms(250)
    print("Wi-Fi OK, IP:", wlan.ifconfig()[0])
    return wlan

# ====== MQTT ======
def parse_bool(payload_bytes):
    try:
        s = payload_bytes.decode().strip().lower()
    except Exception:
        return None
    if s in ("1", "true", "t", "on", "yes", "y"):
        return True
    if s in ("0", "false", "f", "off", "no", "n"):
        return False
    return None

def on_msg(topic, msg):
    global flag_value, flag_known, contador, direction, contador_initialized_from_retained

    if topic == TOPIC_FLAG:
        b = parse_bool(msg)
        if b is None:
            print("[WARN] Payload inválido em UEA/MPEE/sic/flag:", msg)
            return
        flag_value = b
        flag_known = True
        print("[MQTT] flag =", flag_value)
        if b:
            led.value(1)
        else:
            led.value(0)

    elif topic == TOPIC_CONTADOR and not contador_initialized_from_retained:
        # Tentar usar valor retido como inicial (não há flag 'retained' no umqtt)
        try:
            c = int(msg.decode().strip())
            if 0 <= c <= 9:
                contador = c
                direction = -1 if contador >= 9 else (1 if contador <= 0 else direction)
                contador_initialized_from_retained = True
                print("[MQTT] contador inicial (retido) =", contador)
        except Exception:
            pass  # ignorar payload não-inteiro

def mqtt_connect_and_subscribe():
    c = MQTTClient(
        client_id=CLIENT_ID,
        server=MQTT_HOST,
        port=MQTT_PORT,
        user=MQTT_USER,
        password=MQTT_PASS,
        keepalive=30,
    )
    c.set_callback(on_msg)
    c.connect()
    print("Conectado ao broker MQTT.")
    c.subscribe(TOPIC_FLAG)
    c.subscribe(TOPIC_CONTADOR)
    # pequena janela para chegar retained do contador
    t0 = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t0) < 300:
        try:
            c.check_msg()
        except Exception:
            break
        time.sleep_ms(20)
    # Se NÃO recebemos retained, publica valor inicial
    if not contador_initialized_from_retained:
        publicar_contador(c, contador)
        print("[PUB] contador inicial =", contador)
    return c

def publicar_contador(client, value):
    payload = str(value)
    # umqtt.simple: publish(topic, msg, retain=False, qos=0)
    client.publish(TOPIC_CONTADOR, payload, retain=True)

# ====== LÓGICA ======
def tick_logic(client):
    global contador, direction
    if not flag_known:
        return
    if flag_value:
        novo = contador + direction
        if novo >= 9:
            novo = 9
            direction = -1
        elif novo <= 0:
            novo = 0
            direction = 1
        if novo != contador:
            contador = novo
            publicar_contador(client, contador)
            print("[PUB] contador =", contador)
    else:
        # manter o valor atual (sem republicar)
        print("[HOLD] flag=False → contador=", contador)

# ====== MAIN ======
def main():
    global last_tick_ms, last_check_ms

    #wifi_connect()

    # reconexão simples com backoff
    backoff_s = 2
    while True:
        try:
            client = mqtt_connect_and_subscribe()
            last_tick_ms = time.ticks_ms()
            last_check_ms = last_tick_ms

            while True:
                now = time.ticks_ms()

                # tratar msgs frequentemente (não bloqueante)
                if time.ticks_diff(now, last_check_ms) >= CHECKMSG_INTERVAL_MS:
                    try:
                        client.check_msg()
                    except Exception as e:
                        print("[ERR] check_msg:", e)
                        raise
                    last_check_ms = now

                # “tick” do contador
                if time.ticks_diff(now, last_tick_ms) >= PERIOD_MS:
                    tick_logic(client)
                    last_tick_ms = now

                time.sleep_ms(10)

        except KeyboardInterrupt:
            print("\nInterrompido pelo usuário.")
            try:
                client.disconnect()
            except Exception:
                pass
            break

        except Exception as e:
            print("[MQTT] desconectado/erro:", e)
            try:
                client.disconnect()
            except Exception:
                pass
            # backoff antes de tentar reconectar
            for i in range(backoff_s * 10):
                time.sleep_ms(100)
            backoff_s = min(backoff_s * 2, 60)  # limite 60s e cresce exponencialmente
            # recomeça o loop para reconectar

if __name__ == "__main__":
    main()
