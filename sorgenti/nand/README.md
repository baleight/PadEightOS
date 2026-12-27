# La memoria interna, senza iOS

Due programmi leggono e scrivono la NAND direttamente, mentre Linux è acceso. Il disco di iOS e il suo indice non si toccano mai.

`k48nand.c`, `k48nandw.c`, `k48dma.c` e `k48aes-neon.S` vengono da
[nerves_system_ipad1_1](https://github.com/Spin42/nerves_system_ipad1_1) e
[Project Cascadia](https://github.com/rzxvx/Project-Cascadia) (GPL-2.0); qui sono adattati a tutti i chip della tabella, letti dai registri (`id`), con pagine
da 4 o da 8 KB.

## memoria: documenti, impostazioni e app

`memoria.c` diventa `/bin/memoria`; la usa `/bin/memo` (`carica` all'avvio, `guardia` in secondo piano, `salva` subito).

- Scrive solo in blocchi liberi della riserva VSVFL di iOS. Un blocco si usa solo se è libero in ogni copia dei contesti di iOS, non è difettoso né speciale, ed è
  vuoto o già nostro.
- Due archivi separati: i documenti e le app (`-a`). Di ognuno due copie, su chip diversi quando si può. Ogni pagina ha un CRC e viene riletta; l'ultimo
  salvataggio buono non si cancella mai prima che il successivo sia completo.
- Quanto ci sta dipende dal chip (`memoria capienza`): 28,8 MB compressi per archivio sull'iPad da 64 GB, circa 9-10 MB su molti da 16.
- Un salvataggio intero scrive tutto l'archivio: per questo si parte pochi secondi dopo l'ultima modifica, a bassa priorità.
- Un ripristino completo di iOS cancella anche questi blocchi. I dati non sono protetti: la cifratura usa una chiave pubblica e serve solo al formato.

**Chip mai provati.** La lettura e la scrittura sono state provate su chip veri solo per il Samsung da 8 GB (questo progetto) e il Micron da 4 GB (gli autori
originali). Sugli altri `memoria` scrive solo se chi installa ha detto di sì (`/etc/memoria.si`); se no, app e documenti restano in RAM. Quando un chip nuovo supera
le prove vanno aggiornati insieme `provato()` in `memoria.c` e `tested` in `../../avviatore/devices/ipad1_1/flash_profile.h`.

Prove: `memoria_test.c` ha una NAND finta, per tutti i chip della tabella, con la corrente che manca a metà e i blocchi che si rompono. La lancia `build-memoria.sh`
prima di compilare (veloce con `SEMI=1 QUANTI=20 GIRI=4`).

## archivio: i file grandi

`archivio.c` diventa `/bin/archivio`: mostra in `/archivio`, in sola lettura, la cartella che `../../archivio.py` ha copiato dal PC nella partizione Linux, oltre
i primi 256 MB. La scrive iOS (circa 5 MB al secondo); Linux non scrive mai lì.

- Segue l'indice di iOS, serve i blocchi con NBD e il kernel monta un normale ext4. Circa 10 MB al secondo; un video ne chiede meno di 1.
- La NAND si tiene solo per il tempo di una richiesta (`/tmp/memoria.lock`), così `memoria` salva anche durante la lettura. Una volta per avvio
  `memoria controlla` la tiene più a lungo: in quel momento aprire un video può richiedere qualche secondo.
- Il superblocco si scrive per ultimo: un trasferimento interrotto non lascia un archivio a metà.

Prove: `../test/test_archivio.py`. Compila `build-archivio.sh`.
