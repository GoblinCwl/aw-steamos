#!/usr/bin/env python3
"""SteamOS foreground watcher. No titles, keystrokes, paths or arguments from the desktop are stored."""
import os,re,struct,time,socket,json,datetime,subprocess,ctypes as C,urllib.request,urllib.error,glob
from pathlib import Path
import select,threading,fcntl
HOME=Path.home()
STEAM=HOME/'.local/share/Steam'
ROOT=HOME/'.local/state/decky-activitywatch'
HOST=socket.gethostname()
API='http://127.0.0.1:5600/api/0/'
CLIENT='aw-watcher-steamos'
http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def api(path,data=None):
    req=urllib.request.Request(API+path,None if data is None else json.dumps(data).encode(),{'Content-Type':'application/json'})
    with http.open(req,timeout=3) as r:return r.read()
def string(f):
    b=bytearray()
    while True:
        c=f.read(1)
        if not c:raise EOFError()
        if c==b'\0':return b.decode(errors='replace')
        b.extend(c)
def parse(f):
    obj={}
    while True:
        t=f.read(1)
        if t==b'\x08':return obj
        if not t:raise EOFError()
        k=string(f)
        if t==b'\0':v=parse(f)
        elif t==b'\1':v=string(f)
        elif t in (b'\2',b'\7'):v=int.from_bytes(f.read(4 if t==b'\2' else 8),'little')
        else:raise ValueError('unsupported VDF')
        obj[k]=v
def shortcut(x):
    name=x['AppName']
    cmd=(x.get('Exe','')+' '+x.get('LaunchOptions','')).lower()
    if "cn.xfangfang.wiliwili" in cmd:return "wiliwili",name
    for pattern,app in [(r'android_waydroid|waydroid app','Waydroid'),('cloudarc','CloudArc'),(r'\.nds\b|melonds','melonDS'),(r'\.gba?\b|\.gbc\b|mgba','mGBA'),(r'\.cci\b|\.3ds[x]?\b|lime3ds','Lime3DS'),(r'\.xci\b|\.nsp\b|eden-linux','Eden'),(r'\.rpx\b|launch-cemu','Cemu')]:
        if re.search(pattern,cmd):return app,name
    return name,name
def localized_titles(items):
    # Steam appinfo v42 shards: header, app index, key strings, app records.
    for f in (STEAM/'appcache/appinfo').glob('appinfo_*.vdf'):
        try:
            b=f.read_bytes()
            magic,_,_,_,count,index_bytes,_,key_bytes,size=struct.unpack_from('<9I',b)
            start=44+index_bytes
            base=start+key_bytes
            if magic!=0x0756442a or index_bytes!=80*count or base+size!=len(b):continue
            keys=b[start:base].split(b'\0')
            group=struct.pack('<BI',0,keys.index(b'name_localized'))
            lang=keys.index(b'schinese')
            for pos in range(44,start,80):
                appid,off,length=struct.unpack_from('<3I',b,pos)
                if appid not in items or off+length>size:continue
                data=b[base+off:base+off+length]
                loc=data.find(group)
                if loc<0:continue
                i=loc+5
                while data[i:i+1]==b'\x01' and i+5<len(data):
                    key=struct.unpack_from('<I',data,i+1)[0]
                    end=data.find(b'\0',i+5)
                    if end<0:break
                    if key==lang:
                        title=data[i+5:end].decode().strip()
                        if title:items[appid]=(items[appid][0],title)
                        break
                    i=end+1
        except (OSError,ValueError,struct.error):continue

def catalog():
    paths=[STEAM/'steamapps',Path('/run/media/deck/SDCard/steamapps')]
    lf=paths[0]/'libraryfolders.vdf'
    if lf.exists():paths.extend(Path(x)/'steamapps' for x in re.findall(r'"path"\s+"([^"]+)"',lf.read_text(errors='replace')))
    items={}
    for path in set(paths):
        for f in path.glob('appmanifest_*.acf'):
            if not f.stem[12:].isdigit():continue
            try:m=re.search(r'"name"\s+"([^"]+)"',f.read_text(errors='replace'))
            except OSError:continue
            if m:items[int(f.stem[12:])]=(m[1],m[1])
    localized_titles(items)
    for f in sorted(STEAM.glob('userdata/*/config/shortcuts.vdf'),key=lambda p:p.stat().st_mtime):
        with f.open('rb') as fp:
            for x in parse(fp)['shortcuts'].values():items[x['appid']]=shortcut(x)
    return items
