'use strict';
// Labels are presentation only; source category values stay unchanged.
const LAW_CATEGORIES=Object.freeze([
  {value:'宪法',label:'宪法'},
  {value:'法律',label:'法律'},
  {value:'司法解释',label:'司法解释'},
  {value:'行政法规',label:'行政法规'},
  {value:'监察法规',label:'监察法规'},
  {value:'地方法规',label:'地方性法规'},
  {value:'指导案例',label:'指导案例'}
]);
function categoryLabel(value){return LAW_CATEGORIES.find(x=>x.value===value)?.label||value;}
function closeAdvancedFilters(){
  $('#advanced').hidden=state.category==='地方法规';
  $('#advanced-toggle').setAttribute('aria-expanded','false');
}
function positionAdvancedFilters(){
  const popup=$('#advanced');if(state.category!=='地方法规'||popup.hidden)return;
  const rect=$('#advanced-toggle').getBoundingClientRect(),margin=12,gap=8;
  const width=Math.min(350,window.innerWidth-margin*2);
  const above=rect.top-gap-margin,below=window.innerHeight-rect.bottom-gap-margin;
  const upwards=above>=Math.min(390,below),room=Math.max(0,upwards?above:below);
  Object.assign(popup.style,{position:'fixed',right:'auto',bottom:'auto',width:width+'px',maxHeight:room+'px',overflowY:'auto'});
  popup.style.left=Math.max(margin,Math.min(rect.left,window.innerWidth-width-margin))+'px';
  const height=popup.getBoundingClientRect().height;
  popup.style.top=Math.max(margin,Math.min(upwards?rect.top-gap-height:rect.bottom+gap,window.innerHeight-height-margin))+'px';
}
function setWorkspaceMode(mode){
  closeFilterMenu();
  const byId=id=>document.getElementById(id);
  const results=mode==='results',saved=mode==='saved';
  document.body.dataset.workspace=mode;
  byId('home-view').hidden=results||saved;
  byId('result-area').hidden=!results;
  byId('saved-view').hidden=!saved;
  byId('bottom-composer').hidden=!results;
  (results?byId('bottom-composer'):byId('home-composer-slot')).appendChild(byId('search-panel'));
  byId('search-open').classList.toggle('active',!saved);
  byId('saved-open').classList.toggle('active',saved);
  closeAdvancedFilters();
  document.body.classList.remove('mobile-menu-open');
  byId('mobile-menu').setAttribute('aria-expanded','false');
  byId('side-mask').hidden=true;
  byId('results-scroll').scrollTop=0;
}
function updateFilterStyles(){
  const local=state.category==='地方法规',cases=state.category==='指导案例';
  FILTERS.subtype={title:cases?'发布机关':'地方子类',empty:cases?'全部发布机关':'全部地方子类'};
  $('#status-filter').hidden=cases;
  $('.check-label').hidden=cases;
  if(cases){$('#status').value='';$('#latest').checked=false;if(state.view!=='documents'){state.view='documents';state.offset=0;}$('#view-documents').classList.add('active');$('#view-articles').classList.remove('active');}
  $('#result-view-controls').hidden=cases;
  $('#query').placeholder=cases?'搜索案例编号、案名或正文，例如：指导案例1号、检例第1号':'搜索法规或正文，例如：民法55、民法典55条';
  $('#view-documents').textContent=cases?'案例全文':'法规版本';
  $('#view-articles').textContent='命中条文';
  $('#search-panel').dataset.filterLayout=local?'local':'inline';
  const match=$('#match-filter'),slot=$(local?'#match-advanced-slot':'#match-main-slot');
  if(match.parentElement!==slot){if(activeFilter==='match')closeFilterMenu();slot.appendChild(match);}
  $('#match-main-slot').hidden=local;$('#match-advanced-slot').hidden=!local;
  const advancedPanel=$('#advanced'),advancedSlot=$(local?'#advanced-popup-slot':'#inline-advanced-slot');
  if(advancedPanel.parentElement!==advancedSlot){
    closeFilterMenu();advancedSlot.appendChild(advancedPanel);advancedPanel.hidden=local;
    for(const prop of ['position','right','bottom','width','maxHeight','overflowY','left','top'])advancedPanel.style[prop]='';
  }
  advancedPanel.classList.toggle('advanced-inline',!local);
  if(!local)advancedPanel.hidden=false;
  $('#advanced-toggle').hidden=!local;
  for(const id of ['region','subtype']){
    const visible=local||(cases&&id==='subtype');
    document.getElementById(id+'-filter').hidden=!visible;
    if(!visible)document.getElementById(id).value='';
  }
  if(!local&&(activeFilter==='region'||activeFilter==='subtype'))closeFilterMenu();
  for(const id of ['region','subtype','status','match']){
    const el=document.getElementById(id);
    el.classList.toggle('has-value',id==='match'?el.value!=='all':Boolean(el.value));
  }
  syncFilterButtons();
  const advanced=Boolean(document.getElementById('date-from').value||document.getElementById('date-to').value||document.getElementById('latest').checked||local&&document.getElementById('match').value!=='all');
  document.getElementById('advanced-toggle').classList.toggle('has-value',advanced);
}
document.addEventListener('DOMContentLoaded',()=>{
  const byId=id=>document.getElementById(id);
  function closeMobile(){document.body.classList.remove('mobile-menu-open');byId('mobile-menu').setAttribute('aria-expanded','false');byId('side-mask').hidden=true;}
  byId('sidebar-collapse').onclick=()=>{
    if(matchMedia('(max-width:760px)').matches){closeMobile();return;}
    const collapsed=document.body.classList.toggle('side-collapsed');
    byId('sidebar-collapse').setAttribute('aria-expanded',String(!collapsed));
    byId('sidebar-collapse').setAttribute('aria-label',collapsed?'展开分类栏':'收起分类栏');
  };
  byId('mobile-menu').onclick=()=>{const open=document.body.classList.toggle('mobile-menu-open');byId('mobile-menu').setAttribute('aria-expanded',String(open));byId('side-mask').hidden=!open;};
  byId('side-mask').onclick=closeMobile;
  byId('reader-fullscreen').onclick=()=>{const full=byId('reader').classList.toggle('reader-fullscreen');byId('reader-fullscreen').textContent=full?'退出全屏':'全屏';};
  document.addEventListener('click',ev=>{if(!ev.target.closest('#advanced,#advanced-toggle,#filter-popover'))closeAdvancedFilters();});
});

