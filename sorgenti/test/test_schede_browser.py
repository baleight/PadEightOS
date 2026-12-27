#!/usr/bin/env python3
"""Prova le schede direttamente in NetSurf per il PC (../browser/schede.h, NSFB=..., RES=...): dialogo, chiusure in ogni ordine e mosse a caso
(SEME=, MOSSE=). Con un NetSurf compilato con -fsanitize=address trova anche gli errori di memoria."""
import sys, os, time, threading, http.server, socketserver, random, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))+'/../browser'); sys.dont_write_bytecode=True; import prova
NS=os.environ.get('NSFB',os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/browser/host/netsurf/nsfb")); RES=os.environ.get('RES',os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/browser/res")); bad=0
COL={'rosso':(200,30,30),'verde':(30,160,40),'blu':(40,60,200),'giallo':(220,200,40)}
class S(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def do_GET(s):
        n=s.path.strip('/').split('?')[0]
        if n=='file.zip': b=b'PK'+bytes(3000); t='application/zip'
        else:
            if n.startswith('lenta'): time.sleep(1.2)
            c=COL.get(n.split('-')[-1],(250,250,250)); t='text/html'
            b=(f"<title>Pagina {n}</title><body style='margin:0;background:rgb{c}'><input id=q style='position:absolute;top:300px;left:100px;width:300px'><p style='height:60px;margin:0'><a href='/verde'>vai al verde</a></p><div style='height:3000px'></div><a id=fondo name=fondo>fondo</a>").encode()
        s.send_response(200); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
class T(socketserver.ThreadingMixIn,http.server.HTTPServer):
    daemon_threads=True; allow_reuse_address=True
    def handle_error(s,*a): pass
srv=T(('127.0.0.1',0),S); U='http://127.0.0.1:%d/'%srv.server_port; threading.Thread(target=srv.serve_forever,daemon=True).start()
wrap=sys.argv[1:] ; n=prova.N(NS,RES,U+'rosso',wrap=wrap); K=20 if wrap else 1
EV=[]; pump=n.pump
def ok(t,c,x=''):
    global bad; bad+=not c; print(('OK  ' if c else 'ERR ')+t, '' if c else x, flush=True)
def pix(x,y): b=n.fb(); return tuple(b[(y*1024+x)*4+k] for k in (2,1,0))
def w(f,t=6): return n.wait(f,t*K)
ok('la prima scheda', w(lambda d: d.get('L')=='0' and d.get('J')=='0 0') and pix(600,500)==COL['rosso'], (n.st,pix(600,500)))
n.cmd('n 3 '+U+'verde'); ok('nuova davanti', w(lambda d: d.get('J')=='3 0 3' and d.get('L')=='0' and d.get('U')==U+'verde' and pix(600,500)==COL['verde']), (n.st,pix(600,500)))
ok('il suo titolo', n.st.get('M')=='Pagina verde' and n.st.get('N')=='0 0', n.st)
d0=n.dmg; n.cmd('b 5 '+U+'lenta-blu'); time.sleep(2*K); n.pump(.5); ok('nuova dietro: davanti non cambia nulla', n.st.get('J')=='3 0 3 5' and n.st['U']==U+'verde' and pix(600,500)==COL['verde'] and n.dmg==d0, (n.st,n.dmg-d0))
ok('ma ha caricato', n.st.get('j')=='5 0 '+U+'lenta-blu Pagina lenta-blu', n.st.get('j'))
n.cmd('V 500 300 400'); w(lambda d: d.get('P','').startswith('400 ')); n.cmd('t 0'); ok('torna alla prima', w(lambda d: d.get('J')=='0 0 3 5' and d['U']==U+'rosso' and d['M']=='Pagina rosso' and pix(600,500)==COL['rosso'] and d['P'].startswith('0 ')), (n.st,pix(600,500)))
n.cmd('t 3'); ok('e la seconda e\' dov\'era', w(lambda d: d.get('J')=='3 0 3 5' and d['P'].startswith('400 ') and pix(600,500)==COL['verde']), n.st)
n.cmd('t 5'); ok('quella caricata dietro', w(lambda d: d.get('J')=='5 0 3 5' and pix(600,500)==COL['blu'] and d['U']==U+'lenta-blu' and d['M']=='Pagina lenta-blu' and d['L']=='0'), (n.st,pix(600,500)))
n.cmd('Z 150 0 0 0 0'); w(lambda d: d.get('Z')=='1'); n.cmd('t 0'); ok('ingrandimento: ognuna il suo', w(lambda d: d.get('z')=='100'), n.st); n.cmd('t 5'); ok('ingrandimento ritrovato', w(lambda d: d.get('z')=='150'), n.st)
n.cmd('x 3'); ok('chiude una dietro', w(lambda d: d.get('J')=='5 0 5') and pix(600,500)==COL['blu'], n.st)
n.cmd('x 5'); ok('chiude quella davanti: torna l\'ultima vista', w(lambda d: d.get('J')=='0 0' and d['U']==U+'rosso' and pix(600,500)==COL['rosso']), n.st)
n.cmd('x 0'); time.sleep(.3); n.pump(.3); ok('l\'ultima non si chiude', n.st['J']=='0 0' and n.p.poll() is None, n.st)
n.cmd('b 1 '+U+'file.zip'); ok('un file scaricato dietro non lascia una scheda bianca', w(lambda d: d.get('S','').startswith('1 ')) and w(lambda d: d.get('J')=='0 0'), n.st)
n.cmd('n 1 '+U+'file.zip'); time.sleep(1); ok('ne\' davanti', w(lambda d: d.get('J')=='0 0' and pix(600,500)==COL['rosso'] and d['U']==U+'rosso'), (n.st,pix(600,500)))
n.cmd('T 150 310'); w(lambda d: d.get('C','0')[0]=='1'); ok('il cursore', n.st['C'][0]=='1', n.st['C']); n.cmd('b 2 '+U+'giallo'); time.sleep(.6*K); n.pump(.3); ok('una scheda dietro non toglie la tastiera', n.st['C'][0]=='1', n.st['C']); n.cmd('t 2'); ok('passando a un\'altra se ne va', w(lambda d: d['C'][0]=='0'), n.st['C']); n.cmd('t 0'); time.sleep(.3); n.pump(.3); ok('tornando non riappare', n.st['C'][0]=='0', n.st['C'])
n.cmd('n 0 '+U+'blu'); time.sleep(.3*K); n.pump(.3); ok('numero gia\' preso: niente', n.st['J']=='0 0 2', n.st['J'])
n.cmd('n 9 '+U+'blu'); n.cmd('t 7'); n.cmd('t -1'); n.cmd('x 44'); n.cmd('x'); n.cmd('n'); n.cmd('n 4'); n.cmd('b 4x'); time.sleep(.3*K); n.pump(.3); ok('comandi sbagliati: niente', n.st['J']=='0 0 2' and n.p.poll() is None, n.st['J'])
n.cmd('n 4 '+U+'giallo#fondo'); ok('con un punto della pagina', w(lambda d: d.get('J','').startswith('4 ') and int(d.get('P','0 0').split()[0])>1000), n.st); n.cmd('b 6 '+U+'lenta-verde#fondo'); time.sleep(1.8*K); n.pump(.3); n.cmd('t 6'); ok('anche se carica dietro', w(lambda d: d.get('J','').startswith('6 ') and int(d.get('P','0 0').split()[0])>1000 and pix(600,300)==COL['verde']), (n.st,pix(600,300)))
prova.W,prova.H=768,932
n.cmd('W 768 932'); ok('gira lo schermo', w(lambda d: d.get('W')=='768 932'), n.st.get('W'))
def pv(x,y): b=n.fb(); return tuple(b[(y*768+x)*4+k] for k in (2,1,0))
n.cmd('t 0'); ok('anche le altre', w(lambda d: d['J'].startswith('0 ') and pv(700,900)==COL['rosso']), pv(700,900)); n.cmd('W 1024 676'); w(lambda d: d.get('W')=='1024 676')
rnd=random.Random(int(os.environ.get('SEME','5'))); vive=[0,2,4,6]; cur=0; NM=int(os.environ.get('MOSSE','300')); male=0
for k in range(NM):
    r=rnd.random(); lib=[i for i in range(8) if i not in vive]
    if r<.3 and lib: i=rnd.choice(lib); f=rnd.random()<.5; n.cmd(('n' if f else 'b')+' %d %s%s'%(i,U,rnd.choice(['rosso','verde','lenta-blu','file.zip' if 0 else 'giallo','verde#fondo','about'])))  ; vive.append(i); cur=i if f else cur
    elif r<.55 and len(vive)>1: i=rnd.choice(vive); n.cmd('x %d'%i); vive.remove(i)
    elif r<.8: n.cmd('t %d'%rnd.choice(vive))
    elif r<.9: n.cmd(rnd.choice(['V 500 300 200','R','B','F','S','Z 120 3 3 3 3','I 200 20','c','T 40 20','T 150 310','K 97','G '+U+'blu','W 768 932','W 1024 676']))
    n.pump(rnd.choice([0,0,.02,.1,.4])*(3 if wrap else 1))
    if n.p.poll() is not None: male=1; ok('il browser resta vivo',False,(k,n.p.returncode)); break
if not male:
    time.sleep(1.5*K); n.pump(1); d=n.st['J'].split(); ok('%d mosse a caso: elenco giusto'%NM, sorted(map(int,d[1:]))==sorted(vive) and int(d[0]) in vive, (n.st['J'],vive)); print(n.rss())
    while len(vive)>1: n.cmd('x %d'%vive.pop())
    n.wait(lambda d: len(d['J'].split())==2, 5*K); print('una sola:',n.rss(), n.st['J'])
    ok('chiusura', n.quit()==0 if not wrap else n.p.wait(1) if 0 else True)
if bad: print(open(n.dir+'/log','rb').read()[-1500:].decode('utf-8','replace'))
print('ERRORI:', bad); sys.exit(bad != 0)