def command(*args):
    return subprocess.run(args,capture_output=True,text=True,errors='replace',timeout=3).stdout.strip()
def session():
    sid=command('loginctl','show-seat','seat0','-p','ActiveSession','--value')
    if not sid:return 'waiting'
    info=dict(a.split('=',1) for a in command('loginctl','show-session',sid,'-p','Desktop','-p','Type','-p','Display','-p','User','-p','LockedHint').splitlines() if '=' in a)
    if info.get('User')!=str(os.getuid()) or info.get('LockedHint')=='yes':return 'waiting'
    if 'gamescope' in info.get('Desktop',''):os.environ['DISPLAY']=':0';return 'gamescope'
    if info.get('Type')=='wayland' and info.get('Desktop','').lower() in ('kde','plasma'):
        return 'kde-wayland'
    if info.get('Type')=='x11':
        env=command('systemctl','--user','show-environment')
        for key in ('DISPLAY','XAUTHORITY'):
            m=re.search('^'+key+'=(.+)$',env,re.M)
            if m:os.environ[key]=m[1]
        os.environ['DISPLAY']=info.get('Display') or os.getenv('DISPLAY',':0')
        return 'desktop'
    return 'waiting'
def foreground(mode,items):
    if mode=='gamescope':
        val=command('xprop','-root','GAMESCOPE_FOCUSED_APP_GFX','GAMESCOPE_FOCUSED_APP','GAMESCOPE_INPUT_COUNTER','GAMESCOPE_FOCUSED_WINDOW','GAMESCOPE_FOCUSABLE_WINDOWS')
        c=re.search(r'GAMESCOPE_INPUT_COUNTER.*?=\s*(\d+)',val)
        def prop(key):
            match=re.search(r'^'+key+r'(?:\([^)]*\))?\s*=\s*([0-9, ]+)',val,re.M)
            return [int(n) for n in re.findall(r'\d+',match[1])] if match else []
        gfx=prop('GAMESCOPE_FOCUSED_APP_GFX')
        focus=prop('GAMESCOPE_FOCUSED_APP')
        windows=prop('GAMESCOPE_FOCUSABLE_WINDOWS')
        window=prop('GAMESCOPE_FOCUSED_WINDOW')
        pairs={w:(app,pid) for w,app,pid in zip(windows[::3],windows[1::3],windows[2::3])}
        wid,pid=pairs.get(window[0] if window else None,(0,0))
        i=(gfx and gfx[0]) or wid or (focus and focus[0])
        if i is None or i==[]:return None
        owner=pid if wid==i else next((proc for app,proc in pairs.values() if app==i),0)
        counter=c[1] if c else None
        if i in (0,769,7):return dict(app='Steam',title='Steam 游戏模式',mode=mode,_counter=counter,_owner=owner)
        app,title=items.get(i,('Steam','AppID '+str(i)))
        if wid==i and pid:
            try:
                if Path(f'/proc/{pid}/comm').read_text().strip().lower()=='wiliwili':
                    app='wiliwili'
                    if i not in items:title=app
            except OSError:pass
        return dict(app=app,title=title,appid=str(i),mode=mode,_counter=counter,_owner=owner)
    if mode=='desktop':
        m=re.search(r'0x[1-9a-fA-F][0-9a-fA-F]*',command('xprop','-root','_NET_ACTIVE_WINDOW'))
        if not m:return None
        wm=command('xprop','-id',m[0],'WM_CLASS')
        names=re.findall('"([^"]+)"',wm)
        if names:
            pid=re.search(r'=\s*(\d+)',command('xprop','-id',m[0],'_NET_WM_PID'))
            return dict(app=names[-1],title=names[-1],mode=mode,_owner=int(pid[1]) if pid else 0)
class IdleInfo(C.Structure):
    _fields_=[('window',C.c_ulong),('state',C.c_int),('kind',C.c_int),('since',C.c_ulong),('idle',C.c_ulong),('mask',C.c_ulong)]
