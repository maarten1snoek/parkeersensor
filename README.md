# Parkeersensor met Raspberry Pi Pico W

Een parkeersensor zoals in een auto: hoe dichterbij een object, hoe voller de balk op het OLED-scherm en hoe sneller de buzzer piept. Via een eigen wifi-netwerk zie je de afstand ook live op je telefoon.

Gemaakt voor de opdracht **O2-TI** (Technische Informatica), HBO-ICT, Hogeschool Utrecht.

## Demo

<!-- Sleep je filmpje hierheen in de GitHub-editor -->

## Hardware

- Raspberry Pi Pico W
- HC-SR04 ultrasone afstandssensor
- OLED SSD1306 128×32 (I2C)
- Actieve buzzer
- Weerstanden 1 kΩ en 2 kΩ (spanningsdeler)

## Aansluiten

| Onderdeel | Pico W |
|---|---|
| HC-SR04 VCC | VBUS (pin 40) |
| HC-SR04 Trig | GP14 |
| HC-SR04 Echo | 1 kΩ → GP15, met 2 kΩ van GP15 naar GND |
| OLED SDA / SCL | GP4 / GP5 |
| OLED VCC | 3V3 |
| Buzzer + | GP16 |
| Alle GND | GND |

De spanningsdeler verlaagt het 5V-Echosignaal naar 3,3V, zodat de Pico het veilig kan lezen.

## Hoe het werkt

- **Meten:** Trig 10 µs hoog → de sensor stuurt een ultrasone puls → de tijd dat Echo hoog is, wordt omgerekend naar afstand (`duur × 0,0343 / 2`). Na 30 ms zonder echo volgt een time-out.
- **Balk:** 80 cm = 0 blokjes, 10 cm = 8 blokjes.
- **Buzzer:** stil bij 0 blokjes, sneller piepen bij meer blokjes, continu bij 8. Werkt zonder `sleep()`, dus de meting loopt door.
- **Webserver:** de Pico W maakt een eigen access point. Een niet-blokkerende socket stuurt de afstand en de balk als webpagina, die elke seconde ververst.

## Gebruik

1. Upload `main.py` en `ssd1306.py` naar de Pico W.
2. Verbind je telefoon met wifi **Parkeersensor** (wachtwoord `geheim123`).
3. Open **http://192.168.4.1**.

## Gemaakt door

Maarten Snoek, HBO-ICT, Hogeschool Utrecht
