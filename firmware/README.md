# Firmware Smart Surgical Toolhead, rev B

**Doar pentru teste pe banc. Nu este software medical (nu a fost dezvoltat după IEC 62304) și nu se folosește pe pacienți.**
Codul a fost compilat și testat pe calculator, dar **nu a rulat încă pe o placă reală**.

## Ce face
- Citește celula de forță, distanța, temperatura plăcii și numărul de serie; caută un cip de identificare a sculei la adresele 0x51-0x57.
- Trimite datele pe CAN și comandă motorul cu PWM la 20 kHz.
- Senzorul de mișcare (BMI270) are nevoie de un fișier de 8 kB de la Bosch. Fără el, firmware-ul raportează doar că cipul este prezent.

## Când se oprește motorul

| Situație | Reacție |
|---|---|
| Limitator atins sau fir rupt | oprire în acea direcție; pleacă din nou doar după comandă zero sau inversă |
| Ambele limitatoare atinse sau deconectate | oprire și defect |
| Nicio comandă nouă timp de 100 ms | oprire și defect |
| Mers continuu peste 10 s | oprire și defect |
| Placa la peste 70 °C | oprire și defect (doar dacă senzorul de temperatură răspunde) |
| Cristal defect, eroare de procesor | motor oprit, repornire |
| Program blocat | watchdog, repornire în aproximativ 1 s |

Logica de oprire rulează la fiecare 1 ms, separat de citirea senzorilor. Constantele sunt în `src/safety.h`.
Aceasta este protecție software: **nu înlocuiește un buton de urgență hardware**, pe care placa nu îl are.

## Conectare
- **Limitatoare (J2): contacte normal închise, legate la GND.** 1 = 3,3 V, 2 = limitator 1, 3 = limitator 2, 4 = GND. Fără ele motorul nu pornește.
- **Programare cu ST-LINK (3,3 V):** DIO, CLK, RST, GND, 3V3 pe spatele plăcii. Alimentează placa din 24 V; 3V3 este doar referință pentru ST-LINK.
- **CAN (J1):** pin 1 = CAN_H, pin 2 = CAN_L. JP1 activează rezistența de 120 ohm.

## Programare
Cu STM32CubeProgrammer deschide `build/toolhead.hex` și apasă Download.

## Prima pornire
1. Fără motor conectat, cu sursă de 24 V limitată la 0,2 A. LED-ul verde trebuie să clipească.
2. `python tools/toolhead.py monitor` și apasă fiecare limitator cu mâna; `limits` trebuie să se schimbe.
3. Conectează motorul **decuplat de mecanism**: `python tools/toolhead.py run --duty 10 --seconds 1`.
4. **Verifică sensul:** duty pozitiv trebuie să meargă spre limitatorul 1. Dacă merge invers, schimbă între ele firele motorului. Cu sensul greșit, limitatoarele **nu** opresc motorul.
5. Abia apoi cuplează mecanismul, cu duty mic.

LED verde: clipește = nearmat, aprins continuu = armat. LED roșu = defect.

## Protocol CAN
500 kbit/s, identificatori de 11 biți, little-endian. CRC-8: polinom 0x1D, start 0xFF, calculat peste identificator (2 octeți, întâi cel mare) și date.

| ID | Sens | Conținut |
|---|---|---|
| 0x120 | spre placă | duty int16 (-1000..1000, în ‰), contor, CRC. Repetat la cel mult 100 ms, cu contor schimbat |
| 0x121 | spre placă | comandă (1 dezarmare, 2 armare, 3 ștergere defecte), comanda inversată pe biți, contor, CRC |
| 0x180 | de la placă, 20 ms | stare, defecte, limitatoare, duty int16, senzori, contor, CRC |
| 0x181 | 20 ms | forță int32 (valoare brută, necalibrată), contor, valid, rezervat, CRC |
| 0x182 | 50 ms | distanță mm uint16, stare (11 = validă), valid, temperatură int16 (0,01 °C), valid, CRC |
| 0x183 / 0x184 | 20 ms | accelerație (8192/g) / rotație (16,384 pe grad/s), 3 x int16 |
| 0x185 | 1 s | versiune, adresa sculei, mesaje respinse uint16, ultimii 4 octeți din seria plăcii |

Viteza și identificatorii sunt alegerea mea; schimbă-i dacă robotul folosește alții (`src/board.c`, `src/protocol.h`).

## Compilare și teste
`bash build.sh` folosește compilatorul din Arduino IDE. `bash test.sh` rulează testele pe calculator.

## Limitări
- Forța nu este calibrată în newtoni, iar memoria nu salvează încă date de calibrare.
- Un cip de identificare la adresa 0x50 intră în conflict cu memoria de pe placă; folosește 0x51-0x57.
- Placa nu măsoară poziția sau curentul motorului, deci programul nu detectează un motor blocat.
