import { app } from '../../scripts/app.js';
const BUILD='t171-20261214a',KEY='moss_anima_vocab_v2',KEY_OLD='moss_anima_vocab_v1',PAGE=20;
const defaults={scope:'all',source:'all',mode:'category',cat:'all',hide_nsfw:true,underscore_to_space:true,escape_parentheses:false};
const scopes=['all','safe','r18','pending'],sources=['all','ffdkj','existing_community'],modes=['auto','precision','category'];

const TOP_CATEGORIES=[
 {id:'starter',zh:'起手式',mains:['starter']},
 {id:'people',zh:'人物',mains:['people']},
 {id:'clothing',zh:'服装',mains:['clothing','accessories']},
 {id:'style',zh:'画风',mains:['style','camera']},
 {id:'scene',zh:'背景',mains:['scene','light']},
 {id:'action',zh:'动作',mains:['action']},
 {id:'expression',zh:'表情',mains:['expression','gaze']},
 {id:'appearance',zh:'外貌',mains:['appearance','hair']},
];

let cfg;
try{
 const v2=localStorage.getItem(KEY);
 const v1=localStorage.getItem(KEY_OLD);
 if(v2) cfg={...defaults,...JSON.parse(v2)};
 else if(v1){const old=JSON.parse(v1);cfg={...defaults,...old,mode:'auto'};}
 else cfg={...defaults};
}catch{cfg={...defaults};}
if(!scopes.includes(cfg.scope))cfg.scope='all';
if(!sources.includes(cfg.source))cfg.source='all';
if(!modes.includes(cfg.mode)||cfg.mode==='auto')cfg.mode='category';
if(!['all',...TOP_CATEGORIES.map(c=>c.id)].includes(cfg.cat))cfg.cat='all';
if(typeof cfg.hide_nsfw!=='boolean')cfg.hide_nsfw=true;
if(typeof cfg.underscore_to_space!=='boolean')cfg.underscore_to_space=true;
if(typeof cfg.escape_parentheses!=='boolean')cfg.escape_parentheses=false;
// 旧配置迁移：以前选过「仅看 Safe」的，现在并入「隐藏 R18」；pending 已无意义。
if(cfg.scope==='safe'){cfg.scope='all';cfg.hide_nsfw=true;}
if(cfg.scope==='pending')cfg.scope='all';

const originalFetch=window.fetch.bind(window);
const routeMap={'/danbooru_anima/fuzzy_tags':'/moss_vocab/search','/danbooru_anima/local_tags':'/moss_vocab/search','/danbooru_anima/weilin_groups':'/moss_vocab/groups','/danbooru_anima/weilin_subgroups':'/moss_vocab/subgroups','/danbooru_anima/weilin_tags':'/moss_vocab/tags'};

const STYLE_PRESETS={clean_cel:{label:'干净赛璐璐',tags:'anime screencap, clean lineart, cel shading, soft lighting, vibrant colors'},watercolor:{label:'淡彩水彩',tags:'anime watercolor, soft edges, pastel colors, paper texture, gentle lighting'},lineart_sketch:{label:'线稿素描',tags:'monochrome, greyscale, lineart, sketch, clean lines, white background'},cinematic:{label:'电影光感',tags:'cinematic lighting, dramatic light, depth of field, high contrast, detailed background'}};
const NEG_PRESETS={base_safe:{label:'基础安全负向',tags:'nsfw, worst quality, bad anatomy, watermark, jpeg artifact, text, logo'},no_youth:{label:'排除未成年观感',tags:'child, children, underage, loli, shota, toddler, teen, school uniform'},no_extra_limbs:{label:'减少肢体崩坏',tags:'extra fingers, extra arms, fused fingers, malformed hands, bad hands, mutated'},no_text_bubble:{label:'排除文字气泡',tags:'speech bubble, text, english text, chinese text, caption, subtitle, watermark'}};

