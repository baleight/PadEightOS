# Il touch

Il controllore è uno Zephyr2 di Apple su SPI1. Il kernel non ha un driver: lo guida `touchd`, un programma normale che legge e scrive i registri da
`/dev/mem`.

- `touchd.c`: accende il controllore, gli carica firmware e calibrazione, legge le dita e scrive la posizione in `/tmp/touch.dat`. Se il controllore
  smette di rispondere esce, e `init.sh` lo rilancia: ripartendo lo azzera.
- `zephyr2.h`: l'hardware (I2C e PMU, SPI1, NOR in sola lettura) e il protocollo.
- `zframe.h`: la decodifica dei frame e l'inseguimento di due dita. Solo logica, si prova sul PC.
- `mtprobe.c`: diagnostica a mano. Prima: `touch /tmp/touch.off; busybox pkill touchd`; alla fine `rm /tmp/touch.off`.

`/tmp/touch.dat` sono 11 numeri di 32 bit: x, y, dito giù, numero di pressioni, punto di partenza x0 e y0, xor dei primi sei; poi il secondo dito
x2, y2, giù, e un controllo su tutti. Per simulare un tocco si scrive lì (senza troncare il file: chi legge vedrebbe il dito alzarsi).

## File di Apple

Il **firmware** (`zephyr2.bin`) è di Apple e non è qui: l'installatore lo legge dall'iPad (`/usr/share/firmware/multitouch/`) e lo mette solo nel Linux di
quell'iPad. La **calibrazione** è diversa per ogni iPad: `touchd` la legge a ogni avvio dalla NOR, `syscfg`, voce `MtCl`.

## Accensione

1. PMU: LDO10 a 3,0 V (reg 0x27 = 0x1a, acceso col bit 0x10 del reg 0x15); clock a 32 kHz (reg 0x50 = 0x53, quel valore esatto: con altri il firmware non
   parte).
2. Pin: ATN P2.5 in ingresso con cattura del fronte; CS P6.1 alto; enable_download P1.7 basso; reset P2.4 basso 120 ms, poi alto.
3. SPI in modo 0. Saluto `1A A1`, risposta `1F01`.
4. Firmware, risposta `4BC1`; calibrazione a `0x1000C000`, a pezzi da 0x3F0 byte al massimo, ognuno `4BC1`.
5. Quattro registri da correggere, ognuno `4AD1`; poi avvio a `0x10001800` e rilascio di enable_download.
6. Interrogazione `E2`, poi frame con `EB` ogni volta che ATN si abbassa.

Due cose da non fare: abilitare l'interrupt del pin ATN verso la CPU (`GPIOIC_ENABLE`), perché nessuno lo serve e l'iPad si blocca: si legge solo la
cattura (`GPIOIC_INTSTS`). E dare al controllore meno di 3,0 V.

Tra le due letture di un frame serve una pausa di 5 ms (`touchd -g 5`). Misurato sull'iPad: con la pausa 819 frame e nessun errore; senza, il 13% arriva
spostato di un byte e il controllore si ferma fino a 5 secondi. Con la pausa arriva un frame ogni 31 ms circa.

## Prove

`../test/test_touchd.py` usa un controllore simulato (`../test/z2_mock.h`) e due catture vere (`../test/dati/`). Il protocollo segue quello ricostruito da
[openiBoot](https://github.com/iDroid-Project/openiBoot) (`multitouch-z2.c`): per questo la cartella è sotto GPL-3.0 o successiva.
