from machine import Pin, I2C
import time
import ssd1306
import network
import socket


trig = Pin(14, Pin.OUT)  # uitgang (Trig)
echo = Pin(15, Pin.IN)  # ingang (Echo, via spanningsdeler 5V -> 3,3V)
buzz = Pin(16, Pin.OUT)  # actieve buzzer
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400000)  # I2C-bus 0 voor de OLED
oled = ssd1306.SSD1306_I2C(128, 32, i2c)  # OLED van 128x32 pixels

# Access point: de Pico maakt zijn eigen wifi-netwerk (IP 192.168.4.1)
ap = network.WLAN(network.AP_IF)
ap.config(ssid="Parkeersensor", password="geheim123")
ap.active(True)
while not ap.active():
    time.sleep(0.1)
print("IP-adres:", ap.ifconfig()[0])

# Webserver op poort 80, niet-blokkerend zodat de meting doorloopt
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", 80))
s.listen(1)
s.setblocking(False)

print("Webserver draait op poort 80")


def meet_afstand():
    # Startsignaal: Trig 10 µs hoog, dan stuurt de sensor een ultrasone puls
    trig.value(0)
    time.sleep_us(10)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    # Wachten tot Echo hoog wordt, met time-out van 30 ms (geen echo = None)
    wacht_start = time.ticks_us()
    while echo.value() == 0:
        if time.ticks_diff(time.ticks_us(), wacht_start) > 30000:
            return None

    begin = time.ticks_us()  # Echo is hoog: geluid is vertrokken

    # Wachten tot Echo weer laag wordt (echo terug), ook met time-out
    while echo.value() == 1:
        if time.ticks_diff(time.ticks_us(), begin) > 30000:
            return None
    eind = time.ticks_us()  # Echo is laag: geluid is terug

    duur = time.ticks_diff(eind, begin)  # tijd heen en terug in µs

    # Geluidssnelheid = 0,0343 cm/µs, gedeeld door 2 omdat het geluid heen én terug gaat
    afstand = duur * 0.0343 / 2

    return afstand


def maak_html(meting, blokjes):
    # 8 vakjes opbouwen: gevulde krijgen een kleur, lege blijven donker
    blokken = ""
    for i in range(8):
        if i < blokjes:
            if i < 3:
                kleur = "#2ecc71"  # groen: nog ruimte
            elif i < 6:
                kleur = "#f39c12"  # oranje: opletten
            else:
                kleur = "#e74c3c"  # rood: bijna stop
        else:
            kleur = "#222"  # leeg vakje
        blokken += '<div class="blok" style="background:' + kleur + '"></div>'

    # De pagina zelf; meta refresh laadt hem elke seconde opnieuw
    html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="1">
<title>Parkeersensor</title>
<style>
body { background:#000; color:#fff; font-family:monospace; text-align:center; padding-top:40px; }
h1 { font-size:48px; margin:0 0 20px; }
.balk { display:inline-flex; gap:6px; padding:6px; border:2px solid #fff; }
.blok { width:30px; height:40px; }
</style>
</head>
<body>
<h1>""" + meting + """</h1>
<div class="balk">""" + blokken + """</div>
</body>
</html>"""
    return html


print("programma gestart")
laatste_wissel = time.ticks_ms()  # moment waarop de buzzer voor het laatst is omgezet
buzzer_aan = False  # huidige toestand van de buzzer
laatste_meting = "Nog geen meting"  # tekst voor de webpagina
laatste_blokjes = 0  # aantal blokjes voor de webpagina

while True:
        x = meet_afstand()
        if x is None:
            buzz.value(0)
            print("Geen meting")
            laatste_meting = "Geen meting"
            laatste_blokjes = 0
        else:
            tekst = str(round(x, 1))
            x_pos = (128 - len(tekst) * 8) // 2  # tekst centreren: elk teken is 8 px breed

            # Afstand omrekenen naar 0-8 blokjes (80 cm = 0, 10 cm = 8)
            cijfer = int(x)
            uitkomst = 80 - cijfer  # hoe ver binnen het bereik van 80 cm
            deel_bereik = uitkomst / 70  # deel van het bereik (0 tot 1)
            aantal_blokjes = int(deel_bereik * 8)
            # Grenzen bewaken: nooit minder dan 0 of meer dan 8 blokjes
            if aantal_blokjes < 0:
                aantal_blokjes = 0
            if aantal_blokjes > 8:
                aantal_blokjes = 8
            print(aantal_blokjes)

            # Onthouden voor de webpagina
            laatste_meting = tekst + " cm"
            laatste_blokjes = aantal_blokjes

            # Scherm tekenen: afstand bovenaan, rand met blokjes eronder
            oled.fill(0)
            oled.text(tekst,x_pos,0)
            oled.rect(0, 12, 128, 20, 1)
            for i in range(aantal_blokjes):
                oled.fill_rect(5 + (i*15), 14, 13, 16, 1)  # elk blokje 13 px breed, 15 px verder
            oled.show()

            # Buzzer: stil bij 0 blokjes, continu bij 8, daartussen piepen
            if aantal_blokjes == 0:
                buzz.value(0)
                buzzer_aan = False
            elif aantal_blokjes == 8:
                buzz.value(1)
                buzzer_aan = True
            else:
                interval = (9 - aantal_blokjes) * 100  # meer blokjes = kortere interval (800-200 ms)
                # Non-blocking piepen: buzzer omzetten als de interval voorbij is, zonder sleep()
                nu = time.ticks_ms()
                if time.ticks_diff(nu, laatste_wissel) >= interval:
                    buzzer_aan = not buzzer_aan
                    buzz.value(buzzer_aan)
                    laatste_wissel = nu

        # Webserver: kijken of er een browser is, zo niet dan meteen door
        try:
            client, adres = s.accept()
        except OSError:
            client = None
        if client is not None:
            client.settimeout(2)
            verzoek = client.recv(1024)
            html = maak_html(laatste_meting, laatste_blokjes)
            client.send("HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n\r\n")
            client.sendall(html)
            client.close()
        time.sleep(0.06)  # HC-SR04 heeft ~60 ms nodig tussen metingen