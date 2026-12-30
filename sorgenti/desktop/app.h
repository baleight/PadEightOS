// app.h - che cos'e' un'app: il contratto fra ipadui (mod.h) e le app, quelle del sistema e quelle a parte (../app).
// Ogni app riempie una "struct app". Le voci lasciate vuote non fanno niente: chi chiama non deve controllare.
#define APP_API 2               // cambia solo quando le app gia' compilate non vanno piu' bene; in fondo a struct app si puo' aggiungere
enum { APP_DARK = 1,            // sempre scura, qualunque sia il tema (vedi anche dark)
       APP_USKB = 2,            // tastiera americana con Esc, Tab e Ctrl
       APP_TAP2 = 4,            // due tocchi di fila ingrandiscono, o tornano indietro (vedi zoom)
       APP_SALE = 8 };          // la sua seconda schermata sale dal basso sopra la prima, e chiudendola scende (moto.h)
enum { T_DOWN,                  // il dito si appoggia dove non ci sono bottoni: 1 = i prossimi movimenti sono miei, fino a T_UP o T_CANCEL
       T_MOVE, T_UP, T_CANCEL,
       T_GRAB,                  // il dito, appoggiato su un bottone, si sta spostando: 1 = d'ora in poi e' un T_MOVE mio
       T_HOLD,                  // fermo da mezzo secondo su un bottone: 1 = servito, al rilascio non succede altro
       T_SWIPE,                 // alzato dopo essersi spostato (x, y: di quanto), e nessuno l'aveva preso: 1 = servito
       T_TAP };                 // un tocco sulla pagina che si legge (leggi.h): 1 = servito, senno' si gira pagina