const containers=new Set();
function persist(){localStorage.setItem(KEY,JSON.stringify(cfg));}
function searchInputOf(root){return root.querySelector('input[placeholder]');}
function acListOf(root){const input=searchInputOf(root);return input?.nextElementSibling?.tagName==='DIV'?input.nextElementSibling:null;}
function promptTextareaOf(root){
 const all=[...root.querySelectorAll('textarea')];
 const byPh=all.find(t=>/在此输入或编辑 tag/.test(t.placeholder||''));
 if(byPh) return byPh;
 return all.length?all[all.length-1]:null;
}
function pageCount(total){total=Number(total)||0;return total>0?Math.ceil(total/PAGE):0;}
function filterOf(root){return root.__mossFilter||null;}
function refreshChipMode(root){
 const ta=promptTextareaOf(root);
 if(!ta) return;
 const chipOn=ta.style.display==='none' || (getComputedStyle(ta).display==='none');
 if(!chipOn) return;
 const btn=[...root.querySelectorAll('span,button')].find(el=>/CHIP\s*模式/.test(el.textContent||''));
 if(btn){btn.click();btn.click();}
}
function insertTag(root,node,tag){
 const ta=promptTextareaOf(root);if(!ta||!tag)return;
 const pos=ta.selectionStart;
 if(pos!=null&&pos<ta.value.length){
  const bef=ta.value.slice(0,pos),aft=ta.value.slice(ta.selectionEnd);
  const sepB=bef&&!bef.endsWith(',')&&!bef.endsWith(', ')?', ':'';
  const sepA=aft&&!aft.startsWith(',')&&!aft.startsWith(', ')?', ':'';
  ta.value=bef+sepB+tag+sepA+aft;
 }else ta.value=ta.value?ta.value+', '+tag:tag;
 const tw=node?.widgets?.find(w=>w.name==='text');if(tw){tw.value=ta.value;tw.callback?.(tw.value);}
 ta.dispatchEvent(new Event('input',{bubbles:true}));
 refreshChipMode(root);
}

// 分类下拉以前是写死的 7 项，后端加了「起手式」前端看不到。
// 现在启动时拉一次 /moss_vocab/status，把后端多出来的顶层分类补进下拉。
let catSyncDone=false;
async function syncTopCategories(){
 if(catSyncDone)return;catSyncDone=true;
 try{
  const d=await(await originalFetch('/moss_vocab/status')).json();
  for(const m of (d.mains||[])){
   if(!m||!m.id)continue;
   if(!TOP_CATEGORIES.some(c=>c.id===m.id))TOP_CATEGORIES.push({id:m.id,zh:m.zh||m.id,mains:m.includes||[m.id]});
  }
  for(const sel of document.querySelectorAll('[data-moss-vocab] select[data-key="cat"]')){
   const cur=sel.value;sel.replaceChildren();
   const all=document.createElement('option');all.value='all';all.textContent='全部';sel.append(all);
   for(const c of TOP_CATEGORIES){const o=document.createElement('option');o.value=c.id;o.textContent=c.zh;sel.append(o);}
   sel.value=cur;
  }
 }catch(_){}
}

