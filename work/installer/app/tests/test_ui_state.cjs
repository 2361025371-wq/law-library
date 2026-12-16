// Pure JavaScript state checks; this does not drive a browser or user session.
const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const path=require('node:path');
const nodes=new Map();
function element(id){if(!nodes.has(id))nodes.set(id,{id,value:'',checked:false,hidden:false,innerHTML:'',textContent:'',dataset:{},style:{},classList:{add(){},remove(){},toggle(){}},setAttribute(){},setCustomValidity(){},reportValidity(){},focus(){this.focused=true;},select(){},appendChild(child){child.parentElement=this;},scrollIntoView(){},dispatchEvent(ev){this.onchange?.(ev);},getBoundingClientRect(){return this.rect||{left:282,top:620,bottom:656,width:180,height:300};}});return nodes.get(id);}
const ctx=vm.createContext({document:{body:{dataset:{workspace:'home'},style:{},classList:{add(){},remove(){},toggle(){}}},querySelector:s=>element(s.slice(1)),querySelectorAll:()=>[],getElementById:element,addEventListener(){}},localStorage:{getItem:()=>null,setItem(){}},window:{innerWidth:1280,innerHeight:720,addEventListener(){},getSelection:()=>({toString:()=>''})},navigator:{clipboard:{writeText:async()=>{}}},fetch:()=>new Promise(()=>{}),setTimeout:()=>0,clearTimeout(){},requestAnimationFrame:f=>f(),URLSearchParams,URL,Headers,Event,console});
element('match').value='all';
vm.runInContext(fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8'),ctx);
// fetch is deliberately still pending: navigation must already be usable.
for(const label of ['宪法','法律','司法解释','行政法规','监察法规','地方性法规','指导案例'])assert(element('tree').innerHTML.includes(label));
assert.equal((element('tree').innerHTML.match(/data-category="/g)||[]).length,7);
assert.equal(typeof element('tree').onclick,'function');
assert(!element('tree').innerHTML.includes('>0</small>'));
vm.runInContext(`
state.law={version_id:'v1',title:'测试法规',version_date:'2026-01-01',status:'有效',category:'法律',region:'全国',offset:0,unit_count:2,has_more:true,units:[{id:'u1',label:'第一条',kind:'article',content:'第一条 原文内容。',locator:'原文段落 1'}]};
toggleSave(state.law);toggleSave(state.law,'u1');
if(saved.length!==2||!isSaved('v1')||!isSaved('v1','u1'))throw Error('Version and article bookmarks are not independent');
toggleSave(state.law,'u1');if(saved.length!==1||!isSaved('v1')||isSaved('v1','u1'))throw Error('Removing article bookmark removed version');
toggleSave(state.law,'u1');
if(!card(saved.find(x=>x.unit_id==='u1')).includes('data-unit="u1"'))throw Error('Saved article does not reopen at its own unit');
renderUnits();
`,ctx);
const reader=element('reader-content').innerHTML;
assert(reader.includes('data-unit-save="u1"'));
assert(!reader.includes('复制引用')&&!reader.includes('原文段落'));
assert.equal(vm.runInContext("unitTools({id:'heading',kind:'heading',ordinal:2},state.law)",ctx),'');
assert.equal(vm.runInContext("unitTools({id:'title',kind:'preamble',ordinal:1},{...state.law,article_count:2})",ctx),'');
assert(vm.runInContext("unitTools({id:'body',kind:'preamble',ordinal:1},{...state.law,article_count:0})",ctx).includes('data-copy="body"'));
const controls=element('reader-page-controls').innerHTML;
assert(controls.includes('上一页')&&controls.includes('下一页')&&!controls.includes('正文单元'));
assert.equal(vm.runInContext("normalizedDate('20260101')",ctx),'2026-01-01');
assert.equal(vm.runInContext("normalizedDate('2026/1/2')",ctx),'2026-01-02');
assert.throws(()=>vm.runInContext("normalizedDate('2026-02-30')",ctx));
const html=fs.readFileSync(path.join(__dirname,'../web/index.html'),'utf8');
assert(!html.includes('report-open'));
assert(html.includes('date-from-picker')&&html.includes('advanced-apply'));
assert(!html.includes('id="scope"')&&!html.includes('全部内容'));
assert(/id="region-filter"[^>]*hidden/.test(html)&&/id="subtype-filter"[^>]*hidden/.test(html));
vm.runInContext(`
renderQueryInfo({title_aliases:[],query_interpretation:{law_title:'中华人民共和国民法典',article_label:'第55条',content_terms:[]}},{});
`,ctx);
assert(element('applied').innerHTML.includes('已识别：中华人民共和国民法典 · 第55条'));
vm.runInContext(`
renderQueryInfo({title_aliases:[],query_interpretation:{needs_clarification:true,candidates:['中华人民共和国劳动法','中华人民共和国劳动合同法'],article_label:'第55条',content_terms:['合同']}},{});
search=()=>{globalThis.candidateSearchCalled=true;};
document.querySelector('#applied').onclick({target:{closest:()=>({dataset:{lawCandidate:'中华人民共和国劳动法'}})}});
`,ctx);
assert(element('applied').innerHTML.includes('data-law-candidate="中华人民共和国劳动合同法"'));
assert.equal(element('query').value,'中华人民共和国劳动法 第55条 合同');
assert.equal(ctx.candidateSearchCalled,true);
assert(!fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8').includes("query:q.startsWith('第')"));
console.log('Passed: bookmarks, reader controls, dates, query recognition, ambiguous law selection and shared reader query parsing.');
assert.equal(vm.runInContext("statusClass('现行有效')",ctx),'valid');
const evidence=vm.runInContext(`effectivityDetails({status_as_of:'2026-12-12',status_basis:'库内规则',effectivity_date_note:'原文规定自公布之日起施行，具体日期采用文件名日期线索',effective_from:'2021-01-01',status_evidence:[{text:'本法自2021年1月1日起施行。',source_version_id:'v1',unit_id:'u1',locator:'原文段落 1'}]})`,ctx);
assert(evidence.includes('2021-01-01')&&evidence.includes('data-evidence-unit="u1"'));
assert(!evidence.includes('原文段落')&&!evidence.includes('库内规则')&&!evidence.includes('具体日期采用文件名日期线索'));
assert.equal(vm.runInContext("effectivityDetails({status_basis:'库内规则'})",ctx),'');
assert(!fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8').includes('e(law.date_basis)'));
vm.runInContext(`
state.category='地方法规';document.querySelector('#region').value='北京';document.querySelector('#subtype').value='地方性法规';updateFilterStyles();
if(document.querySelector('#region-filter').hidden||document.querySelector('#subtype-filter').hidden)throw Error('Local filters should be visible');
if(document.querySelector('#advanced').parentElement.id!=='advanced-popup-slot'||document.querySelector('#advanced-toggle').hidden)throw Error('Local advanced popup must remain available');
if(params().region!=='北京'||params().subtype!=='地方性法规'||params().scope!=='all')throw Error('Local search constraints lost');
state.category='法律';updateFilterStyles();
if(!document.querySelector('#region-filter').hidden||!document.querySelector('#subtype-filter').hidden)throw Error('Local filters leaked into national laws');
if(document.querySelector('#advanced').parentElement.id!=='inline-advanced-slot'||document.querySelector('#advanced').hidden||!document.querySelector('#advanced-toggle').hidden)throw Error('All national filters must be visible inline');
if(params().region||params().subtype||document.querySelector('#region').value||document.querySelector('#subtype').value)throw Error('Hidden local constraints were not cleared');
state.catalog={tree:[{category:'地方法规',region:'北京',subtype:'地方性法规',count:3},{category:'地方法规',region:'上海',subtype:'经济特区法规',count:2},{category:'法律',region:'全国',subtype:'',count:7}],facets:{}};
if(localFacet('region').some(x=>x.name==='全国'))throw Error('National region leaked into local facets');
if(localFacet('subtype','北京').length!==1||localFacet('subtype','北京')[0].count!==3)throw Error('Subtype counts do not follow the selected region');
document.querySelector('#status').options=[{value:'',textContent:'全部效力状态',dataset:{}},{value:'现行有效',textContent:'现行有效',dataset:{count:'22597'}}];
document.querySelector('#status').value='';openFilterMenu('status');
if(document.querySelector('#filter-popover').hidden)throw Error('Custom menu did not open');
if(document.querySelector('#advanced').hidden)throw Error('Opening a menu hid inline date filters');
if(parseFloat(document.querySelector('#filter-popover').style.top)>=620)throw Error('Bottom composer menu did not open upward');
chooseFilter(1);
if(document.querySelector('#status').value!=='现行有效'||!document.querySelector('#filter-popover').hidden)throw Error('Custom choice did not commit and close');
if(document.querySelector('#status-value').textContent!=='现行有效'||document.querySelector('#status-count').textContent!=='22,597')throw Error('Selected label and count not synchronized');
`,ctx);
console.log('Passed: local-only filters, cleared hidden constraints, linked local facets and custom menu selection/position.');
(async()=>{
  await vm.runInContext(`
  for(const id of ['region','subtype','status'])document.querySelector('#'+id).options=[{outerHTML:'<option value="">全部</option>'}];
  api=()=>new Promise(resolve=>{globalThis.finishCatalog=resolve;});
  globalThis.pendingCatalog=loadCatalog();
  state.category='法律';setWorkspaceMode('results');renderTree();
  finishCatalog({metadata:{source_files:3,versions:3,articles:3,indexed_at:'2026-12-12 12:00:00'},facets:{category:[{name:'法律',count:3}],region:[],subtype:[],status:[]}});
  pendingCatalog;
  `,ctx);
  assert.equal(vm.runInContext('document.body.dataset.workspace',ctx),'results');
  assert.equal(vm.runInContext('state.category',ctx),'法律');
  assert(element('tree').innerHTML.includes('data-category-count="法律">3</small>'));
  console.log('Passed: categories exist before catalog, late catalog preserves navigation and refreshes counts.');
  await vm.runInContext(`
  api=async(name)=>{if(name!=='statuses')throw Error('Unexpected endpoint');return {items:[{version_id:'v1',status:'现行有效',status_basis:'库内规则'}]};};
  showSaved();
  `,ctx);
  assert(element('saved-results').innerHTML.includes('现行有效'));
  assert(!element('saved-results').innerHTML.includes('效力待核验'));
  console.log('Passed: effective status styling, source evidence and bookmark status refresh.');
  await vm.runInContext(`
  globalThis.readerCalls=[];
  api=async(name)=>{readerCalls.push(name);if(name==='law')return {...caseReaderFixture,outline:[]};throw Error('Guiding cases must not request law versions');};
  openLaw('case-reader');
  `,ctx);
  assert(element('reader-tools').hidden&&element('reader-version-controls').hidden&&element('jump-form').hidden);
  assert.deepEqual(Array.from(ctx.readerCalls),['law']);
  assert(element('reader-page-controls').hidden&&element('reader-bottom-controls').hidden);
  assert(element('reader-keywords').innerHTML.includes('关键词：'));
  await vm.runInContext(`
  api=async(name)=>name==='law'?{version_id:'law-again',category:'法律',title:'测试法规',article_count:1,offset:0,unit_count:160,has_more:true,outline:[],units:[]}:{items:[{version_id:'law-again',version_date:'2026-01-01'},{version_id:'law-old',version_date:'2020-01-01'}],total:2};
  openLaw('law-again');
  `,ctx);
  assert(!element('reader-tools').hidden&&!element('reader-version-controls').hidden&&!element('jump-form').hidden);
  assert(!element('compare-open').disabled);
  assert(element('compare-select').innerHTML.includes('law-old'));
  assert(!element('reader-page-controls').hidden&&!element('reader-bottom-controls').hidden);
  console.log('Passed: case version controls hidden, law version controls restored and single-page navigation omitted.');
  await vm.runInContext(`
  (async()=>{document.querySelector('#utility').showModal=function(){this.open=true;};
  api=async(name)=>name==='server-info'?{remote:false,public_url:'http://127.0.0.1:8877'}:{mcpServers:{'national-laws-local':{command:'python',args:['mcp_server.py','--transport','stdio']}}};
  globalThis.copiedConfig='';copy=async text=>{globalThis.copiedConfig=text;};
  await showMcp();
  await document.querySelector('#copy-mcp').onclick();})();
  `,ctx);
  assert(element('utility-content').innerHTML.includes('本地接入')&&element('utility-content').innerHTML.includes('远程接入'));
  assert(element('utility-content').innerHTML.includes('接入第三方人工智能客户端后')&&element('utility-content').innerHTML.includes('人工智能生成内容仅供参考'));
  assert(JSON.parse(ctx.copiedConfig).mcpServers['national-laws-local']);
  await vm.runInContext(`
  (async()=>{document.querySelector('#mcp-remote').onclick();
  document.querySelector('#mcp-url').value='https://laws.example.com/mcp';
  document.querySelector('#mcp-token').value='private-user-token';
  document.querySelector('#mcp-token').oninput();
  await document.querySelector('#copy-mcp').onclick();})();
  `,ctx);
  assert.equal(JSON.parse(ctx.copiedConfig).mcpServers['national-laws-remote'].headers.Authorization,'Bearer private-user-token');
  assert(!element('mcp-preview').textContent.includes('private-user-token'));
  await vm.runInContext(`
  (async()=>{api=async()=>({remote:true,public_url:'https://laws.example.com'});
  await showMcp();document.querySelector('#mcp-local').onclick();})();
  `,ctx);
  assert(element('mcp-panel').innerHTML.includes('客户端的电脑'));
  assert(!element('mcp-panel').innerHTML.includes('"command"'));
  console.log('Passed: local/remote MCP tabs, copied JSON, masked token preview and remote path isolation.');
})().catch(err=>{console.error(err);process.exitCode=1;});

// Non-article correspondence uses paragraphs without changing copied source.
const proseUnit={ordinal:1,content:'最高人民法院\n关于示例问题\n的答复\n1995年9月6日      〔1995〕法行字第9号\n湖南省高级人民法院：\n你院请示收悉。答复如下：\n正文引用《某规定》，保留原文。\n此复。\n附：\n湖南省高级人民法院\n关于示例问题的请示\n1995年5月15日\n最高人民法院：\n附件正文。'};
ctx.proseUnit=proseUnit;
const prose=vm.runInContext("proseContent(proseUnit,{title:'最高人民法院关于示例问题的答复'},['正文'])",ctx);
assert(prose.includes('class="prose-title">最高人民法院关于示例问题的答复'));
assert(prose.includes('class="prose-metadata"'));
assert(prose.includes('class="prose-addressee">湖南省高级人民法院：'));
assert(prose.includes('class="prose-closing">此复。'));
assert(prose.includes('class="prose-attachment">附：'));
assert(prose.includes('class="prose-title">湖南省高级人民法院关于示例问题的请示'));
assert(prose.includes('<mark>正文</mark>'));
assert.equal(prose.replace(/<[^>]*>/g,'').replace(/\s/g,''),proseUnit.content.replace(/\s/g,''));
const unsafe=vm.runInContext("proseContent({ordinal:1,content:'<script>alert(1)</script>\\n原文 & 内容'},{title:'其他文件'},[])",ctx);
assert(!unsafe.includes('<script>')&&unsafe.includes('&lt;script&gt;'));
const css=fs.readFileSync(path.join(__dirname,'../web/style.css'),'utf8');
assert(css.includes('.document-prose.focused{background:transparent;outline:none;'));
if(process.env.LAW_PROSE_FIXTURE){
  const real=JSON.parse(fs.readFileSync(process.env.LAW_PROSE_FIXTURE,'utf8'));
  ctx.realProse=real;
  const rendered=vm.runInContext("realProse.units.map(u=>proseContent(u,realProse,[])).join('')",ctx);
  const decode=text=>text.replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&#39;/g,"'").replace(/&amp;/g,'&');
  assert.equal(decode(rendered.replace(/<[^>]*>/g,'')).replace(/\s/g,''),real.units.map(u=>u.content).join('').replace(/\s/g,''));
  assert(rendered.includes('prose-attachment')&&rendered.includes('prose-addressee'));
  console.log('Passed: real reply and attached request preserve every non-whitespace character.');
}
console.log('Passed: document paragraphs, wrapped titles, date/number, addressee, attachments, highlighting and HTML escaping.');

vm.runInContext(`
state.catalog={tree:[{category:'指导案例',subtype:'最高人民法院',count:279},{category:'指导案例',subtype:'最高人民检察院',count:261}],facets:{}};
state.category='指导案例';document.querySelector('#status').value='现行有效';document.querySelector('#latest').checked=true;
updateFilterStyles();refreshLocalFilterOptions();document.querySelector('#subtype').value='最高人民检察院';
if(document.querySelector('#subtype-filter').hidden||!document.querySelector('#region-filter').hidden)throw Error('Case publisher filter unavailable');
if(params().subtype!=='最高人民检察院'||params().status||params().latest_local)throw Error('Case filters inherited law status constraints');
if(!document.querySelector('#status-filter').hidden||!document.querySelector('#jump-form'))throw Error('Case state filter must be distinct');
if(document.querySelector('#view-documents').textContent!=='案例全文')throw Error('Case view label incorrect');
state.category='法律';updateFilterStyles();
`,ctx);
console.log('Passed: guiding case navigation, publisher filters, case labels and cleared law-only constraints.');

ctx.caseReaderFixture={version_id:'case-reader',category:'指导案例',title:'检例第102号：示例案',subtype:'最高人民检察院',region:'全国',status:'指导状态待核验',status_basis:'按用户提供的两高指导性案例原件收录；未逐件核验是否仍应参照。',article_count:0,offset:0,has_more:false,case_info:{issuer:'最高人民检察院',case_label:'检例第102号',batch:'批次信息',source_url:'https://www.spp.gov.cn/example.html',keywords:'侵犯商业秘密',keyword_units:[{id:'kw-heading',ordinal:2,kind:'heading',label:'关键词',content:'【关键词】'},{id:'kw-body',ordinal:3,kind:'preamble',label:'关键词',content:'侵犯商业秘密\n司法鉴定 专家辅助办案 证据链'}]},units:[{id:'kw-heading',ordinal:2,kind:'heading',label:'关键词',content:'【关键词】'},{id:'kw-body',ordinal:3,kind:'preamble',label:'关键词',content:'侵犯商业秘密\n司法鉴定 专家辅助办案 证据链'},{id:'case-main',ordinal:4,kind:'preamble',label:'要旨',content:'办理侵犯商业秘密犯罪案件，应依法审查证据。'}]};
vm.runInContext(`
globalThis.previousReaderLaw=state.law;state.law=caseReaderFixture;renderUnits('kw-heading');
`,ctx);
assert(!element('reader-keywords').hidden);
assert(element('reader-keywords').innerHTML.includes('侵犯商业秘密')&&element('reader-keywords').innerHTML.includes('证据链'));
assert(element('reader-keywords').innerHTML.includes('id="kw-heading"')&&element('reader-keywords').innerHTML.includes('id="kw-body"'));
assert(!element('reader-content').innerHTML.includes('【关键词】')&&!element('reader-content').innerHTML.includes('id="kw-body"'));
assert(element('reader-content').innerHTML.includes('应依法审查证据'));
assert(!vm.runInContext('readerMeta(caseReaderFixture)',ctx).includes('指导状态待核验'));
assert(!vm.runInContext('card(caseReaderFixture)',ctx).includes('指导状态待核验'));
assert(vm.runInContext("readerMeta({category:'法律',status:'现行有效'})",ctx).includes('现行有效'));
const caseSource=vm.runInContext('caseDetails(caseReaderFixture)',ctx);
assert(caseSource.includes('查看来源网页')&&caseSource.includes('https://www.spp.gov.cn/example.html'));
for(const value of ['按用户提供','未逐件核验','指导状态待核验','批次信息','最高人民检察院','关键词'])assert(!caseSource.includes(value));
assert.equal(vm.runInContext("caseDetails({case_info:{source_url:'javascript:alert(1)'}})",ctx),'');
vm.runInContext(`
state.law={...caseReaderFixture,offset:9,units:[caseReaderFixture.units[2]]};renderUnits();
`,ctx);
assert(element('reader-keywords').innerHTML.includes('证据链'));
ctx.legacyKeywords={...ctx.caseReaderFixture,case_info:{keyword_units:[{id:'mixed',kind:'preamble',label:'关键词',content:'执行/执行实施/提级执行\n执行实施要点\n人民法院应保留完整的执行实施内容。'}]}};
const legacy=vm.runInContext('caseKeywordLayout(legacyKeywords)',ctx);
assert.equal(legacy.text,'执行/执行实施/提级执行');
assert(legacy.remaining.get('mixed').includes('人民法院应保留完整的执行实施内容。'));
assert(!legacy.hidden.has('mixed'));
vm.runInContext('state.law=previousReaderLaw',ctx);
console.log('Passed: inline keywords, multiline preservation, paged headers, original anchors, source-only notes and hidden case status.');

assert.equal(vm.runInContext("requestedPage('3',5)",ctx),3);
for(const value of ['0','-1','1.5','2e0','','6'])assert.throws(()=>vm.runInContext(`requestedPage(${JSON.stringify(value)},5)`,ctx));
assert.equal(vm.runInContext('readerOffsetForOrdinal(80)',ctx),0);
assert.equal(vm.runInContext('readerOffsetForOrdinal(81)',ctx),80);
vm.runInContext(`
globalThis.pageJumpCalls=[];globalThis.pagerTest={};
installPageJump(pagerTest,1,5,page=>pageJumpCalls.push(page));
pagerTest.onsubmit({target:{querySelector:()=>({value:'4'})},preventDefault(){}});
pagerTest.onsubmit({target:{querySelector:()=>({value:'6'})},preventDefault(){}});
`,ctx);
assert.deepEqual(Array.from(ctx.pageJumpCalls),[4]);
vm.runInContext(`
globalThis.oldPagingLaw=state.law;globalThis.oldMoveReader=moveReader;
moveReader=offset=>{globalThis.chosenReaderOffset=offset;};
state.law={...caseReaderFixture,unit_count:240,offset:0,has_more:true};renderUnits();
document.querySelector('#reader-bottom-controls').onsubmit({target:{querySelector:()=>({value:'3'})},preventDefault(){}});
state.law=oldPagingLaw;moveReader=oldMoveReader;
state.category='指导案例';state.view='articles';state.offset=80;updateFilterStyles();
if(state.view!=='documents'||state.offset!==0||!document.querySelector('#result-view-controls').hidden)throw Error('Case fragments mode remains selectable');
state.category='法律';updateFilterStyles();
if(document.querySelector('#result-view-controls').hidden)throw Error('Law article view was removed');
`,ctx);
assert.equal(ctx.chosenReaderOffset,160);
assert(element('reader-bottom-controls').innerHTML.includes('data-page-number'));
ctx.wrappedCase={category:'指导案例',title:'指导性案例100号：山东登海先锋种业有限公司诉陕西农丰种业有限责任公司、山西大丰种业有限公司侵害植物新品种权纠纷案',case_info:{case_label:'指导性案例100号'}};
ctx.wrappedUnit={kind:'preamble',ordinal:1,content:'指导案例100号：山东登海先锋种业有限公司诉陕西农丰种业有限责任公司、山西大丰种业有限公司侵害植物新品种权纠纷案\n指导案例100号\n山东登海先锋种业有限公司诉陕西农丰种业\n有限责任公司、山西大丰种业有限公司\n侵害植物新品种权纠纷案\n（最高人民法院审判委员会讨论通过2018年12月19日发布）'};
const titleBody=vm.runInContext('caseBodyContent(wrappedUnit,wrappedCase)',ctx);
assert.equal(titleBody,'（最高人民法院审判委员会讨论通过2018年12月19日发布）');
assert(vm.runInContext("caseBodyContent({kind:'preamble',ordinal:1,content:'指导案例100号\\n需要保留的前言正文。'},wrappedCase)",ctx).includes('需要保留的前言正文'));
assert.equal(vm.runInContext("caseBodyContent({kind:'preamble',ordinal:3,content:'指导案例100号正文引用'},wrappedCase)",ctx),'指导案例100号正文引用');
if(process.env.LAW_CASE_100_FIXTURE){
  ctx.realCase100=JSON.parse(fs.readFileSync(process.env.LAW_CASE_100_FIXTURE,'utf8'));
  const actual=vm.runInContext('caseBodyContent(realCase100.units[0],realCase100)',ctx);
  assert(!actual.includes('指导案例100号')&&!actual.includes('山东登海先锋'));
  assert(actual.includes('2018年12月19日发布'));
}
console.log('Passed: page jump input, invalid page rejection, aligned reader pages, numeric-case view and deduplicated case titles.');

ctx.brokenHeadingUnit={id:'split-case-unit',ordinal:7,kind:'preamble',label:'相关法条',content:'《某法》第四十二条\n基\n本案\n情\n原告请求撤销行政处罚。\n相\n关法条\n引用原文。'};
const fixedHeadings=vm.runInContext("proseContent(brokenHeadingUnit,{category:'指导案例'},[])",ctx);
assert(fixedHeadings.includes('class="case-inline-heading" id="split-case-unit-section-基本案情-1">基本案情</h2>'));
assert(fixedHeadings.includes('>相关法条</h2>'));
assert(!fixedHeadings.includes('>基</p>')&&!fixedHeadings.includes('>本案</p>'));
assert(fixedHeadings.includes('原告请求撤销行政处罚。')&&fixedHeadings.includes('《某法》第四十二条'));
ctx.inlineKeywordsFixture={...ctx.caseReaderFixture,case_info:{inline_keyword_units:[{id:'intro-inline',ordinal:1,kind:'preamble',label:'案例正文',content:'示例案\n关键词行政诉讼 听证程序',keyword_content:'行政诉讼 听证程序',remaining_content:'示例案'}]},title:'检例第1号：示例案',units:[{id:'intro-inline',ordinal:1,kind:'preamble',label:'案例正文',content:'示例案\n关键词行政诉讼 听证程序'},ctx.brokenHeadingUnit]};
vm.runInContext('globalThis.beforeSplitLaw=state.law;state.law=inlineKeywordsFixture;renderUnits();state.law=beforeSplitLaw;',ctx);
assert(element('reader-keywords').innerHTML.includes('case-keyword-label">关键词：</span><span class="case-keyword-values">行政诉讼 听证程序'));
assert(!element('reader-content').innerHTML.includes('关键词行政诉讼'));
assert(element('reader-content').innerHTML.includes('原告请求撤销行政处罚。'));
if(process.env.LAW_SPLIT_HEADING_FIXTURES){
  const cases=JSON.parse(fs.readFileSync(process.env.LAW_SPLIT_HEADING_FIXTURES,'utf8'));
  for(const law of cases){
    ctx.realSplitCase=law;
    vm.runInContext('globalThis.savedSplitLaw=state.law;state.law=realSplitCase;renderUnits();state.law=savedSplitLaw;',ctx);
    assert(element('reader-keywords').innerHTML.includes('关键词：</span>'));
    assert(!element('reader-content').innerHTML.includes('关键词民事'));
    for(const section of law.case_info.inline_sections||[]){
      assert(element('reader-content').innerHTML.includes(`id="${section.anchor_id}"`));
      assert(vm.runInContext('readerOutline(realSplitCase)',ctx).includes(`data-id="${section.anchor_id}"`));
    }
  }
}
console.log('Passed: split case headings, original body preservation, inline keyword colon and section anchors.');

// A law with numbered articles can still begin with a wrapped duplicate title.
ctx.readerLayoutLaw={version_id:'layout-law',category:'地方法规',title:'三江侗族自治县实施《中华人民共和国森林法》的补充规定',article_count:7,offset:0,unit_count:8,has_more:false,units:[{id:'layout-intro',kind:'preamble',ordinal:1,content:'三江侗族自治县实施《中华人民共和国\n森林法》的补充规定\n（2006年1月10日三江侗族自治县第十三届人民代表大会第五次会议通过\n2006年9月29日广西壮族自治区第十届人民代表大会常务委员会第二十二次会议批准)'},{id:'layout-article',kind:'article',ordinal:2,content:'第一条 根据《中华人民共和国森林法》制定本补充规定。'}]};
const introBefore=ctx.readerLayoutLaw.units[0].content;
vm.runInContext('state.law=readerLayoutLaw;renderUnits();',ctx);
assert(!element('reader-content').innerHTML.includes('三江侗族自治县实施'));
assert(element('reader-content').innerHTML.includes('2006年1月10日')&&element('reader-content').innerHTML.includes('2006年9月29日'));
assert(element('reader-content').innerHTML.includes('prose-metadata')&&element('reader-content').innerHTML.includes('document-frontmatter'));
assert(element('reader-content').innerHTML.includes('第一条 根据《中华人民共和国森林法》制定本补充规定。'));
assert.equal(ctx.readerLayoutLaw.units[0].content,introBefore);
assert.equal(vm.runInContext("documentBodyContent({...readerLayoutLaw.units[0],ordinal:3},readerLayoutLaw)",ctx),introBefore);
assert.equal(vm.runInContext("documentBodyContent({kind:'preamble',ordinal:1,content:'三江侗族自治县实施其他制度。'},readerLayoutLaw)",ctx),'三江侗族自治县实施其他制度。');
const noteRender=vm.runInContext('proseContent({...readerLayoutLaw.units[0],content:documentBodyContent(readerLayoutLaw.units[0],readerLayoutLaw)},readerLayoutLaw,[])',ctx);
assert.equal(noteRender.replace(/<[^>]*>/g,'').replace(/\s/g,''),introBefore.split('\n').slice(2).join('').replace(/\s/g,''));
if(process.env.LAW_READER_LAYOUT_FIXTURE){
  ctx.realLayoutLaw=JSON.parse(fs.readFileSync(process.env.LAW_READER_LAYOUT_FIXTURE,'utf8'));
  const raw=JSON.stringify(ctx.realLayoutLaw);
  vm.runInContext('state.law=realLayoutLaw;renderUnits();',ctx);
  assert(!element('reader-content').innerHTML.includes('三江侗族自治县实施'));
  assert(element('reader-content').innerHTML.includes('2006年9月29日')&&element('reader-content').innerHTML.includes('第一条'));
  assert(element('reader-page-controls').hidden&&element('reader-bottom-controls').hidden);
  assert.equal(JSON.stringify(ctx.realLayoutLaw),raw);
}
console.log('Passed: numbered-law header deduplication, joined publication history, body preservation and single-page reader layout.');

if(process.env.LAW_READER_TOC_FIXTURE){
  ctx.realTocLaw=JSON.parse(fs.readFileSync(process.env.LAW_READER_TOC_FIXTURE,'utf8'));
  const snapshot=JSON.stringify(ctx.realTocLaw),info=ctx.realTocLaw.reader_info;
  assert(info&&info.outline.length===5);
  vm.runInContext('state.matches=null;state.terms=[];state.law=realTocLaw;renderUnits();',ctx);
  const body=element('reader-content').innerHTML;
  assert.equal((body.match(/class="unit heading /g)||[]).length,5);
  assert.equal((body.match(/class="unit article /g)||[]).length,36);
  assert(!body.includes('目  录'));
  for(const section of info.sections)assert(body.includes(`id="${section.anchor_id}"`));
  const outline=vm.runInContext('readerOutline(realTocLaw)',ctx);
  assert.equal((outline.match(/<button /g)||[]).length,5);
  for(const [old,target] of Object.entries(info.redirects))assert.equal(vm.runInContext(`readerTarget(realTocLaw,${JSON.stringify(old)})`,ctx),target);
  assert.equal(JSON.stringify(ctx.realTocLaw),snapshot);
  vm.runInContext(`
  globalThis.tocMoveBefore=moveReader;globalThis.tocLawBefore=state.law;
  moveReader=(offset,target)=>{globalThis.tocMove={offset,target};};
  state.law={...realTocLaw,units:[]};
  locateUnit(realTocLaw.reader_info.outline[0].unit_id);
  state.law=tocLawBefore;moveReader=tocMoveBefore;
  `,ctx);
  assert.equal(ctx.tocMove.offset,0);
  assert.equal(ctx.tocMove.target,info.outline[0].unit_id);
  console.log('Passed: real Qitaihe contents omitted, five working chapter targets, all 36 articles retained and original links redirected.');
}

// 2.0.3 compliance UI checks (non-blocking notices and desensitization labels).
{
  const complianceHtml=fs.readFileSync(path.join(__dirname,'../web/index.html'),'utf8');
  assert(complianceHtml.includes('非官方法律法规检索工具｜本地离线数据｜法律适用请以官方现行有效文本为准。'));
  assert(complianceHtml.includes('id="about-open"')&&complianceHtml.includes('/api/legal?id=terms')&&complianceHtml.includes('/api/legal?id=privacy')&&complianceHtml.includes('/api/legal?id=third_party'));
  assert(complianceHtml.includes('https://github.com/2361025371-wq/law-library'));
  const desensitizedCard=vm.runInContext("card({version_id:'case-d',title:'指导案例示例',category:'指导案例',subtype:'最高人民法院',category:'指导案例',desensitized:true,version_date:'',snippet:''})",ctx);
  assert(desensitizedCard.includes('已脱敏'));
  const plainCard=vm.runInContext("card({version_id:'law-d',title:'示例法律',category:'法律',desensitized:false,version_date:'2020-01-01',status:'现行有效',snippet:''})",ctx);
  assert(!plainCard.includes('已脱敏'));
  assert(vm.runInContext("desensitizedNotice({desensitized:true})",ctx).includes('并非未经修改的官方原文'));
  assert.equal(vm.runInContext("desensitizedNotice({desensitized:false})",ctx),'');
  assert.equal(vm.runInContext("desensitizedNotice({})",ctx),'');
  console.log('Passed: compliance footer, desensitization badges and notices, no false label on unmodified laws.');
}
