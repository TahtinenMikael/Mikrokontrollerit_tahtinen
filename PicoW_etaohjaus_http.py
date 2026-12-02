import network
import time
import socket
import dht
import machine

from umqtt.simple import MQTTClient
from wlan_cred import SSID, PASSWORD, OPISKELIJATUNNUS

BROKER = "iot.research.hamk.fi"

TOPIC_LAMPOTILA = ("HAMK/Fo/DHT22/" + OPISKELIJATUNNUS + "/lampotila").encode()
TOPIC_KOSTEUS = ("HAMK/Fo/DHT22/" + OPISKELIJATUNNUS + "/kosteus").encode()

sensor = dht.DHT22(machine.Pin(21))

# Yhdistetään verkkoon
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

while not wlan.isconnected():
    time.sleep(1)

ip = wlan.ifconfig()[0]
print("IP-osoite:", ip)

# Otetaan LED käyttöön
led = machine.Pin("LED", machine.Pin.OUT)

# Luodaan MQTT-asiakas
client = MQTTClient(
    ("dht22-" + OPISKELIJATUNNUS).encode(),
    BROKER,
    keepalive=60
)

# Luodaan HTTP-palvelin
addr = socket.getaddrinfo("0.0.0.0", 8080)[0][-1]
server = socket.socket()

# Osoitteen uudelleen käyttö ettei tarttis hakata päätä seinään että mikä on kun ei enää ohjelma toimi :)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

server.bind(addr)
server.listen(1)

print("HTTP-palvelin käynnissä")

while True:
    conn, addr = server.accept()
    request = conn.recv(1024).decode()

    if request.startswith("GET /mittaa "):
        led.on()
        print("LED päällä")

        sensor.measure()
        lampotila = round(sensor.temperature(), 1)
        kosteus = round(sensor.humidity(), 1)

        print("Lämpötila:", lampotila, "°C")
        print("Kosteus:", kosteus, "%")

        client.connect()
        client.publish(TOPIC_LAMPOTILA, str(lampotila).encode())
        client.publish(TOPIC_KOSTEUS, str(kosteus).encode())
        client.disconnect()

        print("MQTT: Mittausarvot lähetetty")

        time.sleep(3)
        led.off()
        print("LED pois päältä")

    html = """
    <html>
        <body>
            <h1>Pico W</h1>
            <p>IP address: """ + ip + """</p>
            <p><a href="/mittaa"><button>Laheta mittausarvot</button></a></p>
        </body>
    </html>
    """

    conn.sendall(b"HTTP/1.1 200 OK\r\n")
    conn.sendall(b"Content-Type: text/html\r\n")
    conn.sendall(b"Connection: close\r\n\r\n")
    conn.sendall(html.encode())

    conn.close()