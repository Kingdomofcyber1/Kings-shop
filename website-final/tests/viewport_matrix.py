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
("wide",1920,1080,1,False),("TV 1440p",2560,1440,1,False),("TV 4K",3840,2160,1,False),("landscape phone",852,393,3,True),("landscape tablet",1180,820,2,True),("fold",344,882,2.6,True),("portrait laptop",800,1280,1,False)]
if "--quick" in sys.argv: DEVICES=[DEVICES[i] for i in (0,4,7,10,13,16)]
chrome=os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
if not chrome:
    for c in pathlib.Path.home().glob(".cache/ms-playwright/*/chrome-linux64/chrome"): chrome=str(c); break
assert chrome, "Chrome/Chromium not found (set CHROME=...)"
url_arg=sys.argv[sys.argv.index("--url")+1] if "--url" in sys.argv else None
srv=None
if url_arg: base=url_arg
else:
    os.chdir(ROOT/"dist")
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),Q); port=srv.server_address[1]
    threading.Thread(target=srv.serve_forever,daemon=True).start(); base=f"http://127.0.0.1:{port}/"
import tempfile
profile=tempfile.mkdtemp(prefix="viewport-matrix-")
proc=subprocess.Popen([chrome,"--headless","--disable-gpu","--no-sandbox","--disable-dev-shm-usage",
    "--no-first-run",f"--user-data-dir={profile}","--remote-debugging-port=0",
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
EXPR="""(()=>{const tools=document.querySelector('header .tools');if(tools&&!tools.querySelector('.gold')){const b=document.createElement('button');b.className='gold';b.textContent='📲 ثبّت التطبيق';tools.appendChild(b)}const inScroller=e=>{for(let a=e.parentElement;a;a=a.parentElement){const ox=getComputedStyle(a).overflowX;if((ox==='auto'||ox==='scroll')&&a.scrollWidth>a.clientWidth+1)return true}return false};
const isClipped=e=>{if(e.closest('[inert]')||inScroller(e))return false;const r=e.getBoundingClientRect();return r.width>0&&(r.left<-1||r.right>innerWidth+1)};
const clipped=[...document.querySelectorAll('input,select,button,.cta,.card')].filter(isClipped).length;
const small=[...document.querySelectorAll('button,.cta,input,select')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height<40}).length;
const bad=[...document.querySelectorAll('input,select,button,.cta,.card')].filter(isClipped).slice(0,3).map(e=>e.tagName+'.'+e.className+' '+Math.round(e.getBoundingClientRect().left)+'..'+Math.round(e.getBoundingClientRect().right));const isl=document.querySelector('.island')?.getBoundingClientRect(),hdr=document.querySelector('header')?.getBoundingClientRect(),top=document.querySelector('.topbar')?.getBoundingClientRect();const islandOverlap=!!(isl&&((hdr&&isl.top<hdr.bottom-1&&isl.bottom>hdr.top+1)||(top&&isl.top<top.bottom-1&&isl.bottom>top.top+1)));const islText=document.querySelector('.islandPill')?.textContent||'';const islandTextClipped=!!(isl&&[...document.querySelectorAll('.islandPill b,.islandPill span')].some(e=>{const r=e.getBoundingClientRect();return r.left<isl.left-1||r.right>isl.right+1||r.left<-1||r.right>innerWidth+1}));return JSON.stringify({bad,islandOverlap,islandTextClipped,islText,innerWidth,scrollWidth:document.documentElement.scrollWidth,overflow:document.documentElement.scrollWidth>innerWidth+1,clipped,smallTap:small,dir:document.documentElement.dir,cards:document.querySelectorAll('.row').length,total:document.getElementById('totalCount')?.textContent})})()"""
fails=[]
for name,w,h,dpr,mobile in DEVICES:
    call("Emulation.setDeviceMetricsOverride",{"width":w,"height":h,"deviceScaleFactor":dpr,"mobile":mobile},session)
    call("Page.navigate",{"url":base+"#catalog"},session)
    d=None
    for _ in range(16):
        time.sleep(0.5)
        try: r=call("Runtime.evaluate",{"expression":EXPR,"returnByValue":True},session)
        except (TimeoutError,OSError): continue
        v=r.get("result",{}).get("result",{}).get("value")
        if v:
            d=json.loads(v)
            if d["cards"]>0: break
    if not d: fails.append((name,"no diagnostics")); print(name,w,h,"FAIL",flush=True); continue
    ok=not d["overflow"] and d["clipped"]==0 and d["cards"]>0 and d["innerWidth"]==w and not d.get("islandOverlap") and not d.get("islandTextClipped")
    print(f"{name} {w}x{h}@{dpr} inner={d['innerWidth']} dir={d['dir']} overflow={d['overflow']} clipped={d['clipped']} smallTap={d['smallTap']} cards={d['cards']} total={d.get('total')} {'PASS' if ok else 'FAIL'}",flush=True)
    if not ok: fails.append((name,w,h,d))
# separate-view checks: each view shows only its own section
VIEWS=[("#gifts",".giftsPage"),("#bundles",".bundlesSec"),("#visa",".visaSec"),("#combo",".comboSec"),("#catalog",".catalog"),("?product=elevenlabs-100k-credits-1m",".productPage")]
for name,w,h,dpr,mobile in [("iPhone 17",402,874,3,True),("laptop",1280,800,1,False)]:
    call("Emulation.setDeviceMetricsOverride",{"width":w,"height":h,"deviceScaleFactor":dpr,"mobile":mobile},session)
    for suffix,sel in VIEWS:
        call("Page.navigate",{"url":base+suffix},session); found=False; ov=True
        for _ in range(12):
            time.sleep(0.4)
            expr=f"JSON.stringify({{found:!!document.querySelector('{sel}'),overflow:document.documentElement.scrollWidth>innerWidth+1,hero:!!document.querySelector('.hero'),catalog:!!document.querySelector('.catalog')}})"
            try: r=call("Runtime.evaluate",{"expression":expr,"returnByValue":True},session)
            except (TimeoutError,OSError): continue
            v=r.get("result",{}).get("result",{}).get("value")
            if v:
                d=json.loads(v); found=d["found"]; ov=d["overflow"]
                if found: break
        only = not (sel==".productPage" and (d.get("hero") or d.get("catalog")))
        ok=found and not ov and only
        print(f"VIEW {name} {suffix} found={found} overflow={ov} only={only} {'PASS' if ok else 'FAIL'}",flush=True)
        if not ok: fails.append((name,suffix,d))
proc.terminate()
try: proc.wait(timeout=10)
except Exception: proc.kill()
shutil.rmtree(profile,ignore_errors=True)
if srv: srv.shutdown()
print("VIEWPORT MATRIX","FAIL "+str(fails) if fails else f"PASS {len(DEVICES)} devices + views",flush=True)
sys.exit(1 if fails else 0)
