#!/usr/bin/env python3
"""Automated viewport simulation via Chrome DevTools Protocol (no dependencies).
Device matrix incl. newest iPhones; checks overflow, clipped controls, tap targets,
cards rendered, RTL. Usage: python3 tests/viewport_matrix.py [--quick] [--url URL]"""
import base64, hashlib, http.server, json, os, pathlib, shutil, socket, struct, subprocess, sys, threading, time, urllib.request
ROOT=pathlib.Path(__file__).resolve().parent.parent
DEVICES=[("iPhone SE",375,667,2,True),("iPhone 16",393,852,3,True),("iPhone 16 Pro",402,874,3,True),
("iPhone 16 Pro Max",440,956,3,True),("iPhone 17",402,874,3,True),("iPhone 17 Pro",402,874,3,True),
("iPhone 17 Pro Max",440,956,3,True),("small Android",320,640,2,True),("Android",360,800,2,True),
("Galaxy",412,915,2.6,True),("iPad Mini",744,1133,2,True),("iPad",820,1180,2,True),
("iPad Pro",1024,1366,2,True),("laptop",1280,800,1,False),("desktop",1440,900,1,False),
("wide",1920,1080,1,False),("landscape phone",852,393,3,True),("landscape tablet",1180,820,2,True)]
if "--quick" in sys.argv: DEVICES=[DEVICES[i] for i in (0,4,7,10,13,16)]
chrome=os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
if not chrome:
    for c in pathlib.Path.home().glob(".cache/ms-playwright/*/chrome-linux64/chrome"): chrome=str(c); break
assert chrome, "Chrome/Chromium not found (set CHROME=...)"
url_arg=sys.argv[sys.argv.index("--url")+1] if "--url" in sys.argv else None
srv=None
if url_arg: base=url_arg
else:
    os.chdir(ROOT)
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),Q); port=srv.server_address[1]
    threading.Thread(target=srv.serve_forever,daemon=True).start(); base=f"http://127.0.0.1:{port}/"
proc=subprocess.Popen([chrome,"--headless","--disable-gpu","--no-sandbox","--remote-debugging-port=0",
    "--remote-debugging-address=127.0.0.1","about:blank"],stderr=subprocess.PIPE,text=True)
ws_url=None
for line in proc.stderr:
    if "DevTools listening on" in line: ws_url=line.split("on ",1)[1].strip(); break
assert ws_url, "no DevTools endpoint"
# --- minimal websocket client ---
hostport=ws_url.split("/")[2]; path="/"+"/".join(ws_url.split("/")[3:])
host,port_s=hostport.split(":"); sock=socket.create_connection((host,int(port_s)),timeout=30)
key=base64.b64encode(os.urandom(16)).decode()
sock.sendall((f"GET {path} HTTP/1.1\r\nHost: {hostport}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
    f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
buf=b""
while b"\r\n\r\n" not in buf: buf+=sock.recv(4096)
assert b"101" in buf.split(b"\r\n")[0], buf[:200]
buf=buf.split(b"\r\n\r\n",1)[1]
def send(obj):
    data=json.dumps(obj).encode(); mask=os.urandom(4)
    hdr=bytearray([0x81]); n=len(data)
    if n<126: hdr.append(0x80|n)
    elif n<65536: hdr.append(0x80|126); hdr+=struct.pack(">H",n)
    else: hdr.append(0x80|127); hdr+=struct.pack(">Q",n)
    hdr+=mask; sock.sendall(bytes(hdr)+bytes(b^mask[i%4] for i,b in enumerate(data)))
def recv_msg():
    global buf; payload=b""
    while True:
        while len(buf)<2: buf+=sock.recv(65536)
        fin,op=buf[0]>>7,buf[0]&15; ln=buf[1]&127; off=2
        if ln==126:
            while len(buf)<4: buf+=sock.recv(65536)
            ln=struct.unpack(">H",buf[2:4])[0]; off=4
        elif ln==127:
            while len(buf)<10: buf+=sock.recv(65536)
            ln=struct.unpack(">Q",buf[2:10])[0]; off=10
        while len(buf)<off+ln: buf+=sock.recv(65536)
        payload+=buf[off:off+ln]; buf=buf[off+ln:]
        if fin: return payload.decode("utf-8","ignore")
_id=0
def call(method,params=None,session=None):
    global _id; _id+=1; my=_id
    msg={"id":my,"method":method,"params":params or {}}
    if session: msg["sessionId"]=session
    send(msg)
    while True:
        m=json.loads(recv_msg())
        if m.get("id")==my: return m
target=call("Target.createTarget",{"url":"about:blank"})["result"]["targetId"]
session=call("Target.attachToTarget",{"targetId":target,"flatten":True})["result"]["sessionId"]
call("Page.enable",session=session); call("Runtime.enable",session=session)
EXPR="""(()=>{const clipped=[...document.querySelectorAll('input,select,button,.cta,.card')].filter(e=>{if(e.closest('.categories,.personas'))return false;const r=e.getBoundingClientRect();return r.width>0&&(r.left<-1||r.right>innerWidth+1)}).length;
const small=[...document.querySelectorAll('button,.cta,input,select')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height<40}).length;
const bad=[...document.querySelectorAll('input,select,button,.cta,.card')].filter(e=>{if(e.closest('.categories,.personas'))return false;const r=e.getBoundingClientRect();return r.width>0&&(r.left<-1||r.right>innerWidth+1)}).slice(0,3).map(e=>e.tagName+'.'+e.className+' '+Math.round(e.getBoundingClientRect().left)+'..'+Math.round(e.getBoundingClientRect().right));return JSON.stringify({bad,innerWidth,scrollWidth:document.documentElement.scrollWidth,overflow:document.documentElement.scrollWidth>innerWidth+1,clipped,smallTap:small,dir:document.documentElement.dir,cards:document.querySelectorAll('.card').length,total:document.getElementById('totalCount')?.textContent})})()"""
fails=[]
for name,w,h,dpr,mobile in DEVICES:
    call("Emulation.setDeviceMetricsOverride",{"width":w,"height":h,"deviceScaleFactor":dpr,"mobile":mobile},session)
    call("Page.navigate",{"url":base+"?src=viewport_test"},session)
    d=None
    for _ in range(40):
        time.sleep(0.5)
        r=call("Runtime.evaluate",{"expression":EXPR,"returnByValue":True},session)
        v=r.get("result",{}).get("result",{}).get("value")
        if v:
            d=json.loads(v)
            if d["cards"]>0: break
    if not d: fails.append((name,"no diagnostics")); print(name,w,h,"FAIL"); continue
    ok=not d["overflow"] and d["clipped"]==0 and d["cards"]>0 and d["innerWidth"]==w
    print(f"{name} {w}x{h}@{dpr} inner={d['innerWidth']} dir={d['dir']} overflow={d['overflow']} clipped={d['clipped']} smallTap={d['smallTap']} cards={d['cards']} total={d.get('total')} {'PASS' if ok else 'FAIL'}")
    if not ok: fails.append((name,w,h,d))
proc.terminate()
if srv: srv.shutdown()
print("VIEWPORT MATRIX","FAIL "+str(fails) if fails else f"PASS {len(DEVICES)} devices")
sys.exit(1 if fails else 0)
