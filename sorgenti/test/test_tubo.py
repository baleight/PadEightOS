import select,sys,socket,tempfile,threading,time,struct,subprocess,os
sys.argv=['tubo.py','127.0.0.1','3199','127.0.0.1']; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../servizi'))
F=os.path.join(tempfile.gettempdir(),'ipad-prova-tubo.mkv')
if not os.path.exists(F): subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc=s=640x360:r=25:d=40','-f','lavfi','-i',"aevalsrc=floor(t*20)/1000|floor(t*20)/1000:s=48000:d=40",'-c:v','libx264','-preset','ultrafast','-c:a','pcm_s16le','-f','matroska',F],check=True)
import tubo
tubo.info=lambda v:{"titolo":"x","durata":40000,"da":0,"f":[(F,{},True,True)]}
srv=tubo.Srv(("127.0.0.1",3199),tubo.Req); threading.Thread(target=srv.serve_forever,daemon=True).start()
# finto suono: consuma in tempo reale come l'iPad e annota (istante, valore del campione)
log=[]; live=[0]
def au():
    l=socket.socket(); l.setsockopt(1,2,1); l.bind(("127.0.0.1",3130)); l.listen(4)
    while True:
        c,_=l.accept(); live[0]+=1; t=time.monotonic(); n=0; c.settimeout(5)
        try:
            po=select.poll(); po.register(c,select.POLLIN)
            while True:
                if any(e&select.POLLERR for _,e in po.poll(5000)): break
                b=c.recv(1920)
                if not b: break
                n+=len(b); v=struct.unpack_from('<h',b[:len(b)//4*4],0)[0]; log.append((time.monotonic(),v*1000/32768*50/1000)); d=t+n/192000-time.monotonic()
                if d>0: time.sleep(d)
        except OSError: pass
        live[0]-=1; c.close()
threading.Thread(target=au,daemon=True).start(); time.sleep(.2)
s=socket.create_connection(("127.0.0.1",3199)); s.sendall(b"GET /flusso?v=AAAAAAAAAAA&t=0&a=1&w=640 HTTP/1.0\r\n\r\n"); f=s.makefile('rb')
while f.readline()!=b"\r\n": pass
def fr():
    s.sendall(b"n"); h=f.read(12); n,p,d=struct.unpack("<III",h); f.read(n); return p
def play(sec):
    t=time.monotonic(); p=None; k=0
    while time.monotonic()-t<sec: p=fr(); k+=1
    return p,k
def aud(): return log[-1][1]
p,k=play(3); print('dopo 3 s: video',p,'audio',round(aud(),2),'fotogrammi',k); assert abs(aud()*1000-p)<450 and k>50
s.sendall(b"p"); t=time.monotonic(); time.sleep(.15); assert live[0]==0,'audio non tagliato'; n=len(log); time.sleep(2); assert len(log)==n; print('pausa: silenzio entro 150 ms')
s.sendall(b"r"); t=time.monotonic(); q=fr(); print('ripresa in ms',round((time.monotonic()-t)*1000),'da',p,'a',q); assert 0<=q-p<=200
p,k=play(2); print('video',p,'audio',round(aud(),2)); assert abs(aud()*1000-p)<450
s.sendall(b"m"); time.sleep(.2); assert live[0]==0; play(1); s.sendall(b"a"); p,k=play(1.5); print('muto/audio: video',p,'audio',round(aud(),2)); assert abs(aud()*1000-p)<450
s.sendall(b"np"); f_ok=True; time.sleep(.5); s.sendall(b"r"); f.read(struct.unpack("<III",f.read(12))[0]); play(.5)
f.close(); s.close(); time.sleep(.6); assert live[0]==0 and subprocess.run(['pgrep','-f',F],capture_output=True).returncode==1; print('chiusura pulita. TUTTO OK')
