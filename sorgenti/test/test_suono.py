#!/usr/bin/env python3
"""test_suono.py - prova audio/suono.c sul PC con l'hardware finto (-DFINTO: quello che andrebbe al codec finisce in un file): campioni
intatti, volume, cuffie, zero davvero muto, piu' suoni insieme, un guasto."""
import os, socket, struct, subprocess, tempfile, time
QUI = os.path.dirname(os.path.abspath(__file__)); D = tempfile.TemporaryDirectory(prefix="suono-"); R = D.name
os.mkdir(R+"/g"); subprocess.run(["gcc", "-O1", "-w", "-DFINTO", f'-DDIR_RUN="{R}"', f'-DGABBIA="{R}/g"', "-o", R+"/s", QUI+"/../audio/suono.c", "-lm"], check=True)
p=subprocess.Popen([R+'/s','servizio']); time.sleep(.3)
def st(): return open(R+'/suono.stato').read().strip()
assert st()=='pronto'
open(R+'/suono.vol','w').write('7')
# 1 s di rampa: deve uscire identica e senza buchi
d=b''.join(struct.pack('<hh',(i%30000)+1,-(i%30000)-1) for i in range(48000))
t=time.time(); subprocess.run([R+'/s','invia'],input=d,check=True); time.sleep(.2); assert st()=='suona'; assert open(R+'/vol.applicato').read()=='7' if os.path.exists(R+'/vol.applicato') else True
time.sleep(.8); open(R+'/suono.vol','w').write('3'); time.sleep(.2); assert open(R+'/vol.applicato').read()=='3'
time.sleep(3); assert st()=='pronto'; o=open(R+'/uscita','rb').read(); assert d in o, 'rampa rotta'
print('rampa intatta, ritardo ms', o.index(d)/192)
# cuffie: inserite e tolte mentre suona
q=subprocess.Popen([R+'/s','invia'],stdin=subprocess.PIPE); q.stdin.write(d*3); q.stdin.flush(); time.sleep(.5)
open(R+'/cuffie','w').close(); time.sleep(.5); assert open(R+'/vol.applicato').read()=='3 cuffie'; os.remove(R+'/cuffie'); time.sleep(.5); assert open(R+'/vol.applicato').read()=='3'; q.stdin.close(); q.wait(); time.sleep(5.5); print('cuffie ok')
# volume a zero: nel file escono solo zeri, e alzandolo il suono torna
time.sleep(.5); os.truncate(R+'/uscita',0); open(R+'/suono.vol','w').write('0'); q=subprocess.Popen([R+'/s','invia'],stdin=subprocess.PIPE); q.stdin.write(d*6); q.stdin.flush(); time.sleep(.1); o=open(R+'/uscita','rb').read()
assert open(R+'/vol.applicato').read()=='0' and len(o)>96000 and not any(o), 'a zero si sente'; open(R+'/suono.vol','w').write('5'); time.sleep(.5); o=open(R+'/uscita','rb').read()[len(o):]; assert any(o), 'non torna'
open(R+'/suono.vol','w').write('0'); time.sleep(.3); os.truncate(R+'/uscita',0); time.sleep(.3); o=open(R+'/uscita','rb').read(); assert len(o)>20000 and not any(o), 'abbassato a zero si sente ancora'; open(R+'/suono.vol','w').write('3'); q.stdin.close(); q.wait(); time.sleep(5.5); print('zero = silenzio ok')
# due insieme: somma con limite
os.truncate(R+'/uscita',0)
e=struct.pack('<hh',20000,-20000)*24000
a=[socket.socket(socket.AF_UNIX) for _ in range(2)]
for s, f in zip(a, ('/suono.sock', '/g/suono.sock')): assert os.stat(R+f).st_mode & 0o777 == 0o666; s.connect(R+f)          # uno viene da dentro la gabbia
for s in a: s.sendall(e[:60000])
time.sleep(.5)
for s in a: s.close()
time.sleep(3.2); o=open(R+'/uscita','rb').read(); assert struct.pack('<hh',32767,-32768) in o; print('mescola ok')
# guasto: non si blocca
open(R+'/guasto','w'); subprocess.run([R+'/s','tono']); time.sleep(.3); assert st()=='errore'; os.remove(R+'/guasto'); subprocess.run([R+'/s','tono'],check=True); time.sleep(.3); assert st()=='suona'
p.terminate(); assert p.wait(3)==0 and not os.path.exists(R+'/g/suono.sock'); print('TUTTO OK')