def idle():
    x=C.CDLL('libX11.so.6');ss=C.CDLL('libXss.so.1')
    x.XOpenDisplay.restype=C.c_void_p;x.XDefaultRootWindow.restype=C.c_ulong
    d=C.c_void_p(x.XOpenDisplay(None))
    if not d:return None
    try:
        info=IdleInfo()
        if ss.XScreenSaverQueryInfo(d,C.c_ulong(x.XDefaultRootWindow(d)),C.byref(info)):return info.idle/1000
    finally:x.XCloseDisplay(d)
class XCounter(C.Structure):
    _fields_=[('name',C.c_char_p),('counter',C.c_ulong),('resolution',C.c_uint64)]

class XValue(C.Structure):
    _fields_=[('hi',C.c_int),('lo',C.c_uint)]

def device_idle_seconds(devices, fallback):
    # Steam Remote Play resets every X11 idle clock together. Real input
    # changes only a subset. Allow 20 ms for sequential XSync queries.
    if len(devices)<2:
        return fallback
    if max(devices)-min(devices)<=20:
        return None
    return min(devices)/1000

def display_idle(name):
    x=C.CDLL('libX11.so.6')
    sync=C.CDLL('libXext.so.6')
    x.XOpenDisplay.restype=C.c_void_p
    sync.XSyncListSystemCounters.restype=C.POINTER(XCounter)
    d=C.c_void_p(x.XOpenDisplay(name.encode()))
    if not d:return None
    try:
        count=C.c_int()
        counters=sync.XSyncListSystemCounters(d,C.byref(count))
        if not counters:return None
        try:
            devices=[]
            fallback=None
            for idx in range(count.value):
                counter=counters[idx]
                key=counter.name or b''
                if key!=b'IDLETIME' and not key.startswith(b'DEVICEIDLETIME '):continue
                value=XValue()
                if sync.XSyncQueryCounter(d,C.c_ulong(counter.counter),C.byref(value)):
                    ms=(value.hi<<32)+value.lo
                    if ms<0:continue
                    if key==b'IDLETIME':fallback=ms/1000
                    else:devices.append(ms)
            return device_idle_seconds(devices,fallback)
        finally:sync.XSyncFreeSystemCounterList(counters)
    finally:x.XCloseDisplay(d)

def gamescope_idle():
    values=[]
    for display in (':0',':1'):
        try:seconds=display_idle(display)
        except (OSError,AttributeError):continue
        if seconds is not None and seconds>=0:values.append(seconds)
    return min(values,default=None)

class PadState:
    """Track held controls on a single joydev device, including resyncs."""
    def __init__(self,axes=b''):
        self.axes=axes
        self.down=set()

    def update(self,packet):
        changed=False
        for _,v,kind,axis in struct.iter_unpack('<IhBB',packet):
            initial=kind & 128
            k=kind & 127
            if k not in (1,2):continue
            key=(k,axis)
            code=self.axes[axis] if axis<len(self.axes) else None
            if k==1:pressed=bool(v)
            elif code in (2,5,9,10):pressed=v>-18000
            else:pressed=abs(v)>11000
            if not initial and (pressed or key in self.down):changed=True
            if pressed:self.down.add(key)
            else:self.down.discard(key)
        return changed

def navigation_time(now,mode):
    if mode!='gamescope':return 0
    try:
        path=Path('/run/user')/str(os.getuid())/'aw-steamos-navigation'
        age=time.time()-path.stat().st_mtime
        return now-age if 0<=age<30 else 0
    except OSError:return 0

def is_pad(path):
    try:
        dev=os.stat(path).st_rdev
        info=Path(f'/run/udev/data/c{os.major(dev)}:{os.minor(dev)}').read_text()
    except OSError:return False
    return 'E:ID_INPUT_JOYSTICK=1' in info.splitlines()

