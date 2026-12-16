const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const {webcrypto} = require('node:crypto');
const {TaskInbox} = require('../static/task-inbox.js');
const scope = {window:{addEventListener(){}},I18N:{zh:{},en:{}},ComicStudioApp:class {},structuredClone,crypto:webcrypto,setTimeout,clearTimeout,AbortController,document:{},localStorage:{},confirm:()=>true};
vm.createContext(scope);
vm.runInContext(fs.readFileSync('static/app.js','utf8') + '\nthis.__BaseComicApp = ComicStudioApp;',scope);
vm.runInContext(fs.readFileSync('static/series.js','utf8'),scope);
const methods = scope.window.SeriesStudioApp.prototype;
const baseMethods = scope.__BaseComicApp.prototype;
const deferred = () => {let resolve,reject;const promise=new Promise((r,j)=>{resolve=r;reject=j;});return {promise,resolve,reject};};
function fixture() {
  const app=Object.create(methods);
  const episode={id:'current',title:'第二集',idea:'图书馆见面',renders:[],script:null};
  Object.assign(app,{project:{id:'work',name:'校园',episodes:[episode],style:'manga_bw',layout:'vertical'},activeEpisodeId:'current',isGeneratingScript:false,isGeneratingComic:false,currentScript:null,characters:[],lang:'zh',ui:{episodeTitle:{value:''}},t:key=>key,capture(){},say(){},markDirty(){},renderStoryboard(){},renderEpisodeList(){},renderVersions(){},renderPreview(){},showEditorTab(){},setBusy(kind,value){this[kind==='script'?'isGeneratingScript':'isGeneratingComic']=value;},flushSave:async()=>true});
  return app;
}
test('double click during draft save produces one script request',async()=>{
  const app=fixture(), gate=deferred(); let calls=0;
  app.flushSave=()=>gate.promise;
  app.api=async()=>{calls++;return {source:'demo',panels:[]};};
  const first=app.generateScript();const second=app.generateScript();
  gate.resolve(true);await Promise.all([first,second]);
  assert.equal(calls,1);assert.equal(app.busy(),false);
});
test('failed draft save prevents a generation request and releases controls',async()=>{
  const app=fixture();let calls=0;
  app.flushSave=async()=>false;app.api=async()=>{calls++;};
  await app.generateScript();assert.equal(calls,0);assert.equal(app.busy(),false);
});
test('double click during draft save produces one image request and one render version',async()=>{
  const app=fixture(), gate=deferred();let calls=0;
  app.currentScript={panels:[]};app.selectedModel='offline-model';app.flushSave=()=>gate.promise;
  app.api=async()=>{calls++;return {status:'demo_preview',image_url:'data:image/png;base64,AA=='};};
  const first=app.generateComic();const second=app.generateComic();gate.resolve(true);
  await Promise.all([first,second]);assert.equal(calls,1);assert.equal(app.episode().renders.length,1);assert.equal(app.busy(),false);
});
test('serialized autosave carries the new revision and edits arriving during a request',async()=>{
  const app=fixture(),gate=deferred();const snapshots=[];
  Object.assign(app,{changeCounter:1,savedCounter:0,saving:null,conflicted:false,saveTimer:null,ui:{saveState:{},seriesSelect:{options:[]}}});
  app.project.revision=1;
  app.api=async(url,options)=>{const snapshot=JSON.parse(options.body);snapshots.push(snapshot);if(snapshots.length===1)await gate.promise;return {revision:snapshot.revision+1,updated_at:'now'};};
  const saving=methods.flushSave.call(app);app.project.name='new edit';app.changeCounter=2;gate.resolve();await saving;
  assert.equal(snapshots.length,2);assert.equal(snapshots[1].revision,2);assert.equal(snapshots[1].name,'new edit');assert.equal(app.savedCounter,2);assert.equal(app.project.revision,3);
});
test('failed image generation retains prior artwork and versions',async()=>{
  const app=fixture();app.currentScript={panels:[]};app.selectedModel='offline-model';
  const old={id:'old',result:{status:'success',image_url:'previous'}};
  app.episode().renders=[old];app.currentComicResult=old.result;
  app.api=async()=>{throw new Error('offline failure');};
  await app.generateComic();
  assert.equal(app.episode().renders.length,1);assert.equal(app.currentComicResult.image_url,'previous');assert.equal(app.busy(),false);
});
test('storyboards label panels neutrally without forcing setup/twist/punchline',()=>{
  const app=fixture();app.lang='zh';
  assert.equal(app.getKanjiPhase(4,'Punchline'),'第 4 格');
  app.lang='en';
  assert.equal(app.getKanjiPhase(3,'Twist'),'Panel 3');
});
test('new pages default to eight panels while imported older pages can keep four',()=>{
  const app=fixture();assert.equal(app.blankEpisode(2).panel_count,8);
  assert.equal(app.blankEpisode(2).sound_effect_mode,'auto');
  app.episode().panel_count=4;assert.equal(app.episode().panel_count,4);
});
function reorderFixture() {
 const app=fixture();
 app.project.episodes=[{id:'first',title:'原第一集',renders:[]},app.episode(),{id:'last',title:'原末集',renders:[]}];
 app.ui.moveEpisodeUpBtn={};app.ui.moveEpisodeDownBtn={};
 app.t=key=>scope.I18N.zh[key] || key;
 return app;
}
test('moving episodes in either direction preserves selected content, IDs and authored titles',async()=>{
 const app=reorderFixture();
 const current=app.episode();current.script={panels:[{scene_description:'手改分镜'}]};
 current.renders=[{id:'art',result:{image_url:'kept'}}];current.chapter_id='chapter';
 app.currentScript=current.script;const before=JSON.stringify(current);
 let savedOrder;
 app.flushSave=async()=>{savedOrder=app.project.episodes.map(e=>e.id);return true;};
 await app.moveEpisode(-1);
 assert.deepEqual(savedOrder,['current','first','last']);
 assert.equal(app.activeEpisodeId,'current');assert.equal(app.episode(),current);
 assert.equal(JSON.stringify(current),before);assert.equal(app.currentScript,current.script);
 assert.equal(app.ui.moveEpisodeUpBtn.disabled,true);assert.equal(app.ui.moveEpisodeDownBtn.disabled,false);
 await app.moveEpisode(1);await app.moveEpisode(1);
 assert.deepEqual(savedOrder,['first','last','current']);
 assert.equal(JSON.stringify(current),before);
 assert.equal(app.ui.moveEpisodeDownBtn.disabled,true);assert.equal(app.ui.moveEpisodeUpBtn.disabled,false);
});
test('invalid, boundary, busy, conflicted and concurrent-delete moves leave episode order untouched',async()=>{
 for(const scenario of ['first','last','single','busy','conflict','delete','missing','invalid']) {
  const app=reorderFixture();let saves=0;
  let direction=-1;
  if(scenario==='first')app.activeEpisodeId='first';
  if(scenario==='last'){app.activeEpisodeId='last';direction=1;}
  if(scenario==='single')app.project.episodes=[app.episode()];
  if(scenario==='busy')app.isGeneratingComic=true;
  if(scenario==='conflict')app.conflicted=true;
  if(scenario==='delete')app.episodeMutationPending=true;
  if(scenario==='missing')app.activeEpisodeId='missing';
  if(scenario==='invalid')direction=2;
  app.flushSave=async()=>{saves++;return true;};
  const before=JSON.stringify(app.project.episodes);
  app.renderEpisodeOrderControls();await app.moveEpisode(direction);
  assert.equal(JSON.stringify(app.project.episodes),before,scenario);assert.equal(saves,0,scenario);
 }
});
test('double-click during reorder save moves only once and failed save retains recoverable new order',async()=>{
 const app=reorderFixture(),gate=deferred();
 let saves=0;app.flushSave=()=>{saves++;return gate.promise;};
 const moving=app.moveEpisode(-1);
 app.renderEpisodeOrderControls();
 assert.equal(app.ui.moveEpisodeUpBtn.disabled,true);assert.equal(app.ui.moveEpisodeDownBtn.disabled,true);
 await app.moveEpisode(1);
 assert.equal(saves,1);assert.deepEqual(app.project.episodes.map(e=>e.id),['current','first','last']);
 gate.resolve(false);await moving;
 assert.equal(app.episodeReorderPending,false);
 assert.equal(app.ui.moveEpisodeDownBtn.disabled,false);
 assert.deepEqual(app.project.episodes.map(e=>e.id),['current','first','last']);
});
test('script and image payloads exclude series_context and multi-page visual anchors',async()=>{
  const app=fixture();app.episode().panel_count=12;app.selectedTextModel='custom-text';app.selectedModel='custom-image';
  let scriptPayload, panelPayloads=[], composePayload;
  app.api=async(url,options)=>{
    const body=JSON.parse(options.body);
    if(url.includes('/script/')){scriptPayload=body;return {source:'live',title:'T',character_descriptions_en:{},panels:[]};}
    if(url==='/api/comic/panel'){panelPayloads.push(body);return {status:'demo_preview',panel_number:body.panel.panel_number,image_url:'data:image/png;base64,AA==',panel_meta:body.panel,reference_manifest:[]};}
    if(url==='/api/comic/compose'){composePayload=body;return {status:'demo_preview',image_url:'x',panel_artworks:body.panel_artworks};}
    return {status:'demo_preview',image_url:'x'};
  };
  await app.generateScript();
  assert.equal(scriptPayload.panel_count,12);
  assert.equal(scriptPayload.model,'custom-text');
  assert.equal(scriptPayload.series_context,undefined);

  // Storyboard generation for one episode must never overwrite shared cast descriptions
  app.characters=[{id:'w',name:'王鹏',role_description:'短黑发露额头',role_description_en:''}];
  app.currentScript=null;
  app.api=async()=>({source:'live',title:'少年篇',character_descriptions_en:{w:'Teenage boy in school uniform'},panels:[]});
  await app.generateScript();
  assert.equal(app.characters[0].role_description_en,'');

  app.currentScript={panels:Array.from({length:8},(_,i)=>({panel_number:i+1,scene_description:`格${i+1}`,bubbles:[]}))};
  app.episode().sound_effect_mode='none';
  panelPayloads=[];composePayload=null;
  app.api=async(url,options)=>{
    const body=JSON.parse(options.body);
    if(url==='/api/comic/panel'){panelPayloads.push(body);return {status:'demo_preview',panel_number:body.panel.panel_number,image_url:`art_${body.panel.panel_number}`,panel_meta:body.panel,reference_manifest:[]};}
    composePayload=body;return {status:'demo_preview',image_url:'composed_x',panel_artworks:body.panel_artworks};
  };
  await app.generateComic();
  assert.equal(panelPayloads.length,8);
  for (const payload of panelPayloads) assert.deepEqual(payload.page_panels, panelPayloads[0].page_panels);
  assert.equal(panelPayloads[0].page_panels.length,8);
  assert.equal(panelPayloads[0].model,'custom-image');
  assert.equal(panelPayloads[0].text_model,'custom-text');
  assert.equal(panelPayloads[0].series_context,undefined);
  assert.equal(composePayload.sound_effect_mode,'none');
  assert.equal(composePayload.panel_artworks.length,8);
});
test('editing Chinese panel or character descriptions clears cached English translation',()=>{
  const app=Object.create(baseMethods);
  app.characters=[{id:'w',name:'王鹏',role_description:'旧描述',role_description_en:'Old English'}];
  app.currentScript={panels:[{panel_number:1,shot_type:'中景',shot_type_en:'Medium Shot',scene_description:'旧画面',scene_description_en:'Old scene'}]};
  app.updateCharField(0,'role_description','新描述');
  assert.equal(app.characters[0].role_description_en,'');
  app.updatePanelDesc(0,'新画面');
  assert.equal(app.currentScript.panels[0].scene_description_en,'');
  app.updatePanelShot(0,'特写');
  assert.equal(app.currentScript.panels[0].shot_type_en,'');
});
test('layout ratio follows count and layout without changing model or resolution',()=>{
  const app=fixture();assert.equal(app.imageAspectRatio(4,'grid'),'1:1');assert.equal(app.imageAspectRatio(6,'grid'),'3:4');assert.equal(app.imageAspectRatio(12,'grid'),'3:4');
});
test('generation remains running until the result save completes; duplicate clicks create one task',async()=>{
  const app=fixture(),gate=deferred();let saves=0;
  app.tasks=new TaskInbox();
  app.flushSave=()=>++saves===1 ? Promise.resolve(true) : gate.promise;
  app.api=async()=>({source:'live',title:'新分镜',panels:[]});
  const first=app.generateScript();await app.generateScript();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(app.tasks.items.length,1);assert.equal(app.tasks.items[0].phase,'saving');
  assert.equal(app.tasks.items[0].status,'running');
  gate.resolve(true);await first;
  assert.equal(app.tasks.items[0].status,'success');assert.equal(app.tasks.items[0].episodeId,'current');
});
test('a generated image with a failed final save is an unsaved result, never a success',async()=>{
  const app=fixture();app.tasks=new TaskInbox();app.currentScript={panels:[]};app.selectedModel='test-model';let saves=0;
  app.flushSave=async()=>++saves===1;
  app.api=async()=>({status:'success',image_url:'new-result'});
  await app.generateComic();
  assert.equal(app.tasks.items[0].status,'error');assert.equal(app.tasks.items[0].phase,'result_unsaved');
  assert.equal(app.currentComicResult.image_url,'new-result');assert.equal(app.busy(),false);
});
test('model failure reports status without retaining raw errors or credentials in the inbox',async()=>{
  const app=fixture();app.tasks=new TaskInbox();
  app.api=async()=>{const e=new Error('private error payload');e.status=403;throw e;};
  await app.generateScript();
  assert.equal(app.tasks.items[0].phase,'model_error');assert.equal(app.tasks.items[0].code,403);
  assert.ok(!JSON.stringify(app.tasks.items).includes('private error payload'));
});
function navigableFixture(){
 const app=fixture();app.tasks=new TaskInbox();app.selectedModel='test-model';
 const first=app.episode(),other={id:'other',title:'Another page',idea:'Another idea',script:{panels:[]},renders:[]};
 first.script={panels:[]};app.currentScript=first.script;app.project.episodes.push(other);
 app.renderEpisode=function(){this.currentScript=this.episode().script;this.currentComicResult=this.episode().renders.at(-1)?.result||null;};
 return {app,first,other};
}
test('switching pages during an image task keeps results isolated and allows starting another image concurrently',async()=>{
 const {app,first,other}=navigableFixture(),gate1=deferred(),gate2=deferred();let calls=0;
 app.api=async()=>{calls++;return calls===1?gate1.promise:gate2.promise;};
 const pending1=app.generateComic();await new Promise(resolve=>setImmediate(resolve));
 app.switchEpisode('other');assert.equal(app.activeEpisodeId,'other');assert.equal(app.pageBusy(),false);
 other.idea='Edited while waiting';app.currentScript={panels:[]};const editing=app.currentScript;
 const pending2=app.generateComic();await new Promise(resolve=>setImmediate(resolve));assert.equal(calls,2);
 gate1.resolve({status:'success',image_url:'new-source-art'});await pending1;
 assert.equal(first.renders.length,1);assert.equal(first.renders[0].result.image_url,'new-source-art');
 assert.equal(other.renders.length,0);assert.equal(other.idea,'Edited while waiting');assert.equal(app.currentScript,editing);assert.equal(app.activeEpisodeId,'other');assert.equal(app.currentComicResult,null);
 gate2.resolve({status:'success',image_url:'other-art'});await pending2;
 assert.equal(other.renders.length,1);assert.equal(other.renders[0].result.image_url,'other-art');assert.equal(app.currentComicResult.image_url,'other-art');assert.equal(app.busy(),false);
});
test('can start a second image request on the same episode while waiting on the first',async()=>{
 const {app,first}=navigableFixture(),gate1=deferred(),gate2=deferred();let calls=0;
 app.api=async()=>{calls++;return calls===1?gate1.promise:gate2.promise;};
 const firstReq=app.generateComic();await new Promise(resolve=>setImmediate(resolve));
 const secondReq=app.generateComic();await new Promise(resolve=>setImmediate(resolve));
 assert.equal(calls,2);assert.equal(app.episodeTasks('current','comic').length,2);
 gate1.resolve({status:'success',image_url:'v1'});gate2.resolve({status:'success',image_url:'v2'});
 await Promise.all([firstReq,secondReq]);
 assert.equal(first.renders.length,2);assert.equal(app.busy(),false);
});
test('switching before draft save finishes retains the original request snapshot and source script',async()=>{
 const {app,first,other}=navigableFixture(),save=deferred(),response=deferred();first.script=null;app.currentScript=null;let saves=0,payload;
 app.flushSave=async()=>++saves===1?save.promise:true;app.api=async(url,options)=>{payload=JSON.parse(options.body);return response.promise;};
 const pending=app.generateScript();app.switchEpisode('other');other.idea='A different story';save.resolve(true);await new Promise(resolve=>setImmediate(resolve));
 assert.equal(payload.prompt,'图书馆见面');assert.equal(app.activeEpisodeId,'other');const old=app.currentScript;
 response.resolve({source:'live',title:'Source title',panels:[]});await pending;
 assert.equal(first.title,'Source title');assert.equal(first.script.title,'Source title');assert.equal(other.title,'Another page');assert.equal(app.currentScript,old);assert.equal(app.tasks.items[0].episodeId,'current');
});
test('returning to a running source page locks only its editor and a late error cannot overwrite another page notice',async()=>{
 const {app}=navigableFixture(),gate=deferred(),notices=[];app.say=message=>notices.push(message);app.api=()=>gate.promise;
 const pending=app.generateComic();await new Promise(resolve=>setImmediate(resolve));app.switchEpisode('other');app.switchEpisode('current');assert.equal(app.pageBusy(),true);app.switchEpisode('other');notices.length=0;
 gate.reject(Error('source failed'));await pending;assert.equal(notices.length,0);assert.equal(app.tasks.items[0].status,'error');assert.equal(app.busy(),false);
});
test('deleteSeries removes current work, clears active key, and creates a fresh work when empty',async()=>{
 const app=fixture();const calls=[];let created=0;
 scope.localStorage={_d:{koma_active_series:'work'},getItem(k){return this._d[k]||null;},removeItem(k){delete this._d[k];}};
 app.library=[{id:'work',name:'校园'}];app.changeCounter=2;app.savedCounter=0;
 app.refreshLibrary=async()=>{app.library=[];};
 app.newSeries=async()=>{created++;};
 app.api=async(url,opt)=>{calls.push({url,method:opt.method});return {deleted:true};};
 await app.deleteSeries();
 assert.deepEqual(calls,[{url:'/api/series/work',method:'DELETE'}]);
 assert.equal(scope.localStorage.getItem('koma_active_series'),null);
 assert.equal(created,1);
});
test('generateTurnaround sends source portrait and style, supports reroll from source, and applies to character library',async()=>{
 const app=fixture();let calls=0,dirty=0,rendered=0,castRendered=0,invalidated=0;
 app.characters=[{id:'c1',name:'王鹏',role_description:'短发',role_description_en:'',image_base64:'data:image/png;base64,SRC',face_image_base64:'old-face'}];
 app.el={styleSelect:{value:'realistic_bw',selectedOptions:[{textContent:'黑白写实'}]}};
 app.selectedModel='gemini-3-pro-image';
 app.renderCharacters=()=>{rendered++;};
 app.renderPageCast=()=>{castRendered++;};
 app.invalidateScriptEnglish=()=>{invalidated++;};
 app.markDirty=()=>{dirty++;};
 const payloads=[];
 app.api=async(url,opt)=>{
  calls++;
  payloads.push({url,body:JSON.parse(opt.body)});
  return {status:'success',image_url:`data:image/png;base64,3VIEW_${calls}`};
 };
 await app.generateTurnaround(0);
 assert.equal(calls,0);
 await app.runTurnaround();
 assert.equal(payloads[0].url,'/api/character/turnaround');
 assert.equal(payloads[0].body.image_base64,'data:image/png;base64,SRC');
 assert.equal(payloads[0].body.style,'realistic_bw');
 assert.equal(app.characters[0].image_base64,'data:image/png;base64,SRC');
 await app.runTurnaround();
 assert.equal(payloads[1].body.image_base64,'data:image/png;base64,SRC');
 app.applyTurnaround();
 assert.equal(app.characters[0].image_base64,'data:image/png;base64,3VIEW_2');
 assert.equal(app.characters[0].face_image_base64,null);
 assert.equal(rendered,1);assert.equal(castRendered,1);assert.equal(invalidated,1);assert.equal(dirty,1);
});
test('saveTurnaroundAsCharacter supports age stages and preserves original adult character',async()=>{
 const app=fixture();let calls=0;
 app.characters=[{id:'adult',name:'成年王鹏',role_description:'短发',role_description_en:'',image_base64:'data:image/png;base64,ADULT'}];
 app.el={styleSelect:{value:'realistic_bw',selectedOptions:[{textContent:'黑白写实'}]}};
 app.renderCharacters=()=>{};app.renderPageCast=()=>{};
 assert.equal(app.defaultTurnaroundRoleName('成年王鹏','teen'),'少年王鹏');
 assert.equal(app.defaultTurnaroundRoleName('成年王鹏','young_adult'),'青年王鹏');
 let payload;
 app.api=async(url,opt)=>{calls++;payload=JSON.parse(opt.body);return {status:'success',image_url:`data:image/png;base64,TEEN_${calls}`};};
 await app.generateTurnaround(0);
 assert.equal(calls,0);
 app.turnaroundState.ageStage='teen';
 app.turnaroundState.customNotes='穿校服';
 await app.runTurnaround();
 assert.equal(payload.age_stage,'teen');
 assert.equal(payload.custom_notes,'穿校服');
 assert.equal(payload.image_base64,'data:image/png;base64,ADULT');
 app.saveTurnaroundAsCharacter();
 assert.equal(app.characters.length,2);
 assert.equal(app.characters[0].name,'成年王鹏');
 assert.equal(app.characters[0].image_base64,'data:image/png;base64,ADULT');
 assert.equal(app.characters[1].name,'少年王鹏');
 assert.equal(app.characters[1].image_base64,'data:image/png;base64,TEEN_1');
});
test('rerollPanel regenerates only the chosen panel and reletterComic updates balloons without AI panel calls',async()=>{
 const app=fixture();app.selectedModel='gemini-3-pro-image';
 app.currentScript={panels:[{panel_number:1,scene_description:'A',bubbles:[]},{panel_number:2,scene_description:'B',bubbles:[{speaker:'王鹏',kind:'speech',text:'旧台词'}]}]};
 app.episode().script=app.currentScript;
 app.currentComicResult={status:'success',image_url:'old_page',panel_artworks:['art1_old','art2_old'],reference_manifest:[]};
 app.episode().renders=[{id:'v1',model:'gemini-3-pro-image',platform:'gemini_api',result:app.currentComicResult}];
 app.episode().selected_render_id='v1';
 const calls=[];
 app.api=async(url,opt)=>{
  const b=JSON.parse(opt.body);calls.push(url);
  if(url==='/api/comic/panel'){
   assert.equal(b.page_panels.length,2);
   assert.equal(b.page_panels[0].scene_description,'A');
   return {status:'success',panel_number:2,image_url:'art2_new',panel_meta:b.panel,reference_manifest:[]};
  }
  return {status:'success',image_url:`composed_${b.panel_artworks.join('_')}`,panel_artworks:b.panel_artworks};
 };
 await app.rerollPanel(1);
 assert.deepEqual(calls,['/api/comic/panel','/api/comic/compose']);
 assert.equal(app.episode().renders.length,2);
 assert.deepEqual(app.currentComicResult.panel_artworks,['art1_old','art2_new']);
 assert.equal(app.currentComicResult.image_url,'composed_art1_old_art2_new');

 calls.length=0;
 app.currentScript.panels[1].bubbles[0].text='新台词';
 await app.reletterComic();
 assert.deepEqual(calls,['/api/comic/compose']);
 assert.equal(app.episode().renders.length,2);
 assert.equal(app.episode().renders.some(v=>v.id==='v1'),false);
});
test('live panel generation updates progressive preview state and task inbox after each panel and clears cleanly when done',async()=>{
 const app=fixture(),gate1=deferred(),gate2=deferred();
 const panelOrder=[];
 app.tasks=new TaskInbox();app.selectedModel='test-model';app.panelPaceMs=0;app.retryDelays=[0,0];
 app.currentScript={panels:[{panel_number:1,scene_description:'A',bubbles:[]},{panel_number:2,scene_description:'B',bubbles:[]}]};
 app.episode().script=app.currentScript;
 let previewCalls=0;app.renderPreview=()=>{previewCalls++;};
 app.api=async(url,opt)=>{
  const b=JSON.parse(opt.body);
  if(url==='/api/comic/panel'){
   panelOrder.push(b.panel.panel_number);
   return b.panel.panel_number===1?gate1.promise:gate2.promise;
  }
  return {status:'success',image_url:'final_page',panel_artworks:b.panel_artworks};
 };
 const run=app.generateComic();
 await new Promise(r=>setImmediate(r));
 assert.deepEqual(panelOrder,[1]);
 assert.equal(app.liveProgressMap().get('current').done,0);
 assert.ok(previewCalls>=1);
 gate1.resolve({status:'success',panel_number:1,image_url:'art_1',panel_meta:app.currentScript.panels[0],reference_manifest:[]});
 await new Promise(r=>setImmediate(r));
 assert.deepEqual(panelOrder,[1,2]);
 assert.equal(app.liveProgressMap().get('current').done,1);
 assert.equal(app.liveProgressMap().get('current').artworks[0],'art_1');
 assert.deepEqual(app.tasks.items[0].progress,{done:1,total:2});
 gate2.resolve({status:'success',panel_number:2,image_url:'art_2',panel_meta:app.currentScript.panels[1],reference_manifest:[]});
 await run;
 assert.equal(app.liveProgressMap().has('current'),false);
 assert.equal(app.tasks.items[0].status,'success');
});
test('auto-retries 429 rate limits and preserves completed panels for retryFailedPanels',async()=>{
 const app=fixture();
 app.tasks=new TaskInbox();app.selectedModel='test-model';app.panelPaceMs=0;app.retryDelays=[0,0];
 app.currentScript={panels:[{panel_number:1,scene_description:'A',bubbles:[]},{panel_number:2,scene_description:'B',bubbles:[]}]};
 app.episode().script=app.currentScript;
 const panelCalls=[], wardrobeSnapshots=[];let panel1Attempts=0;let failPanel2=true;
 app.api=async(url,opt)=>{
  const b=JSON.parse(opt.body);
  if(url==='/api/comic/panel'){
   const num=b.panel.panel_number;
   panelCalls.push(num);
   wardrobeSnapshots.push(JSON.stringify(b.page_panels));
   if(num===1){
    panel1Attempts++;
    if(panel1Attempts===1){const err=new Error('429 RESOURCE_EXHAUSTED');err.status=429;throw err;}
    return {status:'success',panel_number:1,image_url:'art_1',panel_meta:{...b.panel,scene_description_en:'A_EN'},reference_manifest:[]};
   }
   if(failPanel2){const err=new Error('429 RESOURCE_EXHAUSTED');err.status=429;throw err;}
   return {status:'success',panel_number:2,image_url:'art_2',panel_meta:{...b.panel,scene_description_en:'B_EN'},reference_manifest:[]};
  }
  return {status:'success',image_url:'final_page',panel_artworks:b.panel_artworks};
 };
 await app.generateComic();
 assert.deepEqual(panelCalls,[1,1,2,2,2]);
 const live=app.liveProgressMap().get('current');
 assert.ok(live);
 assert.equal(live.done,1);
 assert.equal(live.failed,true);
 assert.equal(live.failedIndex,1);
 assert.equal(live.artworks[0],'art_1');
 assert.equal(app.currentScript.panels[0].scene_description_en,'A_EN');
 assert.equal(app.tasks.items[0].status,'error');

 panelCalls.length=0;failPanel2=false;
 await app.retryFailedPanels('current');
 assert.deepEqual(panelCalls,[2]);
 assert.equal(new Set(wardrobeSnapshots).size,1);
 assert.equal(JSON.parse(wardrobeSnapshots[0]).length,2);
 assert.equal(app.liveProgressMap().has('current'),false);
 assert.deepEqual(app.currentComicResult.panel_artworks,['art_1','art_2']);
 assert.equal(app.tasks.items[0].status,'success');
});
test('api formats validation error arrays cleanly and flushSave surfaces 422 message',async()=>{
 const app=fixture();
 const notices=[];
 app.ui={episodeTitle:{value:''},saveState:{},seriesSelect:{options:[]}};
 app.say=msg=>notices.push(msg);
 app.changeCounter=1;app.savedCounter=0;app.conflicted=false;
 const origFetch=scope.fetch;
 scope.fetch=async()=>({ok:false,status:422,json:async()=>({detail:[{msg:'Value error, Project exceeds 500 MB'}]})});
 try{
  const ok=await methods.flushSave.call(app);
  assert.equal(ok,false);
  assert.match(notices[0],/Project exceeds 500 MB/);
 }finally{
  scope.fetch=origFetch;
 }
});
test('cancelActiveTasks aborts in-flight panel generation immediately, unlocks controls, and keeps completed panels',async()=>{
 const app=fixture();
 app.tasks=new TaskInbox();app.selectedModel='test-model';app.panelPaceMs=0;app.retryDelays=[0,0];
 app.currentScript={panels:[{panel_number:1,scene_description:'A',bubbles:[]},{panel_number:2,scene_description:'B',bubbles:[]}]};
 app.episode().script=app.currentScript;
 let finishPanel2=false;
 app.api=(url,opt)=>new Promise((resolve,reject)=>{
  const b=JSON.parse(opt.body);
  if(url==='/api/comic/panel'&&b.panel.panel_number===1){
   return resolve({status:'success',panel_number:1,image_url:'art_1',panel_meta:b.panel,reference_manifest:[]});
  }
  if(url==='/api/comic/panel'&&b.panel.panel_number===2){
   if(finishPanel2)return resolve({status:'success',panel_number:2,image_url:'art_2',panel_meta:b.panel,reference_manifest:[]});
   opt.signal?.addEventListener('abort',()=>{const err=new Error('Aborted');err.name='AbortError';reject(err);},{once:true});
   return;
  }
  resolve({status:'success',image_url:'final_page',panel_artworks:b.panel_artworks});
 });
 const run=app.generateComic();
 await new Promise(r=>setImmediate(r));
 assert.equal(app.busy(),true);
 assert.equal(app.liveProgressMap().get('current').done,1);
 app.cancelActiveTasks('current');
 await run;
 assert.equal(app.busy(),false);
 const live=app.liveProgressMap().get('current');
 assert.equal(live.done,1);
 assert.equal(live.failed,true);
 assert.equal(live.aborted,true);
 assert.equal(live.artworks[0],'art_1');
 assert.equal(app.tasks.items[0].status,'warning');
 assert.equal(app.tasks.items[0].phase,'cancelled');

 finishPanel2=true;
 await app.retryFailedPanels('current');
 assert.equal(app.busy(),false);
 assert.equal(app.liveProgressMap().has('current'),false);
 assert.deepEqual(app.currentComicResult.panel_artworks,['art_1','art_2']);
});
test('rerollPanel allows concurrent rerolls across different panels and merges results without overwriting',async()=>{
 const app=fixture(),g1=deferred(),g2=deferred();
 app.tasks=new TaskInbox();app.selectedModel='test-model';app.panelPaceMs=0;app.retryDelays=[0,0];
 app.changeCounter=0;app.savedCounter=0;
 app.currentScript={panels:[{panel_number:1,scene_description:'A',bubbles:[]},{panel_number:2,scene_description:'B',bubbles:[]}]};
 app.episode().script=app.currentScript;
 app.currentComicResult={status:'success',image_url:'v1_img',panel_artworks:['art1_old','art2_old'],reference_manifest:[]};
 app.episode().renders=[{id:'v1',model:'test-model',platform:'gemini_api',result:app.currentComicResult}];
 app.episode().selected_render_id='v1';
 let flushCount=0;app.flushSave=async()=>{flushCount++;return true;};
 const panelCalls=[];
 app.api=async(url,opt)=>{
  const b=JSON.parse(opt.body);
  if(url==='/api/comic/panel'){
   panelCalls.push(b.panel.panel_number);
   return b.panel.panel_number===1?g1.promise:g2.promise;
  }
  return {status:'success',image_url:`composed_${b.panel_artworks.join('_')}`,panel_artworks:b.panel_artworks,reference_manifest:b.reference_manifest||[]};
 };
 const p1=app.rerollPanel(0);
 const dup1=app.rerollPanel(0);
 const p2=app.rerollPanel(1);
 await new Promise(r=>setImmediate(r));
 assert.deepEqual(panelCalls,[1,2]);
 assert.equal(flushCount,0);
 assert.equal(app.panelBusy('current',0),true);
 assert.equal(app.panelBusy('current',1),true);
 assert.equal(app.panelBusy('current',2),false);

 g1.resolve({status:'success',panel_number:1,image_url:'art1_new',panel_meta:app.currentScript.panels[0],reference_manifest:[]});
 await Promise.all([p1,dup1]);
 assert.deepEqual(app.currentComicResult.panel_artworks,['art1_new','art2_old']);

 g2.resolve({status:'success',panel_number:2,image_url:'art2_new',panel_meta:app.currentScript.panels[1],reference_manifest:[]});
 await p2;
 assert.deepEqual(app.currentComicResult.panel_artworks,['art1_new','art2_new']);
 assert.equal(app.currentComicResult.image_url,'composed_art1_new_art2_new');
 assert.equal(app.episode().renders.length,2);
 assert.equal(app.busy(),false);
});
test('overlapping panel rerolls serialize compose so rapid consecutive clicks never drop an earlier panel from the full page',async()=>{
 const app=fixture(),g1=deferred(),g2=deferred(),g3=deferred();
 app.tasks=new TaskInbox();app.selectedModel='test-model';app.panelPaceMs=0;app.retryDelays=[0,0];
 app.changeCounter=0;app.savedCounter=0;
 app.currentScript={panels:[
  {panel_number:1,scene_description:'A',bubbles:[]},
  {panel_number:2,scene_description:'B',bubbles:[]},
  {panel_number:3,scene_description:'C',bubbles:[]},
 ]};
 app.episode().script=app.currentScript;
 app.currentComicResult={status:'success',image_url:'v1_img',panel_artworks:['art1_old','art2_old','art3_old'],reference_manifest:[]};
 app.episode().renders=[{id:'v1',model:'test-model',platform:'gemini_api',result:app.currentComicResult}];
 app.episode().selected_render_id='v1';
 app.flushSave=async()=>true;
 const composeCalls=[];
 const composeDeferreds=[];
 app.api=async(url,opt)=>{
  const b=JSON.parse(opt.body);
  if(url==='/api/comic/panel'){
   return b.panel.panel_number===1?g1.promise:b.panel.panel_number===2?g2.promise:g3.promise;
  }
  composeCalls.push([...b.panel_artworks]);
  const d=deferred();
  composeDeferreds.push({d,b});
  return d.promise;
 };
 const p1=app.rerollPanel(0),p2=app.rerollPanel(1),p3=app.rerollPanel(2);
 await new Promise(r=>setImmediate(r));
 // Panel 1 finishes rendering and begins composing (compose[0] still pending).
 g1.resolve({status:'success',panel_number:1,image_url:'art1_new',panel_meta:app.currentScript.panels[0],reference_manifest:[]});
 await new Promise(r=>setImmediate(r));
 assert.equal(composeCalls.length,1);
 assert.deepEqual(composeCalls[0],['art1_new','art2_old','art3_old']);
 // While Panel 1's compose is still in flight, Panels 2 and 3 finish rendering!
 g2.resolve({status:'success',panel_number:2,image_url:'art2_new',panel_meta:app.currentScript.panels[1],reference_manifest:[]});
 g3.resolve({status:'success',panel_number:3,image_url:'art3_new',panel_meta:app.currentScript.panels[2],reference_manifest:[]});
 await new Promise(r=>setImmediate(r));
 // Neither Panel 2 nor Panel 3 may compose against stale v1 while Panel 1's compose is pending.
 assert.equal(composeCalls.length,1);
 composeDeferreds[0].d.resolve({status:'success',image_url:`composed_${composeDeferreds[0].b.panel_artworks.join('_')}`,panel_artworks:composeDeferreds[0].b.panel_artworks,reference_manifest:[]});
 await new Promise(r=>setImmediate(r));
 assert.equal(composeCalls.length,2);
 assert.deepEqual(composeCalls[1],['art1_new','art2_new','art3_old']);
 composeDeferreds[1].d.resolve({status:'success',image_url:`composed_${composeDeferreds[1].b.panel_artworks.join('_')}`,panel_artworks:composeDeferreds[1].b.panel_artworks,reference_manifest:[]});
 await new Promise(r=>setImmediate(r));
 assert.equal(composeCalls.length,3);
 assert.deepEqual(composeCalls[2],['art1_new','art2_new','art3_new']);
 composeDeferreds[2].d.resolve({status:'success',image_url:`composed_${composeDeferreds[2].b.panel_artworks.join('_')}`,panel_artworks:composeDeferreds[2].b.panel_artworks,reference_manifest:[]});
 await Promise.all([p1,p2,p3]);
 assert.deepEqual(app.currentComicResult.panel_artworks,['art1_new','art2_new','art3_new']);
 assert.equal(app.currentComicResult.image_url,'composed_art1_new_art2_new_art3_new');
 assert.equal(app.busy(),false);
});
test('deleteCurrentVersion, pruneEpisodeVersions, and pruneProjectVersions drop unwanted drafts safely',async()=>{
 const app=fixture();
 const ep1=app.episode();
 const ep2={id:'ep2',title:'二集',idea:'',renders:[
  {id:'b1',model:'m',result:{status:'success',image_url:'b1'}},
  {id:'b2',model:'m',result:{status:'success',image_url:'b2'}},
 ],selected_render_id:'b2',script:null};
 ep1.renders=[
  {id:'a1',model:'m',result:{status:'success',image_url:'a1'}},
  {id:'a2',model:'m',result:{status:'success',image_url:'a2'}},
  {id:'a3',model:'m',result:{status:'success',image_url:'a3'}},
 ];
 ep1.selected_render_id='a2';
 app.currentComicResult=ep1.renders[1].result;
 app.project.episodes.push(ep2);
 app.project.style_reference={episode_id:'ep1',render_id:'a3'};

 await app.deleteCurrentVersion();
 assert.deepEqual(ep1.renders.map(v=>v.id),['a1','a3']);
 assert.equal(ep1.selected_render_id,'a3');
 ep1.selected_render_id='a1';
 app.project.style_reference=null;
 await app.pruneEpisodeVersions();
 assert.deepEqual(ep1.renders.map(v=>v.id),['a1']);

 ep1.renders.push({id:'a4',model:'m',result:{status:'success',image_url:'a4'}});
 ep1.selected_render_id='a4';
 await app.pruneProjectVersions();
 assert.deepEqual(ep1.renders.map(v=>v.id),['a4']);
 assert.deepEqual(ep2.renders.map(v=>v.id),['b2']);
});
test('commitNewRender auto-prunes discarded drafts in keep_prev, replace, and keep_all modes',()=>{
 const app=fixture();
 const ep=app.episode();
 app.setAutoPruneMode('keep_prev');
 ep.renders=[
  {id:'r1',model:'m',result:{status:'success',image_url:'1'}},
  {id:'r2',model:'m',result:{status:'success',image_url:'2'}},
  {id:'r3',model:'m',result:{status:'success',image_url:'3'}},
 ];
 ep.selected_render_id='r2';
 ep.base_render_id='r1';
 app.project.style_reference={episode_id:ep.id,render_id:'r3'};

 const prunedKeepPrev=app.commitNewRender(ep,{id:'r4',model:'m',result:{status:'success',image_url:'4'}});
 assert.equal(prunedKeepPrev,1);
 assert.deepEqual(ep.renders.map(v=>v.id),['r2','r3','r4']);
 assert.equal(ep.selected_render_id,'r4');
 assert.equal(ep.base_render_id,null);

 app.setAutoPruneMode('replace');
 app.project.style_reference=null;
 const prunedReplace=app.commitNewRender(ep,{id:'r5',model:'m',result:{status:'success',image_url:'5'}});
 assert.equal(prunedReplace,3);
 assert.deepEqual(ep.renders.map(v=>v.id),['r5']);
 assert.equal(ep.selected_render_id,'r5');

 ep.renders=Array.from({length:20},(_,i)=>({id:'old'+i,model:'m',result:{status:'success',image_url:String(i)}}));
 ep.selected_render_id='old19';
 assert.equal(app.canAddRenderVersion(ep),true);
 app.setAutoPruneMode('keep_all');
 assert.equal(app.canAddRenderVersion(ep),false);
 const prunedKeepAll=app.commitNewRender(ep,{id:'r21',model:'m',result:{status:'success',image_url:'21'}});
 assert.equal(prunedKeepAll,0);
 assert.equal(ep.renders.length,21);
});

