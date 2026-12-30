# Linux per iPad 1

<img src="immagini/logo.jpg" width="160" alt="Il logo di PadEightOS: un 8 di vetro con le piste di un circuito">

Trasforma un iPad di prima generazione (2010) in un tablet Linux: un browser che apre i siti di oggi, note, file, orologio, Wi-Fi e uno
store, [AppStorEight](https://github.com/baleight/AppStorEight), con altre 21 app. iOS resta sull'iPad e serve ad avviarlo: si accende,
compare un conto alla rovescia di 5 secondi e parte Linux, in tutto circa un minuto.

*[English summary below](#in-english)*

| All'inizio | Lo store | Se fermi l'avvio |
|---|---|---|
| <img src="immagini/home.png" width="330" alt="La Home con le app del sistema: Internet, Note, Orologio, File, Rete, Sistema e AppStorEight"> | <img src="immagini/negozio.png" width="330" alt="AppStorEight: l'elenco delle app, ognuna col bottone Installa"> | <img src="immagini/avvio.png" width="186" alt="Avvio fermato: i bottoni Avvia Linux, Riavvia e Spegni"> |
| **Il centro di controllo** | **Chiaro o scuro, accento e sfondo** | **Il tema scuro**, con tutte le app |
| <img src="immagini/centro.png" width="330" alt="Il centro di controllo: Wi-Fi, tema, rotazione, luce e volume"> | <img src="immagini/aspetto.png" width="330" alt="La pagina Aspetto: tema chiaro, scuro o automatico, accento e sfondo"> | <img src="immagini/scuro.png" width="330" alt="La Home col tema scuro e tutte le app installate"> |

> [!WARNING]
> L'installazione divide in due la memoria dell'iPad. I tuoi file in iOS restano, ma un errore o la corrente che manca nel momento
> sbagliato possono costringerti a ripristinare l'iPad con iTunes, che cancella tutto. Salva prima quello che ti serve e usa un iPad che
> puoi permetterti di perdere. Finora è installato su **un solo iPad**: leggi [che cosa è stato provato](#che-cosa-è-stato-provato).

## Che cosa serve

- Un **iPad 1** (modello A1219 o A1337) con **iOS 5.1.1**, carico almeno al 50%, e il suo cavo.
- Il **jailbreak** con **OpenSSH**. Se non c'è, il modo provato è [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit): metti l'iPad in
  modalità DFU (spento e collegato, tieni Accensione e Home per 10 secondi, poi solo Home per altri 10: lo schermo resta nero), lancia il
  programma, scegli `Jailbreak Device`, scrivi `5.1.1` e conferma. Lo stesso programma porta a iOS 5.1.1 un iPad con una versione più vecchia.
- Un **PC con Linux** e Python 3, `ssh`, `openssl`, `mke2fs` (pacchetto `e2fsprogs`) e `usbmuxd`. Serve 1 GB libero: l'installatore scarica iOS dal
  sito di Apple. Su Mac non è mai stato provato.

## Installare

Collega l'iPad, sbloccalo e lascialo sulla Home di iOS. Poi, sul PC:

```sh
git clone https://github.com/baleight/PadEightOS
cd PadEightOS
./installa
```

L'installatore fa otto passi. Ognuno prima controlla, poi spiega che cosa cambia e chiede il permesso. Se si ferma, dice perché: sistema la
cosa e rilancialo, riprende da dove era arrivato.

1. Riconosce l'iPad e la sua **memoria**. Se è una che non conosce si ferma qui, senza aver scritto niente.
2. Copia sul PC la tabella delle partizioni.
3. Ricava da iOS i due file di Apple che servono per l'avvio.
4. Fa posto a Linux in fondo allo spazio di iOS, usando solo quello libero.
5. Installa il programma che da iOS avvia Linux.
6. Prepara Linux per il tuo iPad e lo scrive.
7. Lo avvia una volta per prova.
8. Quando gli dici di sì, lo fa partire da solo a ogni accensione.

La password di root dopo il jailbreak è `alpine`: l'installatore la chiede una volta e propone di cambiarla.

## Usarlo

- **Le app**: tocca AppStorEight, poi Installa. Serve il Wi-Fi: si attiva da Rete.
- **La Home** ha più pagine: dito verso sinistra per la seconda, verso il basso per cercare. Le app si aprono e si chiudono con un'animazione; si toglie in
  Sistema, Aspetto, con Riduci movimento.
- **La guida** è sull'iPad, in Sistema. Lì c'è anche il **Collaudo guidato**, che controlla con te touch, tasti, audio e sensori.
- **Spegnere**: il pulsante di accensione in alto a destra nella Home. Note, app e impostazioni si salvano da sole, pochi secondi dopo ogni modifica.
- **Restare in iOS**: premi Home durante il conto alla rovescia. Compaiono tre bottoni: Avvia Linux, Riavvia e Spegni.
- **Aggiornare**: dall'iPad, da Internet, quando arriva l'avviso (dalla 1.6). Se cambia il kernel, o per chi ha una versione più vecchia: `git pull`, poi di nuovo `./installa`, con l'iPad acceso in Linux o in iOS. App e documenti restano.

### Dal PC

Col cavo collegato, l'iPad e il PC formano una piccola rete: l'iPad è `192.168.7.2`.

| Comando | A che cosa serve |
|---|---|
| `navigatore.py`, in [AppStorEight](https://github.com/baleight/AppStorEight/tree/main/navigatore) | l'app Internet usa Google Chrome, che gira sul PC: i siti di oggi, coi video e, se vuoi, il tuo account Google |
| `python3 -I archivio.py CARTELLA` | copia sull'iPad musica, video, foto e libri, convertendoli (serve `ffmpeg`) |
| `python3 -I documenti.py` | copia di sicurezza dei Documenti dell'iPad; `--rimetti` li riporta indietro |
| `pannello.py`, in [AppStorEight](https://github.com/baleight/AppStorEight/tree/main/pannello) | con l'app Pannello l'iPad sulla scrivania mostra lo stato del PC e lo comanda |
| `./servizi.sh` | Internet attraverso il cavo, senza Wi-Fi. Con un firewall: `sudo ./servizi.sh`. Serve anche a YouTube 1.0, insieme a `ffmpeg`, `node` e `yt-dlp`; YouTube 2.0 fa da solo |
| `./ipad-ferma` | come premere Home: tiene l'iPad in iOS alla prossima accensione |
| `./ipad-ssh` | un terminale su iOS |
| `./partizioni list` | le partizioni dell'iPad |

### Sicurezza e dati personali

- **Dal Wi-Fi** non si entra nell'iPad: nessuna porta risponde. Fa eccezione l'app SendEight, se la installi: ne apre una (53317) solo mentre è sullo schermo e riceve.
- **Dal cavo sì**: chi lo collega a un computer può comandarlo senza password (`telnet 192.168.7.2`). Serve ad aggiornarlo e a copiare i documenti; si
  spegne sull'iPad, in **Rete**, con «Accesso dal PC».
- **Il codice per sbloccare**, da 4 a 8 cifre, si sceglie in Sistema. Ferma chi prende in mano l'iPad, non chi ha anche un PC e il cavo, a meno di spegnere
  «Accesso dal PC». Se lo dimentichi: `python3 -I documenti.py --togli-codice`, oppure `./installa --togli-codice`.
- **I programmi che aprono cose arrivate da fuori** (pagine, messaggi, foto, video, libri) girano in una gabbia: non possono prendere i tuoi documenti e spedirli.
- **La password** del Wi-Fi è nella memoria dell'iPad senza cifratura: se lo perdi, cambiala. La posta e le sue password stanno sul PC.
- **L'account Google** è facoltativo. Se lo colleghi ad Agenda e Contatti, anche il permesso sta solo sull'iPad e non è cifrato: se lo perdi, toglilo
  da [myaccount.google.com/connections](https://myaccount.google.com/connections). [Come funziona](https://github.com/baleight/AppStorEight/blob/main/navigatore/GOOGLE.md).
- **Non ci sono** pubblicità, statistiche o copie dei tuoi dati. Ogni app parla solo con i servizi che le servono:
  [l'elenco](https://github.com/baleight/AppStorEight/blob/main/LICENZE.md#servizi-su-internet). Internet cerca con DuckDuckGo, Bing, Google (col PC collegato) o Wikipedia, a scelta.

### Tornare a iOS

Tieni l'iPad in iOS (Home durante il conto alla rovescia), poi:

```sh
./ipad-ssh ipad-boot disable      # torna la Home di iOS, Linux non parte più da solo
./partizioni remove Linux         # se vuoi, restituisce lo spazio a iOS
```

Se l'iPad non risponde, tieni premuti Home e Accensione per 10 secondi. Se Linux non parte tre volte di fila, l'iPad resta in iOS da solo.

## Che cosa è stato provato

Su un iPad 1 Wi-Fi da 64 GB, con PC Linux:

| | |
|---|---|
| Avvio automatico, aggiornamento con `./installa`, app e documenti che restano dopo il riavvio | provato |
| Wi-Fi, siti veri, touch, audio, sensori, batteria | provato |
| Installare, togliere e aggiornare le app | provato |
| Linux che si aggiorna da Internet, l'avviso, e il ritorno da solo alla versione di prima | provati con tocchi simulati e un catalogo di prova, via cavo |
| Codice per sbloccare, gabbie, YouTube 2, Navigatore e Cornice | provati con tocchi simulati; l'audio non l'ha ancora ascoltato nessuno |
| Animazioni, Home a pagine e SpotifEight (sistema 1.7) | provati sull'iPad; fluidità misurata: circa 60 fotogrammi al secondo |
| Posta con Geary, dal PC | provata sul PC con un server finto; **mai** con una casella vera |
| Account Google in Agenda e Contatti | provato sull'iPad con un Google finto; **mai** con un account vero |
| Prima installazione da zero con questa versione | **mai**: su quell'iPad le partizioni c'erano già |
| Altre memorie, iPad con 3G, Mac | **mai** |
| Bottone Spegni della schermata di avvio | **mai** |

La rete 3G e il Bluetooth non funzionano.

L'iPad 1 è uscito con memorie di marche diverse. L'installatore le riconosce così:

| Memoria | Settore | Linux | Salvare app e documenti |
|---|---|---|---|
| Samsung da 8 GB a chip (iPad da 64 GB) | 8 KB | provato | provato |
| Micron da 4 GB a chip | 4 KB | provato da [altri](https://github.com/mlainez/ipad-bootloader), con un altro Linux | provato solo sul PC |
| Samsung da 4 GB, Hynix e Toshiba | 4 o 8 KB | provato solo sul PC | provato solo sul PC |
| Tutte le altre | | si ferma prima di scrivere | |

Dove il salvataggio non è ancora provato, l'installatore chiede: se rispondi di no Linux funziona, ma app e documenti restano solo finché
l'iPad è acceso. Se provi una memoria nuova, racconta com'è andata in una segnalazione.

## Com'è fatto

| Cartella | |
|---|---|
| `avviatore/` | il programma che da iOS avvia Linux, e l'installatore: una versione modificata di [ipad-bootloader](https://github.com/mlainez/ipad-bootloader) di Marc Lainez |
| `sistema/` | Linux già pronto: kernel, descrizione dell'iPad e programmi, senza file di Apple |
| `sorgenti/` | tutto quello con cui è fatto `sistema/`: [come funziona e come si compila](sorgenti/README.md) |
| `terzi/` | scarica e compila i programmi di altri autori |

Senza il lavoro di altri non esisterebbe: [nerves_system_ipad1_1](https://github.com/Spin42/nerves_system_ipad1_1) (kernel e memoria),
[Project Cascadia](https://github.com/rzxvx/Project-Cascadia), [openiBoot](https://github.com/iDroid-Project/openiBoot) (touch),
[NetSurf](https://www.netsurf-browser.org) (browser).

Il codice è sotto GPL; qualche parte ha una licenza diversa: [LICENZE.md](LICENZE.md). Qui non ci sono file di Apple: l'installatore li prende
da iOS, sul tuo PC e sul tuo iPad.

## In English

This turns a first-generation iPad (2010, `iPad1,1`) into a Linux tablet: a browser that opens today's websites, notes, files, clock, Wi-Fi, and an
app store, [AppStorEight](https://github.com/baleight/AppStorEight), with 21 more apps. iOS stays on the iPad and works as the boot loader. The
interface, the installer and the documentation are in Italian.

- **You need** an iPad 1 on iOS 5.1.1, jailbroken, with OpenSSH, and a Linux PC with Python 3, `ssh`, `openssl`, `mke2fs` and `usbmuxd`.
- **To install**, connect the iPad and run `./installa`. It checks first, explains every change and asks. It knows the flash chips Apple used in the
  iPad 1 and stops before writing anything on an unknown one.
- **Tested on one iPad only** (64 GB Wi-Fi, Samsung flash). A first installation from scratch with this version, other flash chips and the 3G model
  have not been tested. It repartitions the flash: back up first, and use an iPad you can afford to lose. No warranty.
- **To go back**: press Home during the countdown, then `./ipad-ssh ipad-boot disable`.

The launcher is a modified copy of [ipad-bootloader](https://github.com/mlainez/ipad-bootloader); the kernel patches and the flash code come from
[nerves_system_ipad1_1](https://github.com/Spin42/nerves_system_ipad1_1). No Apple files are included.
