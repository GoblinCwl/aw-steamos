const api=window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit.connect(2,"ActivityWatch");
const status=api.callable("status"), control=api.callable("control");
const R=window.SP_REACT,h=R.createElement;
function Components({states}){
  const labels={active:"运行中",inactive:"未运行",activating:"启动中",deactivating:"停止中",failed:"故障",waiting:"等待前台",stale:"暂无上报"};
  return h("div",{style:{fontSize:13,padding:"8px 0 5px",width:"100%"}},
    ...[["server","aw-server-rust"],["watcher","aw-watcher-steamos"],["afk","aw-watcher-steamos-afk"],["sync","aw-sync"]].map(([key,name])=>{
      const value=states?.[key],ok=value==="active";
      const color=ok?"#77dfb6":value==="failed"?"#ff8989":value==="inactive"||!value?"#acb8c3":"#f0c674";
      return h("div",{key,style:{display:"flex",alignItems:"center",justifyContent:"space-between",gap:4,padding:"5px 0"}},
        h("span",null,name),h("span",{style:{color,whiteSpace:"nowrap"}},"● ",labels[value]||"未知"));
    }));
}
function duration(n){
  const t=Math.floor(n),m=Math.floor(t/60),h=Math.floor(m/60);
  return h?h+"时"+m%60+"分":m?m+"分"+t%60+"秒":t+"秒";
}
function Today({stats}){
  if(!stats?.top.length)return h("div",{style:{padding:"12px 0",fontSize:13,opacity:.7}},stats?"今天还没有活动记录":"暂时无法读取排行");
  return h("div",{style:{padding:"12px 0 6px",width:"100%",display:"grid",gap:13,fontVariantNumeric:"tabular-nums"}},
    ...stats.top.map(({name,seconds},i)=>h("div",{key:name,style:{display:"grid",gridTemplateColumns:"18px minmax(0,1fr) auto",gap:"5px 7px",alignItems:"baseline"}},
      h("span",{style:{fontSize:12,color:i===0?"#72ceff":"#9eafbf"}},String(i+1).padStart(2,"0")),
      h("span",{title:name,style:{fontSize:14,fontWeight:500,overflowWrap:"anywhere",lineHeight:1.25}},name),
      h("span",{style:{fontSize:13,color:"#d3deea",whiteSpace:"nowrap"}},duration(seconds)),
      h("div",{style:{gridColumn:"2 / 4",height:3,background:"#ffffff17"}},
        h("div",{style:{height:"100%",background:"#61c8ff",opacity:i===0?1:.72,width:(100*seconds/stats.total)+"%"}})))));
}
const configure=api.callable("configure"),route="/decky-activitywatch/settings";
const buttons=[
  ["刷新","M20 10a8 8 0 1 0-.6 6 M20 4v6h-6"],
  ["设置","M21 7a6 6 0 0 1-8 6L6 20a2.2 2.2 0 0 1-3-3l7-7a6 6 0 0 1 7-8l-4 4 4 4 4-4z"],
  ["ActivityWatch Web","M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M2 12h20 M12 2c-6 5-6 15 0 20 6-5 6-15 0-20"],
  ["活动记录","M12 2v10 M6 5a9 9 0 1 0 12 0"]
];
function Toolbar({s,refresh}){
  const actions=[()=>refresh(),()=>{DFL.Router.CloseSideMenus();DFL.Router.Navigate(route)},
    ()=>{DFL.Router.CloseSideMenus();DFL.Navigation.NavigateToExternalWeb("http://127.0.0.1:5600/")},
    ()=>refresh(s?.running?"stop":"start")];
  return h(DFL.Focusable,{"flow-children":"horizontal",style:{display:"flex",gap:8,padding:0}},
    ...buttons.map(([name,d],i)=>{
      const label=i===3?(s?.running?"停止活动记录":"启动活动记录"):name;
      return h(DFL.DialogButton,{key:name,title:label,"aria-label":label,onClick:actions[i],
        disabled:i===2?!s?.running:i===3&&!s,style:{minWidth:0,width:"15%",height:28,padding:6,display:"flex",alignItems:"center",justifyContent:"center"}},
        h("svg",{viewBox:"0 0 24 24",width:16,height:16,fill:"none",stroke:i===3&&s?.running?"#77dfb6":"currentColor",strokeWidth:2.3,strokeLinecap:"round",strokeLinejoin:"round"},h("path",{d})));
    }));
}
function Settings(){
  const [s,set]=R.useState(null),[error,fail]=R.useState(false),lock=R.useRef(false);
  async function save(k,v){
    if(lock.current)return;
    lock.current=true;
    try{
      if(!k)set(await status());
      else if(k==="enabled")set(await control(v?"enable":"disable"));
      else {const config=await configure(k,v);set(old=>({...old,config}));}
      fail(false);
    }catch{fail(true)}finally{lock.current=false}
  }
  R.useEffect(()=>{save()},[]);
  const c=s?.config;
  const toggle=(label,k)=>h(DFL.ToggleField,{label,checked:k==="enabled"?s.enabled:c[k],onChange:v=>save(k,v)});
  const select=(label,k,list,unit)=>h(DFL.DropdownItem,{label,rgOptions:list.map(n=>({label:n?n+unit:"隐藏",data:n})),selectedOption:c[k],onChange:o=>save(k,o.data)});
  return h(DFL.Focusable,{style:{height:"100%",boxSizing:"border-box",overflowY:"auto",padding:"56px 9% 72px"},onCancel:()=>{DFL.Navigation.NavigateBack();return true}},
    h("div",{style:{maxWidth:850,margin:"0 auto"}},
      h("div",{style:{fontSize:24,fontWeight:600,marginBottom:10}},"ActivityWatch 设置"),
      error&&h("div",{style:{color:"#ffad98"}},"无法读取或保存设置，请重试"),
      c?h(R.Fragment,null,
        toggle("登录时启动","enabled"),
        select("无操作多久后视为空闲","idle",[1,3,5,10,15,30]," 分钟"),
        select("面板刷新间隔","refresh",[4,6,10,15,30,60]," 秒"),
        toggle("显示应用排行","stats"),
        c.stats&&select("排行数量","limit",[0,1,3,5,10]," 项"),
        toggle("显示组件状态","components"),
        h("div",{style:{opacity:.65,fontSize:14,marginTop:12}},"更改自动保存。隐藏排行不影响后台记录。"))
        :h(DFL.DialogButton,{onClick:()=>save()},error?"重新读取":"正在读取…")));
}
function Panel(){
  const [s,set]=R.useState(null),[error,fail]=R.useState(false),busy=R.useRef(false);
  async function refresh(action){
    if(busy.current&&!action)return;
    const token={};busy.current=token;
    try{const next=await (action?control(action):status());if(busy.current===token){set(next);fail(false)}}
    catch{if(busy.current===token)fail(true)}finally{if(busy.current===token)busy.current=false}
  }
  const interval=s?.config?.refresh||6;
  R.useEffect(()=>{refresh();const t=setInterval(()=>refresh(),interval*1000);return ()=>clearInterval(t)},[interval]);
  const row=x=>h(DFL.PanelSectionRow,null,x);
  return h(DFL.PanelSection,null,
    row(h(Toolbar,{s,refresh})),
    (error||!s||!s.running)&&row(h("div",{style:{padding:"10px 0",fontSize:13}},error?"服务连接失败":!s?"读取中…":"活动记录已停止")),
    s?.running&&!error&&s.config?.stats&&s.config.limit>0&&row(h(Today,{stats:s.stats})),
    s?.config?.components&&row(h(Components,{states:error?null:s.components})));
}
export default DFL.definePlugin(()=>{
  api.routerHook.addRoute(route,()=>h(Settings));
  // Steam consumes navigation before it reaches the emulated Xbox pad.
  const pulse=api.callable("navigation");
  let next=0, subscription;
  const navigation=()=>{
    const now=performance.now();
    if(now<next)return;
    next=now+2000;
    pulse().catch(()=>{});
  };
  try {
    subscription=SteamClient.Input.RegisterForControllerInputMessages(
      (_controller,_button,pressed)=>{if(pressed)navigation()});
  } catch {}
  document.addEventListener("vgp_onbuttondown",navigation,true);
  const uiInput=e=>{if(e.isTrusted)navigation()};
  const inputs=["pointerdown","touchstart","keydown","wheel"];
  for(const type of inputs)document.addEventListener(type,uiInput,{capture:true,passive:true});
  return {title:h("div",null,"ActivityWatch"),content:h(Panel),icon:h("svg",{viewBox:"0 0 24 24",width:"1em",height:"1em"},h("path",{d:"M1 12h5l4-9 4 18 4-9h5",fill:"none",stroke:"currentColor",strokeWidth:2})),onDismount(){for(const type of inputs)document.removeEventListener(type,uiInput,true);document.removeEventListener("vgp_onbuttondown",navigation,true);subscription?.unregister?.();api.routerHook.removeRoute(route)}};
});
