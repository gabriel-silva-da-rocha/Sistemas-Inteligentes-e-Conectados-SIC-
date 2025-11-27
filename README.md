# **Projeto: Cliente MQTT no ESP32 com OPC-UA**

## **Objetivo**

Este projeto implementa um cliente MQTT no ESP32 que se conecta a um servidor OPC-UA para controlar e monitorar um contador. O contador oscila entre 0 e 9 com base no valor de um flag.

## **Funcionalidades**

* **ESP32 (Cliente MQTT)**:

  * Conecta-se a uma rede Wi-Fi e ao broker MQTT.
  * Lê um flag booleano do broker MQTT e controla um contador que oscila de 0 a 9.

* **Gateway (GW)**:

  * Conecta-se ao servidor OPC-UA e ao broker MQTT.
  * Transfere os dados entre o servidor OPC-UA e o broker MQTT.

## **Requisitos**

* **Hardware**: ESP32 com MicroPython
* **Software**: MicroPython, Broker MQTT (Mosquitto ou similar), OPC-UA Server, Python
* **Conexões**:

  * **Wi-Fi**: Configuração no arquivo `boot.py`.
  * **MQTT**: Configuração do broker MQTT no arquivo `main.py`.

## **Passos para Configuração e Execução**

### 1. **Instalação do Mosquitto (Broker MQTT)**

O **Mosquitto** é um broker MQTT que precisa estar em execução para que o ESP32 possa se comunicar com o servidor OPC-UA via MQTT.

#### **Instalação do Mosquitto**

Se você estiver utilizando um sistema baseado em Linux (como Ubuntu), pode instalar o Mosquitto com os seguintes comandos:

```bash
# Atualize os pacotes
sudo apt update

# Instale o Mosquitto
sudo apt install mosquitto mosquitto-clients

# Inicie o serviço do Mosquitto
sudo systemctl start mosquitto

# Verifique se o Mosquitto está rodando
sudo systemctl status mosquitto
```

Para sistemas Windows, você pode seguir as instruções de instalação no [site do Mosquitto](https://mosquitto.org/download/).

### 2. **Executando o Broker MQTT**

Após instalar o Mosquitto, ele será iniciado automaticamente. Caso não tenha iniciado, você pode rodar o comando para iniciar o Mosquitto manualmente:

```bash
mosquitto
```

Isso irá iniciar o broker MQTT na porta padrão 1883.

### 3. **Executando o Servidor OPC-UA**

O servidor OPC-UA será responsável por fornecer os valores para o flag e o contador. Para executar o servidor OPC-UA:

1. Baixe o arquivo `opcua_contador_server.py`.
2. Execute o servidor OPC-UA com o seguinte comando:

```bash
python opcua_contador_server.py
```

Isso irá iniciar o servidor OPC-UA no endereço `opc.tcp://localhost:4840`, expondo as variáveis `Flag` e `Contador`.

### 4. **Executando o Gateway MQTT-OPC-UA**

O gateway MQTT-OPC-UA irá atuar como a ponte entre o broker MQTT e o servidor OPC-UA. Para executá-lo:

1. Baixe o arquivo `opcua_mqtt_gw.py`.
2. Execute o gateway com o seguinte comando:

```bash
python opcua_mqtt_gw.py
```

Esse script irá conectar-se ao broker MQTT e ao servidor OPC-UA, realizando a transferência de dados entre ambos os sistemas.

### 5. **Configurando o ESP32**

O ESP32 irá se conectar ao broker MQTT e controlar o contador com base no valor de um flag. Siga os seguintes passos para configurar o ESP32:

1. **Instalar o MicroPython no ESP32**:

   * Baixe o firmware do [MicroPython para ESP32](https://micropython.org/download/esp32/).
   * Use o `esptool.py` para gravar o firmware no ESP32:

     ```bash
     esptool.py --port /dev/ttyUSB0 write_flash 0x1000 esp32-<firmware>.bin
     ```

2. **Carregar o Código no ESP32**:

   * Utilize o **Thonny IDE** para carregar os arquivos `boot.py` e `main.py` no ESP32.

3. **Configuração da Rede Wi-Fi**:

   * O arquivo `boot.py` configura a rede Wi-Fi no ESP32. Verifique se o SSID e a senha estão configurados corretamente.

4. **Executando o Código no ESP32**:

   * Após carregar o código, o ESP32 irá se conectar ao broker MQTT e começar a ler o flag, controlando o contador conforme o valor do flag.

### 6. **Testando o Sistema**

Após configurar e executar todos os componentes (Mosquitto, servidor OPC-UA, gateway e ESP32), você pode observar a interação entre o ESP32 e o servidor OPC-UA:

* **No Mosquitto**: Verifique as mensagens publicadas e subscritas no broker MQTT.
* **No servidor OPC-UA**: Observe as variáveis `Flag` e `Contador` sendo alteradas conforme o comportamento do ESP32.
* **No ESP32**: O contador irá oscilar entre 0 e 9 de acordo com o valor do flag.

### 7. **Considerações Finais**

Este projeto demonstra como utilizar o ESP32 para interagir com um servidor OPC-UA via MQTT. A solução permite controlar variáveis em tempo real em sistemas embarcados, com a flexibilidade de modificar o estado da variável `Flag` para controlar o comportamento do contador.
