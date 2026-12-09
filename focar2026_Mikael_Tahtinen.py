import focar
import network
import time
import socket
import dht
import machine

from umqtt.simple import MQTTClient
from wlan_cred import SSID, PASSWORD, OPISKELIJATUNNUS

# Pysäytetään moottorit
focar.pysähdy()

# MQTT-asetukset
BROKER = "iot.research.hamk.fi"

TOPIC_LAMPOTILA = ("HAMK/Fo/" + OPISKELIJATUNNUS + "/lampotila").encode()
TOPIC_KOSTEUS = ("HAMK/Fo/" + OPISKELIJATUNNUS + "/kosteus").encode()

# DHT22-anturi
sensor = dht.DHT22(machine.Pin(21))

# WLAN-yhteys
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

wlan.config(pm=0xa11140) #virransäästön poisto

while not wlan.isconnected():
    time.sleep(1)

ip = wlan.ifconfig()[0]
print("IP-osoite:", ip)

# Pico W:n LED
led = machine.Pin("LED", machine.Pin.OUT)
led.off()

# MQTT-asiakas
client = MQTTClient(
    ("dht22-" + OPISKELIJATUNNUS).encode(),
    BROKER,
    keepalive=300
)

# HTTP-palvelin
addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]

server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(addr)
server.listen(1)

print("HTTP-palvelin käynnissä")


while True:

    conn, addr = server.accept()
    request = conn.recv(1024).decode()
# Verkkosivun teko 
    html = """
    <html>
        <head>
            <meta charset="UTF-8">
        </head>
        <body>

            <h1>FoCar</h1>
            <p>IP address: """ + ip + """</p>

            <h2>FOCAR OHJAUS</h2>

            <p>
                <a href="/eteen"><button>Eteenpäin</button></a>
            </p>

            <p>
                <a href="/vasen"><button>Vasemmalle</button></a>
                <a href="/seis"><button>SEIS</button></a>
                <a href="/oikea"><button>Oikealle</button></a>
            </p>

            <p>
                <a href="/taakse"><button>Taaksepäin</button></a>
            </p>

            <p>
                <a href="/180"><button>Käänny 180</button></a>
            </p>

            <h2>DHT22</h2>

            <p>
                <a href="/mittaa"><button>Lähetä mittausarvot</button></a>
            </p>

        </body>
    </html>
    """
    conn.sendall(b"HTTP/1.1 200 OK\r\n")
    conn.sendall(b"Content-Type: text/html; charset=utf-8\r\n")
    conn.sendall(b"\r\n")
    conn.sendall(html.encode())

    # Mittausarvojen lähetys
    if request.startswith("GET /mittaa "):

        led.on()

        sensor.measure()
        lampotila = round(sensor.temperature(), 1)
        kosteus = round(sensor.humidity(), 1)

        print("Lämpötila:", lampotila)
        print("Kosteus:", kosteus)

        client.connect()
        client.publish(TOPIC_LAMPOTILA, str(lampotila).encode())
        client.publish(TOPIC_KOSTEUS, str(kosteus).encode())
        client.disconnect()

        print("MQTT: Mittausarvot lähetetty")

        #time.sleep(3)
        led.off()

    # FoCarin ohjaus
    elif request.startswith("GET /eteen "):
        focar.eteenpäin()
        print("Eteenpäin")

    elif request.startswith("GET /taakse "):
        focar.taaksepäin()
        print("Taaksepäin")

    elif request.startswith("GET /vasen "):
        focar.käänny_vasemmalle()
        print("Vasemmalle")

    elif request.startswith("GET /oikea "):
        focar.käänny_oikealle()
        print("Oikealle")

    elif request.startswith("GET /180 "):
        focar.käänny_180()
        print("Käännös 180 astetta")

    elif request.startswith("GET /seis "):
        focar.pysähdy()
        print("SEIS")

    #lähettää Pico W:n verkkopalvelimelta HTML-verkkosivun käyttäjän selaimeen ja sulkee sen jälkeen yhteyden.
    #conn.sendall(b"HTTP/1.1 200 OK\r\n")
    #conn.sendall(b"Content-Type: text/html; charset=utf-8\r\n")
    #conn.sendall(b"\r\n")
    #conn.sendall(html.encode())
    conn.close()