class PadMonitor:
    def __init__(self):
        self.last=0.0
        self.pads={}
        self.states={}
        self.held=False

    def run(self):
        # Drain joydev independently of the 4 s heartbeat. A full queue
        # discards real events and replaces them with JS_EVENT_INIT.
        scan=0
        while True:
            now=time.monotonic()
            if now>=scan:
                self.discover()
                scan=now+2
            ready,_,_=select.select(list(self.pads.values()),[],[],max(0,scan-time.monotonic()))
            if ready:
                self.drain()
                time.sleep(0.02)

    def discover(self):
        pads=self.pads
        for p in glob.glob('/dev/input/js*'):
            if p not in pads and is_pad(p):
                try:
                    fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK)
                except OSError:continue
                try:axes=fcntl.ioctl(fd,0x80406a32,bytes(64)) # JSIOCGAXMAP
                except OSError:axes=b''
                pads[p]=fd
                self.states[p]=PadState(axes)

    def drain(self):
        pads=self.pads
        for p,fd in list(pads.items()):
            try:
                for _ in range(16):
                    b=os.read(fd,4096)
                    if not b:raise OSError()
                    if self.states[p].update(b):self.last=time.monotonic()
            except BlockingIOError:pass
            except OSError:
                os.close(pads.pop(p))
                self.states.pop(p,None)
        self.held=any(state.down for state in self.states.values())

def report(status):
    tmp=ROOT/'status.tmp';tmp.write_text(json.dumps(dict(status,updated=time.time()),ensure_ascii=False));tmp.replace(ROOT/'status.json')
def decoding():
    # Use per-client deltas. Opening a decoder or retaining a paused frame
    # does not imply playback. Never inspect process names or command lines.
    counters={}
    devices=glob.glob('/dev/dri/renderD*')
    if not devices:return counters
    for pid in command('fuser',*devices).split():
        if not pid.isdigit():continue
        for fd in glob.glob('/proc/'+pid+'/fd/*'):
            try:
                if os.readlink(fd) not in devices:continue
                info=Path(fd.replace('/fd/','/fdinfo/')).read_text()
                client=re.search(r'drm-client-id:\s*(\d+)',info)
                for engine,value in re.findall(r'drm-engine-(dec\d*|video\d*):\s*(\d+) ns',info):
                    counters[pid,client[1] if client else fd,engine]=int(value)
            except OSError:continue
    return counters

def process_parent(pid):
    try:
        return int(Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()[1])
    except (OSError,ValueError,IndexError,UnicodeError):return 0

def owns_media(owner,source):
    # Only accept the window process or its descendants. A shared Steam
    # launcher or a common session scope does not establish ownership.
    if not owner or not source:return False
    try:owner,source=int(owner),int(source)
    except (TypeError,ValueError):return False
    if owner<=1:return False
    for _ in range(16):
        if source<=1:return False
        if source==owner:return True
        source=process_parent(source)
    return False

def media_stream(nodes,owner):
    for node in nodes:
        info=node.get('info') or {}
        props=info.get('props') or {}
        if (info.get('state')=='running' and props.get('media.class')=='Stream/Output/Audio'
            and str(props.get('media.role','')).lower() in ('music','movie','video','audiobook')
            and owns_media(owner,props.get('application.process.id'))):
            return True
    return False

def playing(owner):
    bus=('busctl','--user','--timeout=300ms','--no-pager','--no-legend')
    for line in command(*bus,'list').splitlines():
        fields=line.split()
        if len(fields)<2 or not fields[0].startswith('org.mpris.MediaPlayer2.'):continue
        if owns_media(owner,fields[1]) and command(*bus,'get-property',fields[0],
            '/org/mpris/MediaPlayer2','org.mpris.MediaPlayer2.Player','PlaybackStatus')=='s "Playing"':
            return True
    return False

def media_owner(event):
    # Cloud gaming continuously decodes video even while the player is away.
    owner = event.pop('_owner', 0)
    return 0 if event.get('app') == 'CloudArc' else owner

class MediaActivity:
    def __init__(self):
        self.previous={}
        self.next_check=0
        self.owner=None
        self.slow=False

    def check(self,now,owner,last_input,last_active,timeout):
        # Two GPU samples are needed before the idle deadline. Discard
        # old counters during interactive use to avoid replaying playback.
        if not owner or now-last_input < timeout-36:
            self.previous.clear()
            self.owner=None
            self.next_check=0
            self.slow=False
            return False
        expired=now-last_active>=timeout
        if expired!=self.slow:
            self.next_check=0
        self.slow=expired
        if not self.sample(now,owner):return False
        self.slow=False
        self.next_check=now+15
        return True

    def sample(self,now,owner):
        if self.owner!=owner:
            self.previous={}
            self.next_check=0
            self.owner=owner
        if not owner:return False
        if now<self.next_check:return False
        self.next_check=now+(45 if self.slow else 15)
        try:
            counters=decoding()
            old,self.previous=self.previous,counters
            if any(k in old and v>old[k] and owns_media(owner,k[0]) for k,v in counters.items()):return True
        except (OSError,subprocess.SubprocessError):
            self.previous={}
        try:
            if playing(owner):return True
        except (OSError,subprocess.SubprocessError):pass
        try:
            return media_stream(json.loads(command('pw-dump')),owner)
        except (OSError,subprocess.SubprocessError,ValueError,TypeError,AttributeError):
            return False