test('version picker keeps stable selection and full provenance without exposing model IDs in labels',()=>{
 const app=fixture(), previousDocument=scope.document, previousOption=scope.Option;
 scope.document={getElementById:()=>null};
 scope.Option=function(text,value){this.text=text;this.textContent=text;this.value=value;};
 try {
  const model='publishers/example/models/a-very-long-image-model-identifier';
  app.episode().renders=[
   {id:'original',model,created_at:'2026-12-14T04:20:00Z',result:{status:'success'}},
   {id:'imported',model:'Imported artwork',created_at:'2026-12-14T04:21:00Z',result:{status:'imported'}}
  ];
  app.episode().selected_render_id='original';
  app.ui.renderVersionSelect={replaceChildren(...options){this.options=options;}};
  methods.renderVersions.call(app);
  assert.equal(app.ui.renderVersionSelect.value,'original');
  assert.equal(app.ui.renderVersionSelect.options[0].value,'original');
  assert.equal(app.ui.renderVersionSelect.options[1].value,'imported');
  assert.equal(app.ui.renderVersionSelect.options.some(o=>o.text.includes(model)),false);
  assert.ok(app.ui.renderVersionSelect.title.includes(model));
  assert.match(app.ui.renderVersionSelect.options[0].text,/^V1/);
 } finally {scope.document=previousDocument;scope.Option=previousOption;}
});
test('a new work opens the writing tab while retaining its empty cast and draft',async()=>{
 const app=fixture();let requests=0;
 app.refreshLibrary=async()=>{};
 app.api=async(url,options)=>{requests++;assert.equal(url,'/api/series');return {id:'new-work',...JSON.parse(options.body)};};
 app.installProject=project=>{app.project=project;app.activeEpisodeId=project.episodes[0].id;};
 app.showEditorTab=tab=>{app.editorTab=tab;};
 await methods.newSeries.call(app);
 assert.equal(app.editorTab,'episode');
 assert.equal(app.project.characters.length,0);
 assert.equal(app.project.episodes[0].idea,'');
 assert.equal(requests,1);
});

