# Audio

`suono.c` fa suonare l'iPad senza un driver nel kernel. `build.sh` lo compila in `rootfs-overlay/bin/suono`.

- Riceve campioni a 16 bit, stereo, 48000 Hz, da `/tmp/suono.sock` e, solo dal cavo USB, da `192.168.7.2:3130` (YouTube). Fino a 4 suoni insieme.
  `suono tono` fa una prova; `suono invia < file.pcm` suona un file; `suono info` mostra lo stato della presa delle cuffie.
- Volume in `/tmp/suono.vol`, da 0 a 16, 3 dB a passo: lo scrive l'interfaccia. Stato in `/tmp/suono.stato`.
- Codec e altoparlante si accendono solo mentre suona e si spengono 2,5 secondi dopo.
- A volume 0 si spegne l'amplificatore, i guadagni vanno al minimo e i dati diventano zeri: il minimo del mixer da solo si sente ancora.

## Hardware (dal device tree e dai driver di iOS 5.1.1)

- Codec CS42L61, i2c 0, indirizzo 0x4a; identità nei registri 1-3: `42 a6 10`. Reset sul pin 0x106 (`0xbfa00038`), muto dell'amplificatore sul pin 5
  (`0xbfa00014`), tutti e due attivi bassi.
- MCLK a 6 MHz dal PWM 0 (`0x83500000`: 2 e 2 tacche a 24 MHz, controllo `0x4003`).
- I2S0 `0x84500400`, padrone dei clock: `0x3000081`, 32 clock per campione. NCO 0 (`0xbf100100`) a 48000 x 32 Hz.
- DMA: CDMA canale 0x1a, FIFO `0x84500410`, richiesta 4, 16 bit, blocchi di 4. Anello di 64 KB in `0x4f690000`, comandi in `0x4f680000` (la seconda metà di
  `dma-pool`; la prima è della memoria interna).
- Gate: I2S0 0x21, AUDIO 0x1f, PWM 0x3c, CDMA 0x14.
- Guadagni analogici in complemento a due, 0 = 0 dB: 0x22 cuffie, 0x20 e 0x21 altoparlante. Mixer, attenuazione in dB: 0x44 e 0x45 cuffie, 0x63 e 0x67
  altoparlante.
- Cuffie: chip Mikey CD3282, i2c 0, 0x39; il bit 3 del registro 0x0c dice se lo spinotto è inserito. Si controlla solo mentre suona. Se il chip non risponde
  suona l'altoparlante.

Il microfono non c'è ancora.

Prove sul PC: `../test/test_suono.py` (dati intatti, mescolamento, volume, guasti). Sull'iPad: altoparlante, cuffie e audio di un video ascoltati davvero.