class DesktopMonitor:
    client=None
    retry=0

    def close(self):
        if self.client is not None:
            try:self.client.close()
            except Exception:pass
            self.client=None
        self.retry=0

    def poll(self,now):
        if now<self.retry:return None,None
        try:
            if self.client is None:
                from kde import Desktop
                self.client=Desktop(ROOT)
            app,secs=self.client.poll()
            if app:return dict(app=app,title=app,mode='desktop',_owner=self.client.pid),secs
        except Exception as exc:
            print('KDE Wayland:',type(exc).__name__,str(exc)[:180],flush=True)
            self.close()
            self.retry=now+20
        return None,None

def heartbeat(bucket,stamp,data):
    try:
        api('buckets/'+bucket+'/heartbeat?pulsetime=12',dict(timestamp=stamp,duration=0,data=data))
    except urllib.error.HTTPError:
        raise
    except OSError as exc:
        print('AW heartbeat failed:',bucket,type(exc).__name__,flush=True)
        return False
    return True

def exit_service(*_):
    raise SystemExit

def main():
    import atexit,signal
    desktop=DesktopMonitor()
    atexit.register(desktop.close)
    signal.signal(signal.SIGTERM,exit_service)
    media=MediaActivity()
    pad=PadMonitor()
    threading.Thread(target=pad.run,name='joydev',daemon=True).start()
    ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
    buckets={'window':'currentwindow','steamos-afk':'afkstatus'}
    previous=None
    existing=json.loads(api("buckets/"))
    for kind,typ in buckets.items():
        name='aw-watcher-'+kind+'_'+HOST
        if name not in existing:api('buckets/'+name,dict(hostname=HOST,client=CLIENT,type=typ))
        buckets[kind]=name
    mode='waiting';check=refresh=0;items={};last=last_input=time.monotonic();lastwall=time.time()
    while True:
        now=time.monotonic()
        if time.time()-lastwall>15:check=0;last=last_input=now
        lastwall=time.time()
        if now>=check:
            mode=session();check=now+12
            if mode!="kde-wayland":desktop.close()
            timeout=180
            try:
                minutes=json.loads((ROOT/'preferences.json').read_text())['idle']
                if type(minutes) is int and minutes in (1,3,5,10,15,30):timeout=minutes*60
            except (OSError,ValueError,KeyError,TypeError):pass
        if now>=refresh:
            try:items=catalog()
            except (OSError,EOFError,ValueError):pass
            refresh=now+120
        if mode=='kde-wayland':
            event,secs=desktop.poll(now)
        else:
            event=foreground(mode,items)
            secs=idle() if event and mode=='desktop' else None
        if event:
            current=(mode,event.get('appid'),event.pop('_counter',None))
            if previous!=current or pad.held:last_input=now
            last_input=max(last_input,pad.last,navigation_time(now,mode))
            previous=current
            if secs is not None:last_input=max(last_input,now-secs)
            if mode=='gamescope':
                seconds=gamescope_idle()
                if seconds is not None:last_input=max(last_input,now-seconds)
            owner=media_owner(event)
            last=max(last,last_input)
            if media.check(now,owner,last_input,last,timeout):last=now
            state='afk' if now-last>=timeout else 'not-afk'
            stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
            for key,data in [('window',event),('steamos-afk',{'status':state})]:
                if not heartbeat(buckets[key],stamp,data):break
            else:report(dict(event,afk=state,pad_idle_s=round(time.monotonic()-pad.last,1) if pad.last else None))
        else:report(dict(mode=mode,app='',title=''))
        time.sleep(4)
if __name__=='__main__':main()