test('an image run freezes its face references and keeps identity evidence separate from appearance evidence',async()=>{
 const app=fixture(),gate=deferred(),payloads=[];let saves=0,composed;
 app.characters=[{id:'w',name:'王鹏',image_base64:'original-sheet',face_image_base64:'approved-face'}];
 app.pageCharacters=()=>app.characters;app.panelPaceMs=0;
 app.currentScript={panels:[1,2].map(panel_number=>({panel_number,scene_description:'Scene',bubbles:[]}))};
 app.episode().script=app.currentScript;
 app.flushSave=()=>++saves===1?gate.promise:Promise.resolve(true);
 app.api=async(url,options)=>{
  const body=JSON.parse(options.body);
  if(url==='/api/comic/panel'){
   payloads.push(body);
   return {status:'success',image_url:'art',panel_meta:body.panel,reference_manifest:[
    {kind:'character',usage:'appearance',character_id:'w',image_sha256:'same-pixels'},
    {kind:'identity',usage:'primary_face',character_id:'w',image_sha256:'same-pixels'}
   ]};
  }
  composed=body;return {status:'success',image_url:'page',panel_artworks:body.panel_artworks};
 };
 const run=app.generateComic();
 app.characters[0].face_image_base64='a-later-face';app.characters[0].image_base64='a-later-sheet';
 gate.resolve(true);await run;
 assert.equal(payloads.length,2);
 for(const body of payloads){assert.equal(body.characters[0].face_image_base64,'approved-face');assert.equal(body.characters[0].image_base64,'original-sheet');}
 assert.equal(composed.reference_manifest.length,2);
});