enum { L_HOME, L_LOCK, L_BED };  // dove va la riga: Home, schermata di blocco, comodino
#ifdef UI_TEST                                  // un programma suo, accanto al modulo
#define PROG(id, n) NSDIR "/" n
#else
#define PROG(id, n) APPDIR "/" id "/" n
#endif
struct scroll; struct keydef; struct icon;
struct ap_word { short id; const char *name, *also, *kind; };       // il bottone che la apre; il nome; altre parole per trovarla; che cos'e', se non "App"
struct app {
    int api, size; const char *id, *name;       // "calc", "Calcolatrice"
    const char *tile;                           // il nome sotto l'icona, se quello intero non ci sta
    short home, ord;                            // il bottone della Home (0: non c'e') e il suo posto
    unsigned flags; unsigned char scr[8];       // le sue schermate, poi 0
    const struct ap_word *words;                // per Cerca: i nomi con cui si trova, e le parti dell'app; finisce con una voce vuota
    const char *seek[2]; short seek_w[2], find_ord;     // i bottoni in basso di Cerca e quanto sono larghi; il posto dei suoi risultati
    int *ev[2];                                 // descrittori da aspettare: valgono -1 quando sono chiusi
    const struct icon *sym; short hue;          // l'icona: il simbolo (icona.h, fatto da genfont icona NOME) e la tinta, 0..AS_HUES-1 (tema.h); senza simbolo c'e' l'iniziale
    void (*icon)(int x, int y, int s, unsigned c, unsigned bg);     // qualcosa in piu' sull'icona, larga s: il giorno, i messaggi da leggere; c e bg: i colori del simbolo e del fondo
    void (*start)(void);                        // appena caricata
    void (*stop)(void);                         // sta per essere tolta: ferma i suoi programmi
    void (*close)(void);                        // chiusa dalle app recenti
    int (*reopen)(int s);                       // riaperta dalle app recenti: si torna alla sua schermata s; 0 = come toccando l'icona
    void (*save)(void);                         // salva adesso: l'interfaccia o l'iPad si spengono
    void (*leave)(int to);                      // si passa alla schermata to (anche un'altra delle sue)
    void (*enter)(int from);
    void (*layout)(void);                       // i bottoni della schermata, con add() e nav()
    void (*draw)(void);
    int (*dark)(void);                          // 1 = la schermata di adesso e' scura con qualunque tema (un film, una foto intera)
    const char *(*title)(char *b, int n);       // la scritta in alto; se manca, name
    int (*action)(int id);                      // un bottone toccato: 1 = era suo
    int (*confirm)(int act);                    // risposta si' a una domanda fatta con ask()
    int (*back)(void);                          // Indietro: 1 = fatto; 0 = si esce, tornando a chi l'aveva aperta o alla Home
    int (*kb)(void);                            // 1 = serve la tastiera
    void (*key)(const struct keydef *k, int sp, int c);     // un tasto: sp = speciale (K_...), senno' il carattere c
    const char *(*typing)(void);                // quello che si sta scrivendo, per suggerire le parole; 0 = niente suggerimenti
    void (*field)(int i);                       // il campo i (form.h) e' cambiato; -1 = Invio nell'ultimo
    struct scroll *(*scroller)(void);           // l'elenco che scorre col dito
    int (*touch)(int ev, int x, int y);         // T_...
    int (*pinch)(int ev, int x1, int y1, int x2, int y2);      // due dita: T_DOWN (1 = accettato), T_MOVE, T_UP
    int (*pick)(int ev, int x, int y);          // scegliere un testo da copiare: T_HOLD dito fermo (1 = comincia), T_MOVE, T_UP scelto, T_CANCEL non piu'
    int (*menu)(int *x, int *ya, int *yb);      // le voci del menu accanto al testo scelto, CM(COPY) e CM(PASTE), e dove sta il testo
    int (*copy)(char *o, int n);                // il testo scelto
    void (*paste)(void);                        // Incolla, dal menu
    int (*zoom)(int x);                         // 1 = quello che si vede si ingrandisce con zoom.h
    int (*turn)(int o);                         // lo schermo sta per girare nel verso o: 1 = no, resti cosi'
    void (*turned)(void);                       // ha girato, da orizzontale a verticale o viceversa: W e H sono cambiati (anche se non e' a schermo)
    void (*tick)(void);                         // a ogni giro
    void (*second)(void);                       // ogni secondo
    void (*reaped)(int pid);                    // un programma e' finito
    int (*busy)(void);                          // da sommare: 1 = lo schermo resta acceso; 2 = qualcosa si muove; 4 = si ascolta anche al buio: il Wi-Fi resta acceso e i tasti del volume vanno (dal sistema 1.2)
    int (*line)(int where, char *o, int n);     // un pezzo della riga sotto la data (L_...): quanti byte
    int (*open)(const char *path, int from);    // apre questo file, se e' dei suoi; from: la schermata da cui si apre (Indietro ci torna)
    void (*hush)(void);                         // silenzio: ferma quello che suona
    void (*sleep)(int on);                      // 1 = l'iPad si sospende, 0 = si risveglia, 2 = ogni tanto mentre dorme
    void (*find)(int load);                     // Cerca: 1 = rileggi i tuoi dati, 0 = aggiungi con fd_add() quelli per cui fd_all() dice di si'
    int (*found)(int i);                        // si apre il risultato i; da -1 in giu', le voci di words: 0 = basta il loro bottone
    void (*lookup)(int k, const char *q);       // cerca le stesse parole da un'altra parte: il bottone k di seek
    const unsigned *(*row)(int y);              // le righe da y a y + 3 dello schermo, se l'app le disegna senza passare da bb (i filmati)
    int (*link)(int at);                        // nella pagina che si legge: 1 = la parola che comincia in at si puo' toccare, e va in blu
    void (*page)(void);                         // le pagine da leggere sono immagini (bk_img) e bisogna mostrare quella di adesso (bk_page)
    int (*suggest)(const char *t, char o[3][64]);       // campi FM_WHO (form.h): i nomi, al massimo tre, che cominciano come t; quanti
    int (*chosen)(int i, char *o, int n);       // e' stato toccato il nome i: in o quello da scrivere al suo posto; 0 = niente
    void (*file)(const char *path);             // il file scelto dopo f_choose(); 0 = nessuno
};