function rowEl(item,root,node){
 const tagName=item.tag||item.text||'';
 const cnName=item.cn||item.desc||'';
 // 插入用后端给的 text（默认已把下划线换成空格），显示仍用原始 tag
 const insertAs=item.text||tagName;
 const label=cnName?cnName+' ('+tagName+')':tagName;
 const row=document.createElement('div');row.textContent=label;
 row.style.cssText='padding:5px 10px;cursor:pointer;color:#ccc;font-size:13px;border-bottom:1px solid #16213e';
 row.onmouseover=()=>row.style.background='#0f3460';row.onmouseout=()=>row.style.background='transparent';
 row.onclick=ev=>{ev.preventDefault();ev.stopPropagation();insertTag(root,node,insertAs);};
 return row;
}
function syncPager(root){
 const st=root.__mossPage||{};
 const prev=root.querySelector('[data-moss-prev]');
 const next=root.querySelector('[data-moss-next]');
 const ind=root.querySelector('[data-moss-pageind]');
 const pages=pageCount(st.total);
 const page=Number(st.page)||0;
 const empty=!st.query&&!filterOf(root)||!st.matched||pages===0;
 if(ind) ind.textContent=empty?`第 0/0 页 · 共 ${Number(st.total)||0}`:`第 ${page}/${pages} 页 · 共 ${Number(st.total)||0}`;
 if(prev) prev.disabled=empty||page<=1||!!st.busy;
 if(next) next.disabled=empty||page>=pages||!!st.busy;
}
function highlightCats(root){
 const id=filterOf(root)?.id||'';
 for(const b of root.querySelectorAll('[data-moss-cat]')){
  const on=b.dataset.mossCat===id;
  b.style.background=on?'#1e88c8':'#0f3460';
  b.style.borderColor=on?'#8de':'#2b5f84';
  b.style.color=on?'#fff':'#cde';
 }
}
function hintText(root){
 const f=filterOf(root);
 return f?`已选「${f.zh}」。在下面搜索框输入，只会出这类词。`:'先在「分类搜索」旁选择人物/服装等，再在下面搜索。选「全部」则搜全库。';
}
function applyCategory(root,node,id){
 const cat=TOP_CATEGORIES.find(c=>c.id===id);
 const input=searchInputOf(root);
 if(!cat){
  root.__mossFilter=null;
  const status=root.querySelector('[data-moss-status]');
  if(status) status.textContent=hintText(root);
  root.querySelector('[data-moss-chips]')?.replaceChildren();
  const st=root.__mossPage;if(st){st.query=String(input?.value||'').trim();st.page=0;st.total=0;st.matched=false;st.serial++;}
  if(input&&String(input.value||'').trim()) input.dispatchEvent(new Event('input',{bubbles:true}));
  else {const list=acListOf(root);if(list){list.replaceChildren();list.style.display='none';}}
  syncPager(root);queueRelayout(root);return;
 }
 root.__mossFilter={id:cat.id,zh:cat.zh,mains:cat.mains};
 const status=root.querySelector('[data-moss-status]');
 if(status) status.textContent=`已选「${cat.zh}」。在下面搜索框输入，只会出这类词。`;
 if(input&&String(input.value||'').trim()) input.dispatchEvent(new Event('input',{bubbles:true}));
 else requestSearch(root,node,{query:'',mode:'category',offset:0,page:1});
}
function addChip(chips,label,count,onClick){
 const b=document.createElement('button');b.type='button';b.textContent=count!=null?`${label}(${count})`:label;
 b.style.cssText='padding:2px 8px;font:11px sans-serif;background:#0f3460;color:#cde;border:1px solid #2b5f84;border-radius:10px;cursor:pointer';
 b.onclick=onClick;chips.append(b);return b;
}
async function loadSubs(root,main){
 const chips=root.querySelector('[data-moss-chips]');if(!chips)return;
 chips.replaceChildren();
 const f=filterOf(root);
 const groups=f?.mains||(main?[main]:[]);
 const names=[];
 for(const g of groups){
  try{
   const u=new URL('/moss_vocab/subgroups',location.origin);u.searchParams.set('group_id',g);u.searchParams.set('scope',cfg.scope);u.searchParams.set('source',cfg.source);u.searchParams.set('hide_nsfw',cfg.hide_nsfw!==false?'1':'0');
   const ss=await(await originalFetch(u.pathname+u.search)).json();
   for(const s of (ss||[]).slice(0,12)){
    names.push(s.name);
    addChip(chips,s.name,s.tag_count,()=>{
     const input=searchInputOf(root);if(input) input.value='';
     requestSearch(root,root.__mossNode, {query:'',mode:'category',offset:0,page:1,subgroup:s.id});
    });
   }
  }catch{/* ignore one group */}
 }
 root.__mossSubs=names;
 queueRelayout(root);
}
function updateStatus(root,data,body,mode){
 const status=root.querySelector('[data-moss-status]');if(!status)return;
 const f=filterOf(root);
 const scope=f?`「${f.zh}」中 `: '';
 if(mode==='precision'||data.mode==='precision'){
  const total=Number(data.total_ranked_estimate||(data.tags||[]).length||0);
  const page=Number(root.__mossPage?.page)||1;
  const pages=pageCount(total);
  status.textContent=`${scope}精准「${body.query||''}」· 共 ${total} · 第 ${page}/${pages||0} 页`;
  return;
 }
 if(data.matched===false){status.textContent=(f?`已限定「${f.zh}」。`:'')+(data.message||'未识别分类');return;}
 const total=Number(data.total_available||0);const pages=pageCount(total);const page=Number(root.__mossPage?.page)||1;
 const subLabel=data.sub_zh||data.sub||'';
 status.textContent=`${scope}${data.main_zh||data.main||''}${subLabel?' / '+subLabel:''} · 共 ${total} · 第 ${page}/${pages||0} 页（每页 ${PAGE}）`;
}
function renderList(root,node,tags){
 const list=acListOf(root);if(!list)return;
 list.replaceChildren();
 if(!tags.length){list.innerHTML='<div style="padding:8px;text-align:center;color:#555;font-size:12px;">无结果</div>';}
 else for(const item of tags) list.append(rowEl(item,root,node));
 list.style.display='block';
 queueRelayout(root);
}
async function requestSearch(root,node,{query,mode,offset,page,subgroup}){
 const st=root.__mossPage;const serial=++st.serial;st.busy=true;syncPager(root);
 const f=filterOf(root);
 const body={query:query||'',mode,scope:cfg.scope,source:cfg.source,hide_nsfw:cfg.hide_nsfw!==false,underscore_to_space:cfg.underscore_to_space!==false,escape_parentheses:cfg.escape_parentheses===true,limit:PAGE,offset:offset||0};
 if(subgroup) body.subgroup=subgroup;
 if(f?.mains) body.mains=f.mains;
 try{
  const res=await originalFetch('/moss_vocab/search',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const data=await res.json();if(serial!==st.serial)return;
  const tags=data.tags||[];
  renderList(root,node,tags);
  const total=Number(data.total_available||data.total_ranked_estimate||0);
  st.query=query||'';st.page=page||1;st.offset=offset||0;st.total=total;st.matched=data.matched!==false;st.mode=mode;st.main=data.main;st.subgroup=subgroup||'';
  updateStatus(root,data,body,mode);
  if((page||1)===1 && mode==='category' && data.matched) loadSubs(root,data.main);
  highlightCats(root);syncPager(root);queueRelayout(root);
 }finally{
  if(serial===st.serial){st.busy=false;syncPager(root);queueRelayout(root);}
 }
}
async function loadPage(root,node,page){
 const st=root.__mossPage;const f=filterOf(root);
 if(!st||(!st.query&&!f&&!st.subgroup)||!st.mode)return;
 page=Math.max(1,Number(page)||1);
 const pages=pageCount(st.total);
 if(pages>0) page=Math.min(page,pages);
 await requestSearch(root,node,{query:st.query,mode:st.mode,offset:(page-1)*PAGE,page,subgroup:st.subgroup});
}
function onSearchResult(root,node,body,data,mode){
 if(!root.__mossPage)root.__mossPage={query:'',offset:0,page:0,total:0,matched:false,serial:0,busy:false,mode:'precision'};
 const st=root.__mossPage;const q=String(body.query||'').trim();
 const f=filterOf(root);
 st.query=q;st.page=1;st.offset=0;st.mode=mode;if(q)st.subgroup='';
 st.total=Number(data.total_available||data.total_ranked_estimate||0);
 st.matched=data.matched!==false;st.main=data.main;st.serial++;st.busy=false;
 updateStatus(root,data,body,mode);
 if(mode==='category'&&data.matched) loadSubs(root,data.main);
 else if(!f) root.querySelector('[data-moss-chips]')?.replaceChildren();
 highlightCats(root);syncPager(root);queueRelayout(root);
}
async function activateCategory(root,node,cat){
 const current=filterOf(root);
 const input=searchInputOf(root);
 if(current?.id===cat.id){
  root.__mossFilter=null;
  if(input) input.value='';
  const list=acListOf(root);if(list){list.replaceChildren();list.style.display='none';}
  const status=root.querySelector('[data-moss-status]');if(status)status.textContent=hintText(root);
  root.querySelector('[data-moss-chips]')?.replaceChildren();
  const st=root.__mossPage;if(st){st.query='';st.page=0;st.total=0;st.matched=false;st.serial++;}
  highlightCats(root);syncPager(root);queueRelayout(root);return;
 }
 root.__mossFilter={id:cat.id,zh:cat.zh,mains:cat.mains};
 if(input) input.value='';
 highlightCats(root);
 const status=root.querySelector('[data-moss-status]');
 if(status) status.textContent=`已限定「${cat.zh}」。在搜索框里输入，只会出这类词。`;
 await requestSearch(root,node,{query:'',mode:'category',offset:0,page:1});
 if(input) input.focus();
}
function isCategoryWord(q){
 const raw=String(q||'').trim();if(!raw)return false;
 const key=raw.toLowerCase();
 const words=new Set(['服装','衣服','衣着','人物','角色','画风','风格','背景','场景','动作','表情','外貌','发型','头发','镜头','配饰','光影','灯光']);
 for(const c of TOP_CATEGORIES){words.add(c.zh);words.add(c.id);for(const m of c.mains) words.add(m);}
 return words.has(raw)||words.has(key);
}
function effectiveMode(q,root){
 if(root?.__mossBrowseSub){root.__mossBrowseSub=null;return 'category';}
 const f=filterOf(root);
 const raw=String(q||'').trim();
 // 已选服装/人物等：输入具体词用精准（只在该类里找）；空输入则浏览该类。
 if(f) return raw?'precision':'category';
 if(cfg.mode==='precision') return 'precision';
 // 分类搜索 + 全部：只有输入的是分类名才浏览大类，否则按具体词精准搜。
 if(cfg.mode==='category' && isCategoryWord(raw)) return 'category';
 return 'precision';
}
window.fetch=async function(resource,init){
 const url=new URL(typeof resource==='string'?resource:resource.url,location.href),target=routeMap[url.pathname];
 if(!target||url.origin!==location.origin)return originalFetch(resource,init);
 const captured=JSON.stringify(cfg);let opt={...(init||{})};const to=new URL(target,location.origin);
 let body={};let mode='precision';let root;
 if(target==='/moss_vocab/search'){
  try{body=JSON.parse(opt.body||'{}')}catch{}
  const q=body.query||'';
  for(const r of containers){
   const input=searchInputOf(r);
   if(input && String(input.value||'').trim()===String(q).trim()){root=r;break;}
  }
  if(!root) root=[...containers][0];
  mode=effectiveMode(q,root);
  body={...body,scope:cfg.scope,source:cfg.source,mode,hide_nsfw:cfg.hide_nsfw!==false};
  const f=filterOf(root);
  if(f?.mains) body.mains=f.mains;
  body.limit=Math.min(100,Math.max(1,Number(body.limit)||PAGE));
  body.offset=Math.max(0,Number(body.offset)||0);
  opt={...opt,method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)};
 }else{for(const[k,v]of url.searchParams)to.searchParams.set(k,v);for(const[k,v]of Object.entries(cfg))if(k!=='mode')to.searchParams.set(k,v);}
 const res=await originalFetch(target==='/moss_vocab/search'?to.pathname:to.pathname+to.search,opt);
 if(captured!==JSON.stringify(cfg))return new Response(JSON.stringify(target==='/moss_vocab/search'?{success:true,tags:[]}:[]),{headers:{'Content-Type':'application/json'}});
 if(target==='/moss_vocab/search'){
  const data=await res.json();
  for(const r of containers){onSearchResult(r,r.__mossNode,body,data,mode);}
  return new Response(JSON.stringify(data),{status:res.status,headers:{'Content-Type':'application/json'}});
 }
 return res;
};
const PROMPT_MIN=128;
function chipAreaOf(root){
 const trans=[...root.querySelectorAll('textarea')].find(t=>/输入中文翻译|英文tag直接添加/.test(t.placeholder||''));
 return trans?.parentElement?.previousElementSibling||null;
}
function applyPromptMin(root){
 const ta=promptTextareaOf(root);
 const area=chipAreaOf(root);
 if(ta){ta.style.minHeight=PROMPT_MIN+'px';ta.style.flex='1 1 auto';}
 if(area && !area.dataset.mossChips && !area.dataset.mossPresets && !area.dataset.mossVocab){
  area.style.minHeight=PROMPT_MIN+'px';
  area.style.flex='1 1 auto';
  area.style.overflowY='auto';
 }
}
function chromeHeight(root){
 applyPromptMin(root);
 const ta=promptTextareaOf(root);
 const area=chipAreaOf(root);
 let h=0;
 for(const el of root.children){
  const cs=getComputedStyle(el);
  if(cs.display==='none'||cs.visibility==='hidden') continue;
  if(el===ta||el===area) continue;
  h+=el.getBoundingClientRect().height;
 }
 return h;
}
function neededWidgetHeight(root){
 return Math.ceil(chromeHeight(root)+PROMPT_MIN+16);
}
function relayout(root){
 const node=root?.__mossNode;
 if(!root||!node) return;
 applyPromptMin(root);
 const minH=neededWidgetHeight(root);
 root.style.setProperty('--comfy-widget-min-height',String(minH));
 root.style.minHeight=minH+'px';
 root.style.height='100%';
 root.style.boxSizing='border-box';
 if(root.parentElement) root.parentElement.style.minHeight=minH+'px';
 const wantH=minH+36;
 if(node.size && Number(node.size[1]||0)+0.5<wantH){
  const w=Math.max(Number(node.size[0]||520),480);
  if(typeof node.setSize==='function') node.setSize([w,wantH]);
  else node.size=[w,wantH];
  node.graph?.setDirtyCanvas?.(true,true);
 }
 const width=Math.max(240,Math.round(Number(node.size?.[0]||520)-20));
 if(root.dataset.mossContentWidth!==String(width)){
  root.style.width=width+'px';
  root.style.maxWidth='none';
  root.style.minWidth='0';
  root.style.alignSelf='stretch';
  root.dataset.mossContentWidth=String(width);
 }
}
function queueRelayout(root){
 if(!root) return;
 if(root.__mossLayoutQ) return;
 root.__mossLayoutQ=1;
 requestAnimationFrame(()=>{root.__mossLayoutQ=0;relayout(root);});
}
function fitWidget(node,widget,root){
 if(widget.__mossResponsive)return widget.__mossResponsive();
 root.__mossNode=node;
 const sync=()=>relayout(root);
 if(widget.computeSize)delete widget.computeSize;
 const priorLayout=widget.computeLayoutSize?.bind(widget);
 widget.computeLayoutSize=()=>({...(priorLayout?.()||{}),minWidth:360,minHeight:neededWidgetHeight(root)});
 const priorResize=node.onResize;node.onResize=function(){const r=priorResize?.apply(this,arguments);sync();return r;};
 const priorConfigure=node.onConfigure;node.onConfigure=function(){const r=priorConfigure?.apply(this,arguments);sync();return r;};
 if(widget.options){const draw=widget.options.onDraw;widget.options.onDraw=function(){const r=draw?.apply(this,arguments);sync();return r;};}
 const removed=node.onRemoved;node.onRemoved=function(){containers.delete(root);return removed?.apply(this,arguments);};
 widget.__mossResponsive=sync;sync();
}
function mount(node,attempt=0){
 const widget=node.widgets?.find(w=>['db_pt_ui','danbooru_text_advanced_ui'].includes(w.name));const root=widget?.element||widget?.value;
 if(!(root instanceof HTMLElement)){if(attempt<30)setTimeout(()=>mount(node,attempt+1),100);return;}
 fitWidget(node,widget,root);if(root.querySelector('[data-moss-vocab]'))return;containers.add(root);root.__mossNode=node;root.__mossPage={query:'',offset:0,page:0,total:0,matched:false,serial:0,busy:false,mode:'precision'};
 const row=document.createElement('div');row.dataset.mossVocab=BUILD;row.style.cssText='display:flex;align-items:center;flex-wrap:wrap;gap:5px;padding:5px;background:#173044;color:#ddd;font:11px sans-serif';
 const title=document.createElement('b');title.textContent='词库 '+BUILD;row.append(title);
 const SEL_CSS='background:#0b2233;color:#eaf6ff;border:1px solid #4fc3f7;border-radius:3px;padding:1px 3px;font:11px sans-serif';
function select(key,items){const s=document.createElement('select');s.style.cssText=SEL_CSS;for(const[v,t]of items){const o=document.createElement('option');o.value=v;o.textContent=t;s.append(o);}s.value=cfg[key];s.onchange=()=>{cfg[key]=s.value;persist();for(const other of document.querySelectorAll('[data-moss-vocab] select[data-key="'+key+'"]'))other.value=s.value;};s.dataset.key=key;row.append(s);}
 select('mode',[['category','分类搜索'],['precision','精准搜索']]);
 const catSel=document.createElement('select');
 catSel.dataset.key='cat';catSel.style.cssText=SEL_CSS;
 for(const [v,t] of [['all','全部'],...TOP_CATEGORIES.map(c=>[c.id,c.zh])]){
  const o=document.createElement('option');o.value=v;o.textContent=t;catSel.append(o);
 }
 catSel.value=cfg.cat||'all';
 catSel.onchange=()=>{
  cfg.cat=catSel.value;persist();
  for(const other of document.querySelectorAll('[data-moss-vocab] select[data-key="cat"]')) other.value=catSel.value;
  applyCategory(root,node,catSel.value);
 };
 row.append(catSel);
 syncTopCategories();
 // 范围下拉：全库黑名单语义，和 MangaLayout 面板保持一致（不再有「仅 Safe」白名单）
 const scopeSel=document.createElement('select');scopeSel.dataset.key='scope';scopeSel.style.cssText=SEL_CSS;
 for(const [v,t] of [['hide','范围：隐藏 R18（默认）'],['show','范围：显示全部（含 R18）'],['only','范围：只看 R18']]){
  const o=document.createElement('option');o.value=v;o.textContent=t;scopeSel.append(o);
 }
 scopeSel.value=cfg.scope==='r18'?'only':(cfg.hide_nsfw===false?'show':'hide');
 scopeSel.onchange=()=>{
  const v=scopeSel.value;
  cfg.scope=v==='only'?'r18':'all';
  cfg.hide_nsfw=v!=='show';
  persist();
  for(const other of document.querySelectorAll('[data-moss-vocab] select[data-key="scope"]')) other.value=v;
  const st=root.__mossPage;
  if(st&&st.mode&&(st.query||filterOf(root))) loadPage(root,node,st.page||1);
 };
 row.append(scopeSel);
 const mkToggle=(label,key)=>{
  const wrap=document.createElement('label');wrap.style.cssText='display:inline-flex;align-items:center;gap:3px;color:#eaf6ff;cursor:pointer';
  const cb=document.createElement('input');cb.type='checkbox';cb.checked=cfg[key]!==false&&cfg[key]!==undefined?cfg[key]:false;
  cb.checked=!!cfg[key];cb.style.cssText='margin:0';
  cb.onchange=()=>{
   cfg[key]=cb.checked;persist();
   for(const other of document.querySelectorAll('[data-moss-vocab] input[data-key="'+key+'"]')) other.checked=cb.checked;
   const st=root.__mossPage;if(st&&st.mode&&(st.query||filterOf(root))) loadPage(root,node,st.page||1);
  };
  cb.dataset.key=key;
  wrap.append(cb,document.createTextNode(label));row.append(wrap);
 };
 mkToggle('下划线→空格','underscore_to_space');
 mkToggle('括号转义','escape_parentheses');
 select('source',[['all','广词库+既有通用'],['ffdkj','ffdkj 335K 中英'],['existing_community','既有50K通用（非桌面私人集）']]);
 const rand=document.createElement('button');rand.textContent='随机词';rand.onclick=async()=>{
  const u=new URL('/moss_vocab/random',location.origin);
  for(const[k,v]of Object.entries(cfg))if(k!=='mode')u.searchParams.set(k,v);
  const f=filterOf(root);if(f?.mains?.[0])u.searchParams.set('main',f.mains[0]);
  const d=await(await originalFetch(u.pathname+u.search)).json();
  const input=searchInputOf(root);if(d.tag&&input){input.value=d.tag.tag;input.dispatchEvent(new Event('input',{bubbles:true}));input.focus();}
 };row.append(rand);
 const note=document.createElement('span');note.textContent='选分类后再搜索。';row.append(note);

 const status=document.createElement('div');status.dataset.mossStatus=1;status.style.cssText='width:100%;padding:4px 6px;color:#9fd;background:#102433;font:11px sans-serif';status.textContent=hintText(root);
 const chips=document.createElement('div');chips.dataset.mossChips=1;chips.style.cssText='display:flex;flex-wrap:wrap;gap:4px;padding:4px 6px;background:#102433;max-height:140px;overflow-y:auto;flex:0 0 auto';
 const pager=document.createElement('div');pager.dataset.mossPager=1;pager.style.cssText='display:flex;align-items:center;gap:6px;padding:4px 6px 8px;background:#102433';
 const prev=document.createElement('button');prev.type='button';prev.dataset.mossPrev=1;prev.textContent='上一页';prev.disabled=true;
 prev.style.cssText='padding:4px 10px;background:#0f3460;color:#e8f6ff;border:1px solid #4fc3f7;border-radius:4px;cursor:pointer;font:12px sans-serif';
 const next=document.createElement('button');next.type='button';next.dataset.mossNext=1;next.textContent='下一页';next.disabled=true;
 next.style.cssText=prev.style.cssText;
 const ind=document.createElement('span');ind.dataset.mossPageind=1;ind.style.cssText='color:#9fd;font:12px sans-serif';ind.textContent='第 0/0 页 · 共 0';
 prev.onclick=async()=>{const st=root.__mossPage;if(!st||st.page<=1)return;await loadPage(root,node,st.page-1);};
 next.onclick=async()=>{const st=root.__mossPage;if(!st)return;const pages=pageCount(st.total);if(st.page>=pages)return;await loadPage(root,node,st.page+1);};
 pager.append(prev,next,ind);
 const presetRow=document.createElement('div');presetRow.dataset.mossPresets=1;presetRow.style.cssText='display:flex;flex-wrap:wrap;gap:4px;align-items:center;padding:4px 6px 8px;background:#0d2130;color:#cde;font:11px sans-serif';
 const pl=document.createElement('span');pl.textContent='风格/负向预设(与分类浏览独立):';presetRow.append(pl);
 function addPresetGroup(map,kind){
  for(const[id,p] of Object.entries(map)){
   const b=document.createElement('button');b.type='button';b.textContent=(kind==='neg'?'负向·':'风格·')+p.label;
   b.style.cssText='padding:2px 8px;background:#1b3a4f;color:#e8f6ff;border:1px solid #3d7ea6;border-radius:10px;cursor:pointer;font:11px sans-serif';
   b.onclick=()=>{
    if(kind==='style'){insertTag(root,node,p.tags); return;}
    const negWidget=node?.widgets?.find(w=>/neg/i.test(w.name||''));
    if(negWidget && typeof negWidget.value==='string'){negWidget.value=negWidget.value?negWidget.value+', '+p.tags:p.tags;negWidget.callback?.(negWidget.value);}
    else insertTag(root,node,'[NEG] '+p.tags);
   };
   presetRow.append(b);
  }
 }
 addPresetGroup(STYLE_PRESETS,'style');
 addPresetGroup(NEG_PRESETS,'neg');
 root.prepend(row,status,chips,pager,presetRow);
 wrapSearchInput(root,node);
 if((cfg.cat||'all')!=='all') applyCategory(root,node,cfg.cat);
 queueRelayout(root);
}
function wrapSearchInput(root,node){
 const input=searchInputOf(root);
 if(!input||input.__mossWrapped)return;
 input.__mossWrapped=true;
 const orig=input.oninput;
 input.oninput=function(ev){
  const q=String(this.value||'').trim();
  if(!q && filterOf(root)){
   requestSearch(root,node,{query:'',mode:'category',offset:0,page:1});
   return;
  }
  if(typeof orig==='function') return orig.call(this,ev);
 };
}

app.registerExtension({name:'moss.anima.vocabulary.compatibility',beforeRegisterNodeDef(type,data){if(!['DanbooruTextAdvanced','DanbooruTextPassthrough'].includes(data.name))return;const previous=type.prototype.onNodeCreated;type.prototype.onNodeCreated=function(){const r=previous?.apply(this,arguments);mount(this);return r;};}});
window.MOSS_VOCAB_ADAPTER={BUILD,getConfig:()=>({...cfg}),routeMap,PAGE,STYLE_PRESETS,NEG_PRESETS,TOP_CATEGORIES};