test('saving edits and reordering keep episode and plate numbers tied to the selected page',()=>{
 const app=fixture(), previousDocument=scope.document, plate={};
 const current=app.episode();current.chapter_id='chapter';
 app.project.chapters=[{id:'chapter',title:'第三章 · 雨夜书店'}];
 app.project.episodes=[{id:'first'},current];
 app.ui={seriesName:{value:'作品'},episodeTitle:{value:'新的标题'},episodeNumber:{},panelCountSelect:{value:'8'},soundEffectMode:{value:'auto'}};
 app.el={styleSelect:{value:'manga_bw'},layoutSelect:{value:'grid'},storyIdeaInput:{value:'新的故事'}};
 scope.document={getElementById:id=>id==='plateFolio'?plate:null};
 try {
  methods.capture.call(app);
  assert.equal(current.title,'新的标题');
  assert.equal(app.ui.episodeNumber.textContent,'EP. 02 · 第三章 · 雨夜书店');
  assert.equal(plate.textContent,'PLATE 02');
  app.project.episodes.reverse();methods.capture.call(app);
  assert.equal(app.ui.episodeNumber.textContent,'EP. 01 · 第三章 · 雨夜书店');
  assert.equal(plate.textContent,'PLATE 01');
  assert.equal(app.activeEpisodeId,current.id);
 } finally {scope.document=previousDocument;}
});
