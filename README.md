# Smart Surgical Toolhead, Rev B

Placă de 45 x 35 mm, 4 straturi, pentru capul de scule al unui robot: senzori de forță, distanță, mișcare și temperatură, comandă de motor 24 V, CAN și izolație între partea robotului și partea pacientului.

> **Prototip pentru teste de laborator. Nu se folosește pe pacienți.** Placa nu a fost fabricată, iar programul nu a rulat pe hardware real. Izolația de 8 mm este o țintă de proiectare, neverificată de un laborator. Placa nu are oprire de urgență hardware.

![Placa](images/3d.png)

## Conținut
| Folder | Ce conține |
|---|---|
| [smart_surgical_toolhead](smart_surgical_toolhead) | proiectul KiCad 10 (schemă și PCB) |
| [schematic.pdf](schematic.pdf) | schema în PDF |
| [wiring](wiring) | schema de cablare a conectorilor |
| [fabrication](fabrication) | Gerber, lista de componente, pozițiile componentelor |
| [firmware](firmware) | programul pentru microcontroler, protocolul CAN, testele |
| [images](images) | imagini cu placa, straturile și montajul |
| [scripts](scripts) | scripturile care generează schema, placa și fișierele de fabricație (scriu în `build/`) |

## Cablare
![Cablare](wiring/cable_wiring.png)

## Verificări făcute pe calculator
- Schemă (ERC): 0 erori. Placă (DRC): 0 erori, 0 conexiuni lipsă.
- Distanța dintre cele două părți izolate: cel puțin 8,15 mm.
- Logica de siguranță a programului: testele trec toate, pe calculator.

De verificat înainte de comandă: stocul și codurile componentelor, potrivirea conectorilor, cerințele IEC 60601.

Codul derivat din surse externe este descris în [firmware/THIRD_PARTY.md](firmware/THIRD_PARTY.md).
