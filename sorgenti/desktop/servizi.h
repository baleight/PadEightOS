// servizi.h - le funzioni che un'app offre alle altre e al sistema: SERV(tipo, nome, (argomenti)). Se l'app che la offre non c'e',
// la chiamata non fa niente e torna 0. Nelle app sono funzioni normali; nel sistema (mod.h) sono puntatori, messi a posto a ogni
// installazione. Niente guardia contro la doppia inclusione: mod.h la include piu' volte, ogni volta con un SERV diverso.
SERV(int, c_show, (double v))                           // Calcolatrice: si apre con questo numero
SERV(int, mp_look, (const char *q))                     // Mappe: si apre e cerca questo posto
SERV(int, d_open, (const char *path))                    // Disegno: riapre un suo disegno per continuarlo; 0 = non e' dei suoi
SERV(int, d_gone, (const char *path))                    // Disegno: quel file e' stato eliminato
SERV(int, m_playing, (void))                             // Musica: 1 = sta suonando (un brano, una radio, un podcast)
SERV(int, m_now, (char *t, int n, const char **sub))     // Musica: quello che c'e' da sentire, col titolo e la riga sotto; 0 = niente
SERV(void, m_toggle, (void))                             // Musica: pausa, o riprende
SERV(void, m_skip, (int d))                              // Musica: il prossimo (1) o quello prima (-1)
SERV(int, sp_playing, (void))                            // SpotifEight: le stesse quattro cose
SERV(int, sp_now, (char *t, int n, const char **sub))
SERV(void, sp_toggle, (void))
SERV(void, sp_skip, (int d))
SERV(void, sp_show, (void))                              // SpotifEight: si apre su quello che si ascolta
SERV(int, ag_show, (long day))                           // Agenda: si apre su quel giorno (quanti dal 1/1/1970)
SERV(int, co_bday, (int day, int nth, char *o, int n))   // Contatti: il compleanno numero nth di quel giorno (o puo' mancare): la scheda piu' uno, 0 = non ce n'e'
SERV(int, co_look, (int i))                              // Contatti: apre la scheda i
SERV(int, co_with, (const char *mail))                   // Contatti: chi ha quell'indirizzo, la scheda piu' uno; 0 = nessuno
SERV(int, co_new, (const char *name, const char *mail))  // Contatti: una scheda nuova, gia' cominciata
SERV(int, co_mail, (const char *q, int nth, int whole, char *name, int n, char *mail, int m))    // Contatti: l'indirizzo numero nth di chi si trova con q, o si chiama proprio cosi' (whole); 0 = non ce n'e'
SERV(int, yt_open, (const char *id))                     // YouTube: guarda questo video
SERV(int, wk_word, (const char *w))                      // Wiki: cerca la parola nel dizionario e apre la voce
SERV(int, wk_trad, (const char *s))                      // Wiki: traduce questo testo
SERV(int, po_ready, (void))                              // Posta: 1 = c'e' un account, si puo' scrivere
SERV(int, cp_new, (int kind, const char *to))            // Posta: comincia un messaggio: 0 all'indirizzo to, 4 col file to allegato
SERV(int, cp_uses, (const char *path))                   // Posta: 1 = quel file e' allegato alla bozza, non va cancellato
SERV(int, nv_open, (const char *url, int solo))          // Navigatore: apre l'indirizzo in Chrome, sul PC. Se il PC non c'e': con solo = 0 torna 0, e si usa Internet; con 1 ci va lo stesso, e la pagina si apre appena il PC risponde
SERV(int, te_via, (void))                               // la chiamava Aspetto quando Gleam era un'app: non la offre piu' nessuno, resta per il patto
SERV(int, nv_stato, (void))                              // Navigatore: 1 (c'e' l'app), piu' 2 se il PC e' collegato, piu' 4 se in Chrome si e' entrati con Google