'use strict';
const $=s=>document.querySelector(s);
const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=n=>Number(n||0).toLocaleString('zh-CN');
const state={category:'',view:'documents',offset:0,limit:20,terms:[],request:0,catalog:null,categoryCounts:{},law:null,versions:[],matches:null};
const READER_PAGE_SIZE=80;
const FILTERS={region:{title:'选择地域',empty:'全部地域'},subtype:{title:'地方子类',empty:'全部地方子类'},status:{title:'效力状态',empty:'全部效力状态'},match:{title:'匹配方式',empty:'包含全部关键词'}};
let activeFilter=null,filterChoices=[],filterChoiceIndex=0;
let saved=[];try{saved=JSON.parse(localStorage.getItem('national-laws-saved-v1')||'[]');if(!Array.isArray(saved))saved=[];}catch{}
let toastTimer;
function toast(s){$('#toast').textContent=s;$('#toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').hidden=true,3500);}
let accessToken='',authPending=null;
function requestToken(){if(authPending)return authPending;authPending=new Promise(resolve=>{const dialog=$('#auth-dialog');$('#auth-form').onsubmit=ev=>{ev.preventDefault();accessToken=$('#auth-token').value.trim();$('#auth-token').value='';dialog.close();authPending=null;resolve();};dialog.oncancel=ev=>ev.preventDefault();dialog.showModal();$('#auth-token').focus();});return authPending;}
async function authorizedFetch(url,options={},retry=true){const headers=new Headers(options.headers||{});if(accessToken)headers.set('Authorization','Bearer '+accessToken);const r=await fetch(url,{...options,headers});if(r.status===401&&retry){await requestToken();return authorizedFetch(url,options,false);}return r;}
async function api(name,params={},options){const q=new URLSearchParams(Object.entries(params).filter(([,v])=>v!==''&&v!==null&&v!==undefined));const r=await authorizedFetch('/api/'+name+(q.size?'?'+q:''),options);const v=await r.json();if(!r.ok)throw Error(v.error||'请求失败');return v;}
function fail(err){toast(err.message||String(err));}
function setFilterOptions(id,items){
  const select=$('#'+id),previous=select.value;
  select.innerHTML=`<option value="">${e(FILTERS[id].empty)}</option>`+items.filter(x=>x.name).map(x=>`<option value="${e(x.name)}" data-count="${x.count}">${e(x.name)}</option>`).join('');
  select.value=items.some(x=>x.name===previous)?previous:'';
}
function localFacet(key,region=''){
  if(!state.catalog)return [];
  if(!state.catalog.tree)return (state.catalog.facets[key]||[]).filter(x=>x.name&&x.name!=='全国');
  const counts=new Map();
  for(const row of state.catalog.tree){if(row.category==='地方法规'&&(!region||row.region===region)&&row[key])counts.set(row[key],(counts.get(row[key])||0)+row.count);}
  return [...counts].sort(([a],[b])=>a.localeCompare(b,'zh-CN')).map(([name,count])=>({name,count}));
}
function refreshLocalFilterOptions(){
  if(!state.catalog)return;
  setFilterOptions('region',localFacet('region'));
  setFilterOptions('subtype',state.category==='指导案例'?(state.catalog.tree||[]).filter(x=>x.category==='指导案例').map(x=>({name:x.subtype,count:x.count})):localFacet('subtype',$('#region').value));
}
function syncFilterButtons(){
  for(const id of Object.keys(FILTERS)){
    const select=$('#'+id),option=Array.from(select.options||[]).find(x=>x.value===select.value);
    const label=option?.textContent||FILTERS[id].empty,count=option?.dataset?.count;
    $('#'+id+'-value').textContent=label;
    $('#'+id+'-count').hidden=!select.value||count===undefined;
    $('#'+id+'-count').textContent=count===undefined?'':fmt(count);
    $('#'+id+'-toggle').classList.toggle('has-value',id==='match'?select.value!=='all':Boolean(select.value));
    $('#'+id+'-toggle').setAttribute('aria-label',FILTERS[id].title+'：'+label);
  }
}
function closeFilterMenu(restoreFocus=false){
  if(!activeFilter)return;
  const trigger=$('#'+activeFilter+'-toggle');activeFilter=null;
  $('#filter-popover').hidden=true;trigger.setAttribute('aria-expanded','false');
  if(restoreFocus)trigger.focus();
}
function positionFilterMenu(){
  if(!activeFilter)return;
  const popup=$('#filter-popover'),rect=$('#'+activeFilter+'-toggle').getBoundingClientRect(),margin=12,gap=8;
  const width=Math.min(activeFilter==='subtype'?310:280,window.innerWidth-margin*2);
  popup.style.width=width+'px';
  const below=window.innerHeight-rect.bottom-gap-margin,above=rect.top-gap-margin;
  const upwards=below<320&&above>below,room=Math.max(0,upwards?above:below);
  popup.style.maxHeight=Math.min(390,room)+'px';
  popup.style.left=Math.max(margin,Math.min(rect.left,window.innerWidth-width-margin))+'px';
  const height=popup.getBoundingClientRect().height;
  popup.style.top=Math.max(margin,Math.min(upwards?rect.top-gap-height:rect.bottom+gap,window.innerHeight-height-margin))+'px';
}
function renderFilterChoices(){
  if(!activeFilter)return;
  const select=$('#'+activeFilter),query=$('#filter-option-query').value.trim().toLocaleLowerCase();
  filterChoices=Array.from(select.options).filter(x=>!x.disabled&&x.textContent.toLocaleLowerCase().includes(query));
  filterChoiceIndex=Math.max(0,filterChoices.findIndex(x=>x.value===select.value));
  $('#filter-options').innerHTML=filterChoices.map((x,i)=>`<button type="button" id="filter-choice-${i}" class="filter-option" role="option" aria-selected="${x.value===select.value}" data-filter-choice="${i}" tabindex="${i===filterChoiceIndex?0:-1}"><span>${e(x.textContent)}</span>${x.dataset.count!==undefined?`<small>${fmt(x.dataset.count)}</small>`:''}<svg class="filter-check" viewBox="0 0 20 20" aria-hidden="true"><path d="m4 10 4 4 8-8"/></svg></button>`).join('')||'<p class="filter-no-options">未找到匹配选项</p>';
  positionFilterMenu();
}
function focusFilterChoice(index){
  if(!filterChoices.length)return;
  filterChoiceIndex=(index+filterChoices.length)%filterChoices.length;
  document.querySelectorAll('#filter-options [role=option]').forEach((button,i)=>button.tabIndex=i===filterChoiceIndex?0:-1);
  $('#filter-choice-'+filterChoiceIndex).focus();
}
function chooseFilter(index){
  if(!activeFilter||!filterChoices[index])return;
  const select=$('#'+activeFilter);select.value=filterChoices[index].value;closeFilterMenu(true);
  select.dispatchEvent(new Event('change',{bubbles:true}));
}
function openFilterMenu(id){
  if(activeFilter===id){closeFilterMenu(true);return;}
  closeFilterMenu();activeFilter=id;
  if(id!=='match'||state.category!=='地方法规')closeAdvancedFilters();
  $('#filter-menu-title').textContent=FILTERS[id].title;
  $('#filter-option-query').value='';$('#filter-option-query').placeholder=id==='region'?'搜索地域':'搜索选项';
  $('#filter-search-row').hidden=$('#'+id).options.length<12;
  $('#filter-popover').hidden=false;$('#'+id+'-toggle').setAttribute('aria-expanded','true');renderFilterChoices();
  requestAnimationFrame(()=>{if(activeFilter!==id)return;if(!$('#filter-search-row').hidden)$('#filter-option-query').focus();else focusFilterChoice(filterChoiceIndex);});
}
function setupFilterMenus(){
  for(const id of Object.keys(FILTERS)){
    $('#'+id+'-toggle').onclick=()=>openFilterMenu(id);
    $('#'+id+'-toggle').onkeydown=ev=>{if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){ev.preventDefault();openFilterMenu(id);}};
  }
  $('#filter-menu-close').onclick=()=>closeFilterMenu(true);
  $('#filter-options').onclick=ev=>{const option=ev.target.closest('[data-filter-choice]');if(option)chooseFilter(Number(option.dataset.filterChoice));};
  $('#filter-option-query').oninput=renderFilterChoices;
  $('#filter-popover').onkeydown=ev=>{
    if(ev.key==='Escape'){ev.preventDefault();closeFilterMenu(true);}
    else if(ev.key==='Tab')closeFilterMenu(true);
    else if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){ev.preventDefault();focusFilterChoice(ev.target.tagName==='INPUT'?(ev.key==='ArrowDown'?0:filterChoices.length-1):filterChoiceIndex+(ev.key==='ArrowDown'?1:-1));}
    else if(ev.target.tagName!=='INPUT'&&(ev.key==='Home'||ev.key==='End')){ev.preventDefault();focusFilterChoice(ev.key==='Home'?0:filterChoices.length-1);}
    else if(ev.key==='Enter'||ev.key===' '&&ev.target.tagName!=='INPUT'){ev.preventDefault();chooseFilter(filterChoiceIndex);}
  };
  document.addEventListener('pointerdown',ev=>{if(activeFilter&&!ev.target.closest('#filter-popover,[data-filter-toggle]'))closeFilterMenu();});
  document.addEventListener('scroll',ev=>{if(activeFilter&&!$('#filter-popover').contains(ev.target))closeFilterMenu();},true);
  window.addEventListener('resize',()=>{closeFilterMenu();positionAdvancedFilters();});
}
function highlight(s,terms=state.terms){let text=e(s);const escaped=terms.filter(Boolean).map(e).sort((a,b)=>b.length-a.length).map(t=>t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'));if(escaped.length)text=text.replace(new RegExp('('+escaped.join('|')+')','gi'),'<mark>$1</mark>');return text;}
function saveCount(){$('#saved-count').textContent=saved.length;}
function isSaved(id,unitId=''){return saved.some(x=>x.version_id===id&&(x.unit_id||'')===unitId);}
function toggleSave(item,unitId=''){
  const i=saved.findIndex(x=>x.version_id===item.version_id&&(x.unit_id||'')===unitId);
  if(i>=0){saved.splice(i,1);toast('已取消收藏');}
  else{
    const unit=unitId?state.law?.units.find(u=>u.id===unitId):null;
    saved.unshift({version_id:item.version_id,title:item.title,version_date:item.version_date,status:item.status,region:item.region,category:item.category,saved_kind:unitId?'article':'version',unit_id:unitId,label:unit?.label||item.label||'',snippet:unit?(unit.content.slice(0,500)):unitId?item.snippet||'':''});
    toast(unitId?'已收藏此条文':'已收藏此版本');
  }
  try{localStorage.setItem('national-laws-saved-v1',JSON.stringify(saved));}catch{toast('浏览器存储不可用，收藏未保存');}
  saveCount();refreshSaveButtons();
  if(document.body.dataset.workspace==='saved')renderCards($('#saved-results'),saved);
}
function refreshSaveButtons(){
  if(state.law)$('#reader-save').textContent=isSaved(state.law.version_id)?'已收藏版本':'收藏版本';
  document.querySelectorAll('[data-save]').forEach(b=>{const yes=isSaved(b.dataset.save,b.dataset.saveUnit||'');b.textContent=yes?'★':'☆';b.setAttribute('aria-label',yes?'取消收藏':'收藏');});
  document.querySelectorAll('[data-unit-save]').forEach(b=>{const yes=isSaved(state.law?.version_id,b.dataset.unitSave);b.textContent=yes?'已收藏':'收藏';b.setAttribute('aria-pressed',String(yes));});
}
function statusClass(status){return status==='有效'||status==='现行有效'?'valid':['已废止','已失效','已修改'].includes(status)?'inactive':'unconfirmed';}
function caseDetails(law){
  const info=law.case_info||{},url=info.source_url||'';
  return /^https?:\/\//i.test(url)?`<a class="case-source" href="${e(url)}" target="_blank" rel="noopener noreferrer">查看来源网页</a>`:'';
}
function desensitizedNotice(law){
  return law?.desensitized===true?'<div class="desensitized-notice" role="note">本案例已经脱敏处理，相关文本并非未经修改的官方原文，仅供辅助检索与研究参考。</div>':'';
}
function readerMeta(law){
  return [categoryLabel(law.category),law.category==='指导案例'?(law.case_info?.issuer||law.subtype):law.region,`${law.category==='指导案例'?'发布':'版本'} ${law.version_date||'不详'}`,law.category==='指导案例'?'':law.status].filter(Boolean).join(' · ');
}
function caseKeywordLayout(law){
  const layout={text:'',hidden:new Set(),remaining:new Map()};
  if(law.category!=='指导案例')return layout;
  const rows=[...(law.case_info?.keyword_units??(law.units||[]).filter(u=>u.label==='关键词')),...(law.case_info?.inline_keyword_units||[])];
  const keywords=[];
  for(const row of rows){
    if(row.remaining_content!==undefined){
      if(row.keyword_content)keywords.push(row.keyword_content);
      if(row.remaining_content.trim())layout.remaining.set(row.id,row.remaining_content);
      else layout.hidden.add(row.id);
      continue;
    }
    if(row.kind==='heading'){layout.hidden.add(row.id);continue;}
    const lines=row.content.split(/\r?\n/);
    // Older indexes grouped this later section with keywords. Keep it in the
    // body; relocating the header must never swallow substantive case text.
    const cut=lines.findIndex(line=>line.trim()==='执行实施要点');
    const leading=cut<0?lines:lines.slice(0,cut);
    keywords.push(...leading.filter(line=>line.trim()));
    if(cut<0)layout.hidden.add(row.id);
    else layout.remaining.set(row.id,lines.slice(cut).join('\n'));
  }
  layout.text=keywords.length?keywords.join(' '):(law.case_info?.keywords||'');
  return layout;
}
const CASE_HEADINGS=new Set(['关键词','裁判要点','基本案情','裁判结果','裁判理由','相关法条','相关法律规定','要旨','指导意义','诉讼过程','检察履职过程','检察机关履职情况','检察履职情况','履职过程','办案过程','典型意义','基本情况','案件办理过程','执行实施要点']);
function caseHeadingAt(lines,start){
  let joined='',best=null;
  for(let end=start;end<Math.min(lines.length,start+8);end++){
    joined+=lines[end].replace(/\s/g,'').replace(/^[【\[：:]+|[】\]：:]+$/g,'');
    if(CASE_HEADINGS.has(joined))best={label:joined,end:end+1};
    if(![...CASE_HEADINGS].some(label=>label.startsWith(joined)))break;
  }
  return best;
}
function readerOutline(law){
  const items=law.category==='指导案例'?[...law.outline,...(law.case_info?.inline_sections||[]).map(section=>({...section,unit_id:section.anchor_id}))].filter(x=>x.label!=='关键词'):(law.reader_info?.outline||law.outline);
  return items.sort((a,b)=>a.ordinal-b.ordinal||(a.line??-1)-(b.line??-1)).map(x=>`<button data-ordinal="${x.ordinal}" data-id="${e(x.unit_id)}">${e(x.label)}</button>`).join('')||'<p>原文无章节目次，可使用文内搜索。</p>';
}
function effectivityDetails(law){
  const items=law.status_evidence||[];
  const dates=[law.effective_from?'原文施行日期：'+law.effective_from:'',law.effective_until?'终止日期：'+law.effective_until:'',law.superseded_on?'后续修改起点：'+law.superseded_on:''].filter(Boolean);
  if(!items.length&&!dates.length)return '';
  return `<details class="effectivity-evidence"><summary>效力依据${law.status_as_of?' · 截至 '+e(law.status_as_of):''}</summary>${dates.length?`<p>${dates.map(e).join('；')}</p>`:''}${items.map(x=>`<blockquote><small>${e(x.source_title||'当前文件')}${x.date?' · '+e(x.date):''}</small><p>${e(x.text)}</p>${x.source_version_id?`<button type="button" data-evidence-version="${e(x.source_version_id)}" data-evidence-unit="${e(x.unit_id||'')}">阅读依据</button>`:''}</blockquote>`).join('')}</details>`;
}
function normalizedDate(value){
  const text=value.trim();if(!text)return '';
  const m=text.match(/^(\d{4})[-/年]?(\d{1,2})[-/月]?(\d{1,2})日?$/);
  if(!m)throw Error('请按年-月-日输入完整日期，例如2026-01-01');
  const [y,mo,d]=m.slice(1).map(Number),date=new Date('2000-01-01T00:00:00Z');date.setUTCFullYear(y,mo-1,d);
  if(y<1||mo<1||mo>12||d<1||date.getUTCFullYear()!==y||date.getUTCMonth()!==mo-1||date.getUTCDate()!==d)throw Error('请输入有效的年月日');
  return String(y).padStart(4,'0')+'-'+String(mo).padStart(2,'0')+'-'+String(d).padStart(2,'0');
}
function setupDateInputs(){
  for(const id of ['date-from','date-to']){
    const text=$('#'+id),picker=$('#'+id+'-picker');
    text.oninput=()=>text.setCustomValidity('');
    text.onchange=()=>{try{text.value=normalizedDate(text.value);picker.value=text.value;text.setCustomValidity('');updateFilterStyles();}catch(err){text.setCustomValidity(err.message);text.reportValidity();}};
    picker.onchange=()=>{text.value=picker.value;text.setCustomValidity('');updateFilterStyles();};
  }
  $('#advanced-apply').onclick=()=>search();
}
function syncDateControls(){for(const id of ['date-from','date-to']){$('#'+id+'-picker').value=$('#'+id).value;$('#'+id).setCustomValidity('');}}

function params(){const from=normalizedDate($('#date-from').value),to=normalizedDate($('#date-to').value);if(from&&to&&from>to)throw Error('起始日期不能晚于结束日期');const local=state.category==='地方法规';return {query:$('#query').value.trim(),scope:'all',match:$('#match').value,category:state.category,subtype:local||state.category==='指导案例'?$('#subtype').value:'',region:local?$('#region').value:'',status:$('#status').value,date_from:from,date_to:to,latest_local:$('#latest').checked,view:state.view,limit:state.limit,offset:state.offset};}
async function loadCatalog(){
  const data=await api('catalog');state.catalog=data;
  state.categoryCounts=Object.fromEntries(LAW_CATEGORIES.map(x=>[x.value,0]));
  for(const x of data.facets.category)state.categoryCounts[x.name]=x.count;
  const m=data.metadata;
  $('#stat-files').textContent=fmt(m.source_files);$('#stat-versions').textContent=fmt(m.versions);$('#stat-articles').textContent=fmt(m.articles);
  $('#index-info').textContent='索引更新 '+m.indexed_at+' · '+(m.partial_import?'样本索引':'本地全库');
  setFilterOptions('status',data.facets.status.filter(x=>x.name!=='指导状态待核验'));refreshLocalFilterOptions();
  $('#header-index-date').textContent='索引更新 '+m.indexed_at.split(' ')[0];renderTree();updateFilterStyles();
  if(activeFilter)renderFilterChoices();
}
function readInitialCategoryCounts(){
  for(const el of document.querySelectorAll('#tree [data-category-count]')){
    const count=Number(el.textContent.trim().replace(/,/g,''));
    if(Number.isInteger(count)&&count>=0)state.categoryCounts[el.dataset.categoryCount]=count;
  }
}
function renderTree(){
  const counts=state.categoryCounts;
  $('#tree').innerHTML=LAW_CATEGORIES.map(x=>`<button type="button" class="category-btn ${state.category===x.value?'selected':''}" data-category="${e(x.value)}"><span>${e(x.label)}</span><small data-category-count="${e(x.value)}">${counts[x.value]===undefined?'—':fmt(counts[x.value])}</small></button>`).join('');
}
function card(x){
  const unitId=x.saved_kind==='article'?x.unit_id:x.saved_kind==='version'?'':(state.view==='articles'||$('#query').value.trim()?x.unit_id||'':'');
  const savedUnit=x.saved_kind==='article'?x.unit_id:'';
  return `<section class="result-card" data-open="${e(x.version_id)}" data-unit="${e(unitId)}" tabindex="0" role="button" aria-label="阅读${e(x.title)}"><div class="card-top"><h3>${highlight(x.title)}${x.saved_kind==='article'?`<span class="saved-unit-label">${e(x.label)}</span>`:''}</h3><button data-save="${e(x.version_id)}" data-save-unit="${e(savedUnit)}" aria-label="${isSaved(x.version_id,savedUnit)?'取消收藏':'收藏'}">${isSaved(x.version_id,savedUnit)?'★':'☆'}</button></div><div class="meta"><span class="badge">${e(categoryLabel(x.category))}</span>${x.desensitized===true?'<span class="badge desensitized-badge">已脱敏</span>':''}<span>${e(x.category==='指导案例'?x.subtype:x.region)}</span><span>${x.category==='指导案例'?'发布':'版本'} ${e(x.version_date||'日期不详')}</span>${x.category==='指导案例'?'':`<span class="badge status-badge ${statusClass(x.status)}">${e(x.status)}</span>`}${x.source_count>1?`<span>${x.source_count}个来源</span>`:''}${x.label&&state.view==='articles'&&!x.saved_kind?`<span>${e(x.label)}</span>`:''}</div>${x.snippet?`<p class="snippet">${highlight(x.snippet)}</p>`:''}</section>`;
}
function renderCards(container,items){container.innerHTML=items.length?items.map(card).join(''):container.id==='saved-results'?'<div class="empty">暂无收藏<br><small>可在检索结果或阅读窗口收藏需要保留的法规版本。</small></div>':'<div class="empty">没有找到符合条件的结果<br><small>可减少关键词、切换检索范围，或清空筛选条件。</small></div>';container.onclick=ev=>{const b=ev.target.closest('[data-save]');if(b){ev.stopPropagation();toggleSave(items.find(x=>x.version_id===b.dataset.save&&(!b.dataset.saveUnit||x.unit_id===b.dataset.saveUnit)),b.dataset.saveUnit||'');return;}if(window.getSelection()?.toString())return;const c=ev.target.closest('[data-open]');if(c)openLaw(c.dataset.open,c.dataset.unit).catch(fail);};container.onkeydown=ev=>{if((ev.key==='Enter'||ev.key===' ')&&ev.target.matches('[data-open]')){ev.preventDefault();openLaw(ev.target.dataset.open,ev.target.dataset.unit).catch(fail);}};}
function renderQueryInfo(data,p){
  const info=data.query_interpretation||{};
  const recognized=info.article_label&&!info.needs_clarification?'已识别：'+[info.law_title||info.title_terms?.join(' '),info.article_label].filter(Boolean).join(' · '):'';
  const aliases=recognized?[]:(data.title_aliases||[]).map(x=>x.term+'：'+x.title);
  $('#applied').innerHTML=[categoryLabel(state.category),p.region,p.subtype,p.status,p.latest_local?'仅本地较新':'',p.date_from?'起 '+p.date_from:'',p.date_to?'止 '+p.date_to:'',recognized,...aliases].filter(Boolean).map(x=>`<span class="chip">${e(x)}</span>`).join('')+
    (info.needs_clarification?(info.candidates||[]).map(title=>`<button type="button" class="chip query-candidate" data-law-candidate="${e(title)}" aria-label="选择${e(title)}">${e(title)}</button>`).join(''):'');
  $('#applied').onclick=ev=>{const b=ev.target.closest('[data-law-candidate]');if(b){$('#query').value=[b.dataset.lawCandidate,info.article_label,...(info.content_terms||[])].filter(Boolean).join(' ');search();}};
}
function requestedPage(value,pages){
  const text=String(value).trim(),page=Number(text);
  if(!/^[1-9]\d*$/.test(text)||!Number.isSafeInteger(page)||page>pages)throw Error(`请输入 1 至 ${pages} 之间的整数页码`);
  return page;
}
function pageJumpMarkup(page,pages,label){
  return `<form class="page-jump"><label>第 <input type="number" data-page-number value="${page}" min="1" max="${pages}" step="1" required aria-label="${label}"> / ${fmt(pages)} 页</label><button type="submit" ${pages===1?'disabled':''}>跳转</button></form>`;
}
function installPageJump(container,page,pages,onPage){
  container.onsubmit=ev=>{const input=ev.target.querySelector('[data-page-number]');if(!input)return;ev.preventDefault();try{const target=requestedPage(input.value,pages);if(target!==page)Promise.resolve(onPage(target)).catch(fail);}catch(err){fail(err);}};
}
function readerOffsetForOrdinal(ordinal){return Math.floor((ordinal-1)/READER_PAGE_SIZE)*READER_PAGE_SIZE;}
async function search(reset=true){
  if(reset)state.offset=0;
  setWorkspaceMode('results');updateFilterStyles();const request=++state.request;
  $('#results').innerHTML='<div class="loading">正在检索本地法规…</div>';$('#pagination').innerHTML='';$('#applied').innerHTML='';
  try{
    const p=params(),data=await api('search',p);if(request!==state.request)return;
    state.terms=data.highlight_terms;state.result=data;
    $('#result-heading').textContent=p.query?'检索结果':categoryLabel(state.category)||'法规目录';
    $('#result-summary').textContent=`${fmt(data.total)} ${state.view==='articles'?(state.category==='指导案例'?'处片段命中':'处条文命中'):(state.category==='指导案例'?'个案例':'个文本版本')} · ${(data.elapsed_ms/1000).toFixed(2)}秒`;
    renderQueryInfo(data,p);renderCards($('#results'),data.items);
    if(!data.total&&data.message)$('#results').innerHTML=`<div class="empty">${data.query_interpretation?.needs_clarification?'请选择具体法规':'没有找到对应条文'}<br><small>${e(data.message)}</small></div>`;
    const page=Math.floor(state.offset/state.limit)+1,pages=Math.max(1,Math.ceil(data.total/state.limit));
    $('#pagination').innerHTML=`<button id="prev-page" ${state.offset?'':'disabled'}>上一页</button>${pageJumpMarkup(page,pages,'检索结果页码')}<button id="next-page" ${state.offset+state.limit<data.total?'':'disabled'}>下一页</button>`;
    installPageJump($('#pagination'),page,pages,target=>{state.offset=(target-1)*state.limit;return search(false);});
    $('#prev-page').onclick=()=>{state.offset-=state.limit;search(false);};$('#next-page').onclick=()=>{state.offset+=state.limit;search(false);};
  }catch(err){if(request===state.request)$('#results').innerHTML=`<div class="empty error">${e(err.message)}</div>`;}
}
function reset(){state.category='';state.view='documents';state.offset=0;$('#query').value='';$('#match').value='all';for(const k of ['region','subtype','status','date-from','date-to'])$('#'+k).value='';$('#latest').checked=false;$('#view-documents').classList.add('active');$('#view-articles').classList.remove('active');syncDateControls();renderTree();state.request++;setWorkspaceMode('home');updateFilterStyles();}
async function openLaw(id,unitId='',offset=0,keepSearch=false){
  let target;
  if(unitId){const a=await api('article',{unit_id:unitId,context:0});target=a.unit;offset=readerOffsetForOrdinal(target.ordinal);}
  const law=await api('law',{version_id:id,offset,limit:READER_PAGE_SIZE,include_index:true});
  state.law=law;
  if(!keepSearch){state.matches=null;$('#within-query').value='';$('#within-count').textContent='';}
  const cases=law.category==='指导案例';
  $('#reader').hidden=false;document.body.style.overflow='hidden';
  $('#reader-title').textContent=law.title;$('#reader-meta').textContent=readerMeta(law);
  $('#reader-save').textContent=isSaved(id)?'已收藏版本':'收藏版本';
  $('#reader-tools').hidden=cases;$('#reader-version-controls').hidden=cases;$('#jump-form').hidden=cases;
  const versions=cases?{items:[],total:0}:await api('versions',{version_id:id});
  state.versions=versions.items;
  $('#version-select').innerHTML=versions.items.map(x=>`<option value="${e(x.version_id)}">${e(x.version_date||'日期不详')}</option>`).join('');
  $('#version-select').value=cases?'':id;
  $('#compare-select').innerHTML=versions.items.filter(x=>x.version_id!==id).map(x=>`<option value="${e(x.version_id)}">${e(x.version_date||'日期不详')}</option>`).join('');
  $('#compare-open').disabled=versions.total<2;
  $('#outline').innerHTML=readerOutline(law);$('#reader-notes').innerHTML=cases?(desensitizedNotice(law)+caseDetails(law)):effectivityDetails(law);
  $('#source-open').textContent=cases&&law.desensitized===true?'来源文件':'原始文件';
  $('.reader-position').textContent=cases?'案例正文':'法规正文';renderUnits(target?.id||unitId);
}
function unitTools(unit,law){
  const body=unit.kind==='article'||unit.kind==='preamble'&&(law.article_count===0||unit.ordinal>1);
  if(!body)return '';
  return `<div class="unit-tools"><button data-copy="${e(unit.id)}">复制原文</button><button data-unit-save="${e(unit.id)}" aria-pressed="${isSaved(law.version_id,unit.id)}">${isSaved(law.version_id,unit.id)?'已收藏':'收藏'}</button></div>`;
}
function proseContent(unit,law,terms){
  const lines=unit.content.split(/\r?\n/).map(line=>line.trim()).filter(Boolean);
  const plain=text=>text.replace(/\s/g,'');
  const paragraphs=[];let afterAttachment=false;const headingCounts=new Map();
  for(let i=0;i<lines.length;i++){
    if(law.category==='指导案例'){
      const heading=caseHeadingAt(lines,i);
      if(heading&&heading.label!=='关键词'){
        const count=(headingCounts.get(heading.label)||0)+1;headingCounts.set(heading.label,count);
        paragraphs.push(`<h2 class="case-inline-heading" id="${e(unit.id+'-section-'+heading.label+'-'+count)}">${highlight(heading.label,terms)}</h2>`);
        i=heading.end-1;continue;
      }
    }
    let text=lines[i],kind='body';
    const publication=publicationNoteAt(lines,i);
    if(publication){text=publication.text;kind='metadata';i=publication.end-1;}
    // Join only a complete, exact copy of the known title. This repairs Word
    // title line wraps for display without rewriting the stored source text.
    if(kind==='body'&&i===0&&unit.ordinal===1&&law.title){
      let joined='';
      for(let end=i;end<Math.min(lines.length,i+8);end++){
        joined+=lines[end];
        if(plain(joined)===plain(law.title)){text=joined;kind='title';i=end;break;}
        if(!plain(law.title).startsWith(plain(joined)))break;
      }
    }
    if(kind==='body'&&afterAttachment){
      let joined='';
      for(let end=i;end<Math.min(lines.length,i+4);end++){
        if(lines[end].length>85||/[。；：:]/.test(lines[end]))break;
        joined+=lines[end];
        if(/(?:请示|答复|批复|通知|报告|决定|意见|说明|函)$/.test(joined)){
          text=joined;kind='title';i=end;break;
        }
      }
      afterAttachment=false;
    }
    if(kind==='body'){
      if(/^(?:附|附件)\s*[：:]/.test(text)){kind='attachment';afterAttachment=true;}
      else if(text.length<=90&&!/[。；]/.test(text)&&(/^[（(]?\d{4}年\d{1,2}月\d{1,2}日/.test(text)||/^[\u4e00-\u9fffA-Za-z]*[〔［\[(（]\d{4}[〕］\])）].*号$/.test(text)))kind='metadata';
      else if(text.length<=60&&/^[^。；：:]+[：:]$/.test(text))kind='addressee';
      else if(/^(?:此复|特此(?:批复|答复|通知|函复)|专此(?:函复|答复))[。！!]*$/.test(text))kind='closing';
      else if(text.length<=100&&/^(?:[一二三四五六七八九十]+、|[（(][一二三四五六七八九十]+[）)])/.test(text))kind='subheading';
    }
    paragraphs.push(`<p class="prose-${kind}">${highlight(text,terms)}</p>`);
  }
  return paragraphs.join('');
}
function publicationNoteAt(lines,start){
  if(!/^[（(]\d{4}年/.test(lines[start]||''))return null;
  let text='',balance=0;
  for(let end=start;end<Math.min(lines.length,start+12);end++){
    text+=(text?' ':'')+lines[end];
    for(const character of lines[end]){if('（('.includes(character))balance++;else if('）)'.includes(character))balance--;}
    if(balance<0)return null;
    if(balance===0)return /[）)]$/.test(text)&&/(?:通过|批准|发布|公布|修正|修订)/.test(text)?{text,end:end+1}:null;
  }
  return null;
}
function documentBodyContent(unit,law){
  if(law.category==='指导案例')return caseBodyContent(unit,law);
  if(unit.kind!=='preamble'||unit.ordinal!==1||!law.title)return unit.content;
  const normalize=text=>text.normalize('NFKC').replace(/\s/g,'');
  const title=normalize(law.title),lines=unit.content.split(/\r?\n/);let start=0;
  while(start<lines.length){
    if(!lines[start].trim()){start++;continue;}
    let joined='',matched=-1;
    for(let end=start;end<Math.min(lines.length,start+12);end++){
      joined+=normalize(lines[end]);
      if(joined===title){matched=end;break;}
      if(!title.startsWith(joined))break;
    }
    if(matched<0)break;
    start=matched+1;
  }
  return lines.slice(start).join('\n');
}
function caseBodyContent(unit,law){
  if(law.category!=='指导案例'||unit.kind!=='preamble'||unit.ordinal!==1)return unit.content;
  const normalize=text=>text.normalize('NFKC').replace(/\s|[:：()（）]/g,'').replace(/指导案例/g,'指导性案例');
  const title=normalize(law.title||''),label=normalize(law.case_info?.case_label||law.title?.match(/^(?:指导性?案例|检例第)\d+号/)?.[0]||'');
  const forms=[title,label,label&&title.startsWith(label)?title.slice(label.length):''].filter(Boolean);
  const lines=unit.content.split(/\r?\n/);let start=0;
  while(start<lines.length){
    if(!lines[start].trim()){start++;continue;}
    let joined='',matched=-1;
    for(let end=start;end<Math.min(lines.length,start+8);end++){
      joined+=normalize(lines[end]);
      if(forms.includes(joined))matched=end;
      if(!forms.some(form=>form.startsWith(joined)))break;
    }
    if(matched<0)break;
    start=matched+1;
  }
  return lines.slice(start).join('\n');
}
function readerTarget(law,unitId){return law?.reader_info?.redirects?.[unitId]||unitId;}
function scrollReaderTarget(unitId){
  unitId=readerTarget(state.law,unitId);
  const law=state.law,unit=law?.units.find(u=>u.id===unitId);
  const front=unit&&law.category==='指导案例'&&unit.ordinal===1&&caseBodyContent(unit,law)!==unit.content&&caseBodyContent(unit,law).length<180;
  document.getElementById(front?'reader-title':unitId)?.scrollIntoView({block:front?'start':'center'});
}
function renderUnits(target=''){
  const law=state.law,terms=state.matches?[...state.matches.terms]:state.terms;
  target=readerTarget(law,target);
  const presentation=law.reader_info||{},hidden=new Set(presentation.hidden_units||[]);
  const keywords=caseKeywordLayout(law);
  $('#reader-keywords').hidden=!keywords.text;
  $('#reader-keywords').innerHTML=keywords.text?`${[...keywords.hidden].map(id=>`<span id="${e(id)}" class="case-keyword-anchor"></span>`).join('')}<span class="case-keyword-label">关键词：</span><span class="case-keyword-values">${highlight(keywords.text,terms)}</span>`:'';
  $('#reader-content').innerHTML=law.units.length?law.units.filter(u=>!keywords.hidden.has(u.id)).map(original=>{
    const sections=(presentation.sections||[]).filter(section=>section.unit_id===original.id);
    const heading=section=>`<section id="${e(section.anchor_id)}" class="unit heading ${section.anchor_id===target?'focused':''}" data-id="${e(original.id)}"><div class="unit-text">${highlight(section.label,terms)}</div></section>`;
    const before=sections.filter(section=>section.placement==='before').map(heading).join(''),after=sections.filter(section=>section.placement==='after').map(heading).join('');
    if(hidden.has(original.id))return before+after;
    const base={...original,content:presentation.unit_overrides?.[original.id]??keywords.remaining.get(original.id)??original.content},u={...base,content:documentBodyContent(base,law)};
    if(!u.content.trim())return before+`<span id="${e(u.id)}" class="case-leading-anchor"></span>`+after;
    const prose=u.kind==='preamble'&&(law.article_count===0||u.ordinal===1);
    const front=law.category==='指导案例'&&u.ordinal===1&&u.content!==original.content&&u.content.length<180;
    const lines=u.content.split(/\r?\n/).map(line=>line.trim()).filter(Boolean),note=publicationNoteAt(lines,0);
    const publication=u.ordinal===1&&note&&note.end===lines.length;
    return before+`<section id="${e(u.id)}" class="unit ${u.kind} ${prose?'document-prose':''} ${front?'case-frontmatter':''} ${publication?'document-frontmatter':''} ${u.id===target?'focused':''}" data-id="${e(u.id)}"><div class="unit-text">${prose?proseContent(u,law,terms):highlight(u.content,terms)}</div>${front?'':unitTools(u,law)}</section>`+after;
  }).join(''):'<div class="empty">该文件正文未成功提取，请查看原始文件。</div>';
  const page=Math.floor(law.offset/READER_PAGE_SIZE)+1,pages=Math.max(1,Math.ceil((law.unit_count??law.units.length)/READER_PAGE_SIZE));
  const controls=`<button data-page="prev" ${law.offset>0?'':'disabled'}>上一页</button>${pageJumpMarkup(page,pages,'正文页码')}<button data-page="next" ${law.has_more?'':'disabled'}>下一页</button>`;
  for(const id of ['reader-page-controls','reader-bottom-controls']){
    const container=$('#'+id);container.innerHTML=controls;container.hidden=pages<=1;
    installPageJump(container,page,pages,target=>moveReader((target-1)*READER_PAGE_SIZE));
  }
  $('.reader-center').scrollTop=0;if(target)requestAnimationFrame(()=>scrollReaderTarget(target));
}
async function moveReader(offset,target=''){const law=await api('law',{version_id:state.law.version_id,offset,limit:READER_PAGE_SIZE});state.law={...state.law,...law};renderUnits(target);}
async function locateUnit(unitId){unitId=readerTarget(state.law,unitId);const section=[...(state.law?.case_info?.inline_sections||[]),...(state.law?.reader_info?.sections||[])].find(x=>x.anchor_id===unitId);if(section){if(state.law.units.some(x=>x.id===section.unit_id))document.getElementById(unitId)?.scrollIntoView({block:'center'});else await moveReader(readerOffsetForOrdinal(section.ordinal),unitId);return;}const a=await api('article',{unit_id:unitId,context:0});if(state.law.units.some(x=>x.id===unitId)||caseKeywordLayout(state.law).hidden.has(unitId)){document.querySelectorAll('.unit.focused').forEach(x=>x.classList.remove('focused'));const el=document.getElementById(unitId);el?.classList.add('focused');el?.scrollIntoView({block:'center'});}else await moveReader(readerOffsetForOrdinal(a.unit.ordinal),unitId);}
async function copy(s){await navigator.clipboard.writeText(s);toast('已复制');}
function closeReader(){$('#reader').hidden=true;document.body.style.overflow='';state.law=null;$('#query').focus();}
function showUtility(title,html,kind=''){const dialog=$('#utility');dialog.classList.toggle('compare-dialog',kind==='compare');$('#utility-title').textContent=title;$('#utility-content').innerHTML=html;if(!dialog.open)dialog.showModal();}
async function showSources(){const law=state.law,des=law.desensitized===true;showUtility(des?'来源文件（脱敏文本）':'原始来源文件',`<p class="note">${des?'本案例的来源文件已经脱敏处理，并非未经修改的官方原文，不保证完全消除个人信息识别风险。':''}来源指纹绑定当前索引。若原件发生改变，请先更新索引；远程下载需管理员部署原件。</p>`+law.sources.map(s=>`<div class="source-item"><a href="/api/source?id=${encodeURIComponent(s.id)}" data-source-id="${e(s.id)}" download>${e(s.source_rel)}</a><small>实际格式 ${e(s.real_format)} · 原始扩展名 ${e(s.extension)}</small><small>SHA-256 ${e(s.sha256)}</small>${s.error?`<p class="error">${e(s.error)}</p>`:''}</div>`).join(''));$('#utility-content').onclick=async ev=>{const link=ev.target.closest('[data-source-id]');if(!link)return;ev.preventDefault();try{const r=await authorizedFetch('/api/source?id='+encodeURIComponent(link.dataset.sourceId));if(!r.ok)throw Error((await r.json()).error);const url=URL.createObjectURL(await r.blob());const a=document.createElement('a');a.href=url;a.download=link.textContent.split('/').pop();a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(err){fail(err);}};}
async function showCompare(offset=0){
  const left=$('#compare-select').value,right=state.law.version_id;
  const data=await api('compare',{left_version_id:left,right_version_id:right,offset,limit:20});
  showUtility('版本对照 · '+data.right.title,`<p class="comparison-note">按相同条号对照原文，共 ${fmt(data.total)} 处差异。条号调整可能显示为新增或删除。</p><div class="compare-shell"><div class="diff-head"><div><small>对照版本</small><strong>${e(data.left.version_date||'日期不详')}</strong></div><div><small>当前版本</small><strong>${e(data.right.version_date||'日期不详')}</strong></div></div><div class="diff-body">${data.changes.map(c=>`<section class="diff-change"><div class="diff-label">${e(c.label)}<span>${{changed:'文本变化',added:'右侧新增',removed:'左侧独有'}[c.kind]}</span></div><div class="diff-row"><div class="${c.left?'removed':''}">${e(c.left||'此版本无对应内容')}</div><div class="${c.right?'added':''}">${e(c.right||'此版本无对应内容')}</div></div></section>`).join('')||'<div class="empty">未发现原文差异。</div>'}</div><div class="pagination diff-pagination"><button id="diff-prev" ${offset?'':'disabled'}>上一页</button>${pageJumpMarkup(Math.floor(offset/20)+1,Math.max(1,Math.ceil(data.total/20)),'版本对照页码')}<button id="diff-next" ${offset+20<data.total?'':'disabled'}>下一页</button></div></div>`,'compare');
  installPageJump($('.diff-pagination'),Math.floor(offset/20)+1,Math.max(1,Math.ceil(data.total/20)),page=>showCompare((page-1)*20));
  $('#diff-prev').onclick=()=>showCompare(offset-20).catch(fail);$('#diff-next').onclick=()=>showCompare(offset+20).catch(fail);
}
async function withinMove(delta){if(!state.matches)return;const m=state.matches;const index=(m.index+delta+m.total)%m.total;const page=Math.floor(index/100)*100;if(page!==m.offset){const data=await api('search',{query:m.query,scope:'content',version_id:state.law.version_id,view:'articles',limit:100,offset:page});m.items=data.items;m.offset=page;}m.index=index;$('#within-count').textContent=`${index+1} / ${fmt(m.total)}`;await locateUnit(m.items[index-m.offset].unit_id);}

async function showMcp(){
  const info=await api('server-info');
  const local=info.remote?null:await api('mcp-config');
  showUtility('MCP 接入',`<div class="mcp-tabs" role="tablist" aria-label="接入方式"><button id="mcp-local" role="tab">本地接入</button><button id="mcp-remote" role="tab">远程接入</button></div><div id="mcp-panel" class="mcp-form"></div><p class="note">六项只读工具：检索、法规阅读、条文读取、版本列表、版本对照、分类目录。MCP 接口仅提供本地数据的只读查询；接入第三方人工智能客户端后的数据传输与生成内容风险见下方提示。</p><p class="mcp-compliance-note">本项目支持本地法律资料检索。接入第三方人工智能客户端后，相关查询内容及检索结果可能根据客户端的技术机制传输至第三方服务。人工智能生成内容仅供参考，请核验法律文件来源、效力状态及具体条文，避免未经授权上传个人敏感信息、商业秘密及其他依法应当保密的信息。</p>`);
  $('#utility-content').onclick=null;
  function select(mode){
    for(const key of ['local','remote']){$('#mcp-'+key).setAttribute('aria-selected',String(key===mode));$('#mcp-'+key).classList.toggle('active',key===mode);}
    const panel=$('#mcp-panel');
    if(mode==='local'){
      panel.innerHTML=local?`<p>配置按当前安装目录自动生成，复制到支持 stdio 的客户端即可。程序内的数据和原件相对安装位置定位，无需手工填写路径。移动安装目录后重新复制配置。</p><pre>${e(JSON.stringify(local,null,2))}</pre><button id="copy-mcp" class="primary">一键复制本地配置</button>`:`<p>请在运行客户端的电脑上安装分发包，双击“一键安装.cmd”，将生成的 mcp-config.json 合并到客户端配置。服务器路径不能用于本地 stdio。</p>`;
      if(local)$('#copy-mcp').onclick=()=>copy(JSON.stringify(local,null,2)).catch(fail);
      return;
    }
    panel.innerHTML=`<p>连接已部署的 Streamable HTTP 服务。公网地址须使用 HTTPS。</p><label>MCP 地址<input id="mcp-url" type="url" value="${e(info.public_url.replace(/\/$/,'')+'/mcp')}" spellcheck="false"></label><label>访问令牌<input id="mcp-token" type="password" autocomplete="off" placeholder="管理员提供的 Bearer Token"></label><pre id="mcp-preview"></pre><button id="copy-mcp" class="primary">一键复制远程配置</button><p class="note">适用于支持 URL 和 Authorization 请求头的客户端。令牌不会发送到此配置界面或写入浏览器存储。</p>`;
    function configuration(){const url=$('#mcp-url').value.trim();const parsed=new URL(url);if(!['http:','https:'].includes(parsed.protocol)||parsed.username||parsed.password||parsed.search||parsed.hash)throw Error('请输入不含凭据或查询参数的 HTTP(S) 地址');if(parsed.protocol!=='https:'&&!['localhost','127.0.0.1','[::1]'].includes(parsed.hostname))throw Error('公网接入必须使用 HTTPS');return {mcpServers:{'national-laws-remote':{url,headers:{Authorization:'Bearer '+($('#mcp-token').value.trim()||'YOUR_API_TOKEN')}}}};}
    function preview(){try{const config=configuration();config.mcpServers['national-laws-remote'].headers.Authorization='Bearer YOUR_API_TOKEN';$('#mcp-preview').textContent=JSON.stringify(config,null,2);}catch(err){$('#mcp-preview').textContent=err.message;}}
    $('#mcp-url').oninput=preview;$('#mcp-token').oninput=preview;preview();
    $('#copy-mcp').onclick=()=>{try{copy(JSON.stringify(configuration(),null,2)).catch(fail);}catch(err){fail(err);}};
  }
  $('#mcp-local').onclick=()=>select('local');$('#mcp-remote').onclick=()=>select('remote');select(info.remote?'remote':'local');
}
async function showAbout(){
  const info=await api('about');
  const docs=Object.values(info.legal_docs||{}).map(doc=>`<li><a href="${e(doc.url)}" target="_blank" rel="noopener">${e(doc.title)}</a></li>`).join('');
  const html=`<div class="about-grid">
    <p><strong>${e(info.name)}</strong> v${e(info.version)} · ${e(info.nature)}</p>
    <p>本工具不代表任何国家机关、司法机关、监管机构或法律服务机构，也不意味着取得上述机构的授权、认可或背书。</p>
    <dl>
      <dt>数据快照日期</dt><dd>${e(info.data_snapshot_date)}（依本地数据清单记录）</dd>
      <dt>数据版本</dt><dd>${e(info.data_version)}</dd>
      <dt>开发者</dt><dd>${e(info.developer?.display_name||'个人开发者')} · <a href="${e(info.developer?.github||info.links.github)}" target="_blank" rel="noopener noreferrer">GitHub</a></dd>
      <dt>特别说明</dt><dd>指导案例已经脱敏处理，并非未经修改的官方原文，不保证完全消除个人信息识别风险。本地离线数据受采集时间、来源及技术处理影响，不保证完整、准确、实时或现行有效；具体法律适用请以有权机关正式公布的现行有效文本为准。</dd>
      <dt>第三方许可</dt><dd>随包第三方组件许可见<a href="/api/legal?id=third_party" target="_blank" rel="noopener">第三方组件及许可证</a>。</dd>
    </dl>
    <p><strong>声明与法律文件</strong></p><ul class="about-links">${docs}</ul>
    <p class="note">反馈：一般问题与法律文本纠错可通过 <a href="${e(info.links.issues)}" target="_blank" rel="noopener noreferrer">GitHub Issues</a>；涉及个人信息、隐私等敏感事项请勿在公开 Issue 中披露，处理渠道见<a href="/api/legal?id=security" target="_blank" rel="noopener">安全与敏感信息反馈</a>。</p>
    <p class="note">GitHub 项目：<a href="${e(info.links.github)}" target="_blank" rel="noopener noreferrer">${e(info.links.github)}</a></p>
  </div>`;
  showUtility('关于法律法规库',html);
}
async function showSaved(){
  const request=++state.request;setWorkspaceMode('saved');
  if(!saved.length){renderCards($('#saved-results'),saved);return;}
  $('#saved-results').innerHTML='<div class="loading">正在读取收藏法规的最新效力…</div>';
  try{
    const ids=[...new Set(saved.map(x=>x.version_id))],metadata=new Map();
    for(let i=0;i<ids.length;i+=100){const data=await api('statuses',{version_ids:ids.slice(i,i+100).join(',')});for(const x of data.items)metadata.set(x.version_id,x);}
    if(request!==state.request)return;
    saved=saved.map(x=>{const current=metadata.get(x.version_id);return current?{...x,status:current.status,status_basis:current.status_basis}:{...x,status:'未收录',status_basis:'当前索引中没有找到此收藏版本'};});
    try{localStorage.setItem('national-laws-saved-v1',JSON.stringify(saved));}catch{}
    renderCards($('#saved-results'),saved);
  }catch(err){if(request===state.request){renderCards($('#saved-results'),saved.map(x=>({...x,status:'状态暂不可用',status_basis:err.message})));toast('收藏效力暂未读取，请稍后重试');}}
}
async function reindex(){const d=await api('reindex',{}, {method:'POST',headers:{'X-Local-Request':'1'}});toast('已开始更新，原索引可继续检索');$('#reindex').disabled=true;const timer=setInterval(async()=>{try{const p=await api('progress');$('#reindex').textContent=p.running?`更新 ${fmt(p.current)}/${fmt(p.total)}`:'更新索引';if(!p.running){clearInterval(timer);$('#reindex').disabled=false;if(p.error)toast(p.error);else{await loadCatalog();await search();toast('索引已更新');}}}catch{clearInterval(timer);$('#reindex').disabled=false;}},3000);}
$('#search-form').onsubmit=ev=>{ev.preventDefault();search();};$('#reset').onclick=reset;$('#brand').onclick=reset;$('#search-open').onclick=reset;$('#tree').onclick=ev=>{const b=ev.target.closest('[data-category]');if(b){state.category=b.dataset.category;updateFilterStyles();refreshLocalFilterOptions();renderTree();search();}};for(const k of ['region','subtype','status'])$('#'+k).onchange=()=>{if(k==='region')refreshLocalFilterOptions();updateFilterStyles();if(document.body.dataset.workspace==='results')search();};$('#match').onchange=()=>{updateFilterStyles();if(state.category!=='地方法规'&&document.body.dataset.workspace==='results')search();};$('#latest').onchange=updateFilterStyles;setupDateInputs();setupFilterMenus();$('#advanced-toggle').onclick=()=>{closeFilterMenu();const hide=!$('#advanced').hidden;$('#advanced').hidden=hide;$('#advanced-toggle').setAttribute('aria-expanded',String(!hide));if(!hide)positionAdvancedFilters();};for(const v of ['documents','articles'])$('#view-'+v).onclick=()=>{state.view=v;$('#view-documents').classList.toggle('active',v==='documents');$('#view-articles').classList.toggle('active',v==='articles');search();};$('#saved-open').onclick=showSaved;$('#about-open').onclick=()=>showAbout().catch(fail);$('#mcp-open').onclick=()=>showMcp().catch(fail);$('#reindex').onclick=()=>reindex().catch(fail);$('#utility-close').onclick=()=>$('#utility').close();$('#reader-close').onclick=closeReader;$('#reader-save').onclick=()=>toggleSave(state.law);$('#source-open').onclick=()=>showSources().catch(fail);$('#version-select').onchange=()=>openLaw($('#version-select').value).catch(fail);$('#compare-open').onclick=()=>showCompare().catch(fail);$('#outline').onclick=ev=>{const b=ev.target.closest('[data-ordinal]');if(b)locateUnit(b.dataset.id).catch(fail);};$('#reader-content').onclick=async ev=>{try{const c=ev.target.closest('[data-copy]'),bookmark=ev.target.closest('[data-unit-save]');if(c)await copy(state.law.units.find(u=>u.id===c.dataset.copy).content);if(bookmark)toggleSave(state.law,bookmark.dataset.unitSave);}catch(err){fail(err);}};for(const k of ['reader-page-controls','reader-bottom-controls'])$('#'+k).onclick=ev=>{const b=ev.target.closest('[data-page]');if(b)moveReader(b.dataset.page==='next'?state.law.offset+READER_PAGE_SIZE:Math.max(0,state.law.offset-READER_PAGE_SIZE)).catch(fail);};$('#jump-form').onsubmit=async ev=>{ev.preventDefault();const q=$('#jump-number').value.trim();try{const data=await api('search',{query:q,version_id:state.law.version_id,view:'articles',limit:10});if(!data.items.length)throw Error('没有找到此条号');await locateUnit(data.items[0].unit_id);}catch(err){fail(err);}};$('#within-form').onsubmit=async ev=>{ev.preventDefault();try{const query=$('#within-query').value.trim();if(!query){state.matches=null;$('#within-count').textContent='';renderUnits();return;}const data=await api('search',{query,scope:'content',version_id:state.law.version_id,view:'articles',limit:100});if(!data.total){toast('本法规内未找到匹配内容');return;}state.matches={query,terms:data.highlight_terms,total:data.total,index:-1,offset:0,items:data.items};renderUnits();await withinMove(1);}catch(err){fail(err);}};$('#within-prev').onclick=()=>withinMove(-1).catch(fail);$('#within-next').onclick=()=>withinMove(1).catch(fail);document.addEventListener('keydown',ev=>{if(ev.key==='Escape'&&!$('#utility').open&&!$('#reader').hidden)closeReader();if((ev.ctrlKey||ev.metaKey)&&ev.key==='f'&&!$('#reader').hidden&&!$('#utility').open){ev.preventDefault();$('#within-query').focus();$('#within-query').select();}});
saveCount();readInitialCategoryCounts();renderTree();setWorkspaceMode('home');updateFilterStyles();
loadCatalog().catch(err=>{$('#header-index-date').textContent='目录暂不可用';fail(err);});
api('server-info').then(info=>{$('#reindex').hidden=!info.local_admin;$('#access-token').hidden=!info.remote;}).catch(()=>{});
$('#access-token').onclick=()=>requestToken().then(()=>loadCatalog()).catch(fail);

$('#reader-notes').onclick=ev=>{const b=ev.target.closest('[data-evidence-version]');if(b)openLaw(b.dataset.evidenceVersion,b.dataset.evidenceUnit||'').catch(fail);};
