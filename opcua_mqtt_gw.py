import time
import threading
import paho.mqtt.client as mqtt
from opcua import Client, ua
from typing import Optional

# === Configurações ===
BROKER_HOST = "localhost"
BROKER_PORT = 1883
USERNAME = None        # opcional
PASSWORD = None        # opcional
CLIENT_ID = "contador-client-osc"

TOPIC_FLAG = "UEA/MPEE/sic/flag__"       # leitura (bool)
TOPIC_CONTADOR = "UEA/MPEE/sic/contador1__" # escrita (int)

QOS = 1
PUBLISH_RETAIN = True
PERIODO_S = 1.0  # período do "tick" do contador

# === Estado ===
flag_value: Optional[bool] = None
flag_received_value = False
contador = 0
direction = 1       # 1 = subindo; -1 = descendo
stop_event = threading.Event()
contador_initialized_from_retained = False

# Endereço do servidor OPC UA
SERVER_URL = "opc.tcp://localhost:4840"

# NodeIds (ajuste conforme o seu servidor)
FLAG_NODE_ID = "ns=1;i=1000"
CONTADOR_NODE_ID = "ns=1;i=1001"


def parse_bool(payload: bytes) -> Optional[bool]:
    if payload is None:
        return None
    s = payload.decode("utf-8", errors="ignore").strip().lower()
    if s in ("1", "true", "t", "on", "yes", "y"):
        return True
    if s in ("0", "false", "f", "off", "no", "n"):
        return False
    return None


def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("Conectado ao broker MQTT.")
        client.subscribe(TOPIC_FLAG, qos=QOS)
        # Assina o contador para capturar valor retido (se existir)
        client.subscribe(TOPIC_CONTADOR, qos=QOS)
    else:
        print(f"Falha ao conectar. rc={rc}")


def on_message(client, userdata, msg):
    global flag_value, contador, direction, contador_initialized_from_retained, flag_received_value
    # if msg.topic == TOPIC_FLAG:
    #     b = parse_bool(msg.payload)
    #     if b is None:
    #         print(f"[WARN] Payload inválido em {TOPIC_FLAG}: {msg.payload!r}")
    #         return
    #     flag_value = b
    #     print(f"[MQTT] flag = {flag_value}")
    if msg.topic == TOPIC_CONTADOR and not contador_initialized_from_retained:
        # Na primeira mensagem (retida), use-o como ponto de partida
        try:
            c = int(msg.payload.decode("utf-8").strip())
            if 0 <= c <= 9:
                print(f"[SUB] contador = {c}")
                contador = c
                flag_received_value = True
                # # Direção fica consistente com a borda
                # direction = -1 if contador >= 9 else (1 if contador <= 0 else direction)
                # contador_initialized_from_retained = True
                # print(f"[MQTT] contador inicial (retido) = {contador}")
        except Exception:
            pass  # ignore payloads não-inteiros


def on_disconnect(client, userdata, rc, properties=None):
    print("Desconectado do broker.")


def publicar_contador(client, value: int):
    client.publish(TOPIC_CONTADOR, payload=str(value), qos=QOS, retain=PUBLISH_RETAIN)
    print(f"[PUB] contador = {value}")

def publicar_flag(client, value: bool):
    client.publish(TOPIC_FLAG, payload=str(value), qos=QOS, retain=PUBLISH_RETAIN)
    print(f"[PUB] flag = {value}")

def main():
    global contador, flag_received_value
    client_opc = Client(SERVER_URL)

    # client_mqtt = mqtt.Client(client_id=CLIENT_ID, protocol=mqtt.MQTTv5)
    client_mqtt = mqtt.Client()
    if USERNAME:
        client_mqtt.username_pw_set(USERNAME, PASSWORD)

    client_mqtt.on_connect = on_connect
    client_mqtt.on_message = on_message
    client_mqtt.on_disconnect = on_disconnect

    # Conectar e iniciar loop de rede em thread
    client_mqtt.connect(BROKER_HOST, BROKER_PORT, keepalive=30)
    client_mqtt.loop_start()

    flag_node = None
    contador_node = None

    try:
        client_opc.connect()
        print("Conectado ao servidor OPC UA.")

        flag_node = client_opc.get_node(FLAG_NODE_ID)
        contador_node = client_opc.get_node(CONTADOR_NODE_ID)
    except Exception as e:
        print(f"Erro ao conectar: {e}")

    try:
        # Publique o valor inicial do contador (apenas se não houver retido)
        # Aguarde um curto tempo para tentar receber retained de contador/flag
        time.sleep(0.5)
        # if not contador_initialized_from_retained:
        #     publicar_contador(client_mqtt, contador)

        while not stop_event.is_set():

            flag = flag_node.get_value()
            publicar_flag(client_mqtt, flag)

            if flag_received_value:
                flag_received_value = False
                contador_node.set_value(ua.Variant(contador, ua.VariantType.Int16))
            # Se flag ainda não chegou, apenas aguarde
            time.sleep(PERIODO_S)

    except KeyboardInterrupt:
        print("\nEncerrando por KeyboardInterrupt...")
    finally:
        stop_event.set()
        client_mqtt.loop_stop()
        client_mqtt.disconnect()
        client_opc.disconnect()
        print("Desconectado do servidor OPC UA.")

if __name__ == "__main__":
    main()
