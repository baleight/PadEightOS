# Linux 6.12.123 per iPad 1

- `0001`-`0009`: le modifiche di [nerves_system_ipad1_1](https://github.com/Spin42/nerves_system_ipad1_1) (GPL-2.0): timer, watchdog, I2C, SDIO per il Wi-Fi,
  batteria, luminosità, correzioni per il firmware di Apple del BCM4329, device tree.
- `config`: la configurazione, con le protezioni del kernel accese: codice in sola lettura, controlli su stack, copie e memoria, filtro delle chiamate (seccomp, per la
  gabbia di `../desktop/gabbia.h`). `k48ap.dts`: il device tree, con la riga di avvio del kernel (`bootargs`) e le zone di RAM riservate.
- `trampoline.S`: i primi 4 KB del payload, per riferimento; quello usato è in `../../avviatore/devices/ipad1_1/`.

La serie 6.12 riceve ancora le correzioni di sicurezza. Per passare a una versione nuova: impronta e nome in `../../terzi/scarica.sh`, `../../terzi/compila.sh` e
`../percorsi.sh`, poi si guarda che le modifiche si applichino.

Compilare: `../../terzi/compila.sh kernel`, poi `../build-sistema.sh`. Nella versione del kernel non finiscono nome, computer e data di chi compila.

Il Wi-Fi sono tre moduli (`brcmutil`, `brcmfmac`, `brcmfmac-wcc`) che carica `/bin/wifi`: `brcmfmac` vuole `feature_disable=0x2000`, altrimenti le reti WPA2/WPA3
rifiutano il collegamento. Il suo firmware è di Apple e non è qui: l'installatore lo legge dall'iPad (`/usr/share/firmware/wifi/4329b1/duo.bin` e `duo.txt`) e ci
scrive l'indirizzo Wi-Fi di quell'iPad.

L'initramfs è compresso in xz col filtro ARM (`CONFIG_RD_XZ`): kernel, device tree e initramfs insieme devono stare in 8 MB, il massimo che iBEC sa caricare.

Il touch, l'audio, i sensori e la memoria interna non passano dal kernel: li guidano i programmi del sistema da `/dev/mem`.
