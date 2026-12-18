import asyncio, json, os, time, pwd
from pathlib import Path
account=pwd.getpwnam('deck')
runtime=f'/run/user/{account.pw_uid}'
home=Path(account.pw_dir)
target='deck-activitywatch.target'
async def unit(action,*units):
    env=dict(HOME=str(home),XDG_RUNTIME_DIR=runtime,DBUS_SESSION_BUS_ADDRESS='unix:path='+runtime+'/bus',PATH='/usr/bin:/bin')
    opts=dict(user=account.pw_uid,group=account.pw_gid,extra_groups=[]) if os.getuid()==0 else {}
    p=await asyncio.create_subprocess_exec('/usr/bin/systemctl','--user',action,*units,env=env,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,**opts)
    out,err=await asyncio.wait_for(p.communicate(),10)
    if p.returncode and not action.startswith('is-'):raise RuntimeError(err.decode()[:200])
    return out.decode().splitlines()
import datetime, socket, urllib.request

prefs=home/'.local/state/decky-activitywatch/preferences.json'
choices={'idle':[1,3,5,10,15,30],'refresh':[4,6,10,15,30,60],'limit':[0,1,3,5,10],'components':[True,False],'stats':[True,False]}
defaults=dict(idle=3,refresh=6,limit=5,components=True,stats=True)
def valid(key,value):
    return key in choices and type(value) is type(defaults[key]) and value in choices[key]
def settings():
    result=defaults.copy()
    try:
        saved=json.loads(prefs.read_text())
        if isinstance(saved,dict):result.update({k:v for k,v in saved.items() if valid(k,v)})
    except (OSError,ValueError):pass
    return result

def summarize(events,current,limit=defaults["limit"]):
    totals={}
    for e in events:
        data=e['data']
        app=data.get('app') or '未知应用'
        duration=max(0,float(e['duration']))
        if not duration:continue
        totals[app]=totals.get(app,0)+duration
    top=sorted(totals,key=totals.get,reverse=True)[:limit]
    return dict(total=sum(totals.values()),current=totals.get(current,0),
                top=[dict(name=app,seconds=totals[app]) for app in top])

def today(current,limit=defaults["limit"]):
    now=datetime.datetime.now()
    start=now.replace(hour=0,minute=0,second=0,microsecond=0)
    period='/'.join(t.astimezone(datetime.timezone.utc).isoformat() for t in (start,now))
    host=socket.gethostname()
    query=[f'w = filter_keyvals(query_bucket("aw-watcher-window_{host}"), "mode", ["gamescope"]);',
           f'a = query_bucket("aw-watcher-steamos-afk_{host}");',
           'RETURN = filter_period_intersect(w, filter_keyvals(a, "status", ["not-afk"]));']
    req=urllib.request.Request('http://127.0.0.1:5600/api/0/query/',
        json.dumps(dict(timeperiods=[period],query=query)).encode(),{'Content-Type':'application/json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=2) as response:
        return summarize(json.load(response)[0],current,limit)

class Plugin:
    async def navigation(self):
        # Touch only a runtime marker. No button or controller identifier.
        path=runtime+'/aw-steamos-navigation'
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        try:os.utime(fd)
        finally:os.close(fd)

    async def _main(self):pass
    async def _unload(self):pass
    async def configure(self,key,value):
        if not valid(key,value):raise ValueError('Invalid preference')
        values=settings()
        values[key]=value
        prefs.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        tmp=prefs.with_suffix('.tmp')
        tmp.write_text(json.dumps(values))
        tmp.replace(prefs)
        return values
    async def status(self):
        states,enabled=await asyncio.gather(unit('is-active',target,'aw-server-rust.service','aw-watcher-steamos.service','aw-sync.service'),unit('is-enabled',target))
        running=states[:1]==['active']
        data={}
        if len(states)!=4:raise RuntimeError("Incomplete service status")
        _,server,watcher,sync=states
        if server==watcher=='active':
            try:
                s=json.loads((home/'.local/state/decky-activitywatch/status.json').read_text())
                if 0<=time.time()-s['updated']<16:data=s
            except (OSError,ValueError,KeyError):pass
        afk='inactive'
        if watcher=='active':
            afk='active' if data.get('afk') in ('afk','not-afk') else ('waiting' if data else 'stale')
        if sync=='inactive':
            # aw-sync can also be launched outside systemd.
            proc=await asyncio.create_subprocess_exec('/usr/bin/pgrep','-u',str(account.pw_uid),'-x','aw-sync',stdout=asyncio.subprocess.DEVNULL)
            rc=await proc.wait()
            sync={0:'active',1:'inactive'}.get(rc,'unknown')
        components=dict(server=server,watcher=watcher,afk=afk,sync=sync)
        stats=None
        config=settings()
        if server=='active' and config['stats']:
            try:stats=await asyncio.to_thread(today,data.get('app'),config['limit'])
            except (OSError,ValueError,TypeError,IndexError,KeyError):pass
        return dict(config=config,stats=stats,components=components,running=running,enabled=enabled==['enabled'],event=data)
    async def control(self,action):
        if action not in ('start','stop','enable','disable','restart'):raise ValueError()
        await unit(action,target)
        return await self.status()
