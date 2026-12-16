const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {webcrypto}=require('node:crypto');
const {TaskInbox}=require('../static/task-inbox.js');
const scope={window:{SeriesStudioApp:class {blankEpisode(number){return {title:'Page '+number,renders:[]};}}},I18N:{zh:{},en:{}},crypto:webcrypto,AbortController,Image:class{async decode(){}}};
vm.createContext(scope);vm.runInContext(fs.readFileSync('static/publishing.js','utf8'),scope);
const tools=scope.window.PublishingTools,methods=scope.window.SeriesStudioApp.prototype;
const version=(id,image,status='success')=>({id,result:{status,image_url:image,panels_meta:[]}});
const setup=()=>{
 const app=Object.create(methods),episode={id:'page',chapter_id:'chapter',title:'page',renders:[version('old','original')],selected_render_id:'old'};
 Object.assign(app,{project:{id:'work',name:'work',chapters:[{id:'chapter',title:'chapter',cover:{title:'Chapter',subtitle:'',prompt:'scene',renders:[],selected_render_id:null}}],episodes:[episode]},activeEpisodeId:'page',characters:[],tasks:new TaskInbox(),lang:'zh',pui:{coverScope:{value:'chapter'},chapterSelect:{value:'chapter'},productionStatus:{},productionDialog:{open:false}},episode:()=>episode,busy(){return !!this.running;},pageBusy(){return false;},setBusy(kind,state){this.running=state;},captureCover(){},markDirty(){},flushSave:async()=>true,loadCoverFields(){},requireImageModel:()=>true,t:key=>key,say(){},taskContext:()=>({projectId:'work',episodeId:'page'}),imageSettings:()=>({model:'test-model'}),coverCharacters:()=>[],json:(method,body)=>({method,body:JSON.stringify(body)}),renderPreview(){},renderVersions(){},renderEpisodeList(){},renderPageCast(){}});
 return app;
};
test('legacy pages are grouped by chapter and inference does not reset saved chapters',()=>{
 const project={episodes:[{title:'Generated title',idea:'序章《门开》第1/2页。'},{title:'第一章 P01',idea:'第一章《辍学》第1/8页。'},{title:'第一章 P02',idea:''},{title:'第二章 P01',idea:'第二章《雨》第1/8页。'}]};
 tools.inferChapters(project);assert.equal(project.chapters.length,3);assert.equal(project.chapters[1].title,'第一章 · 辍学');
 assert.equal(project.episodes[1].chapter_id,project.episodes[2].chapter_id);
 project.chapters[1].title='Edited chapter';tools.inferChapters(project);assert.equal(project.chapters[1].title,'Edited chapter');
});
test('book readiness excludes drafts and layout previews',()=>{
 const project={episodes:[{chapter_id:'c',renders:[version('v','image')],selected_render_id:'v'},{chapter_id:'c',renders:[]},{chapter_id:'c',renders:[version('d','demo','demo_preview')],selected_render_id:'d'}]};
 assert.equal(JSON.stringify(tools.bookStats(project,['c'])),JSON.stringify({total:3,ready:1,missing:2}));
});
test('creating a new work cannot leak the previous work chapter ID or cast selection',()=>{
 const app=setup();
 app.episode().cast_ids=['w','c'];
 const ep1=app.blankEpisode(1),ep2=app.blankEpisode(2);
 assert.equal(ep1.chapter_id,'');assert.equal(ep2.chapter_id,'chapter');
 assert.equal(JSON.stringify(ep1.cast_ids),'[]');assert.equal(JSON.stringify(ep2.cast_ids),'[]');
 assert.equal(JSON.stringify(ep1.cast_photos),'{}');assert.equal(JSON.stringify(ep2.cast_photos),'{}');
});
test('failed draft save prevents cover requests and releases controls',async()=>{
 const app=setup();let calls=0;app.flushSave=async()=>false;
 await app.runImageTask('cover',async()=>{calls++;},app.pui.productionStatus);
 assert.equal(calls,0);assert.equal(app.busy(),false);assert.equal(app.tasks.items[0].phase,'save_failed');
});
test('cover double click makes one request and saves a new version',async()=>{
 const app=setup();let resolve,calls=0;const gate=new Promise(r=>resolve=r);
 app.api=async()=>{calls++;await gate;return {status:'success',image_url:'cover'};};
 const first=app.generateCover();await app.generateCover();resolve();await first;
 assert.equal(calls,1);assert.equal(app.project.chapters[0].cover.renders.length,1);
 assert.equal(app.tasks.items[0].status,'success');assert.equal(app.busy(),false);
});
test('page reference inputs never auto-push the whole library and support per-episode photo overrides',()=>{
 const app=setup();
 app.characters=[{id:'w',name:'王鹏',image_base64:'lib-w',face_image_base64:'adult-face'},{id:'s',name:'她',image_base64:'lib-s'},{id:'c',name:'小陈',image_base64:'lib-c'}];
 app.episode().cast_ids=null;assert.equal(app.pageCharacters().length,0);
 app.episode().cast_ids=[];assert.equal(app.pageCharacters().length,0);
 app.episode().cast_ids=['w'];app.episode().idea='手机里出现她的消息，小陈只在前情中被提到。';
 assert.deepEqual(app.pageCharacters().map(c=>c.id),['w']);
 assert.equal(app.pageCharacters()[0].image_base64,'lib-w');
 assert.equal(app.pageCharacters()[0].face_image_base64,'adult-face');
 app.episode().cast_photos={w:'ep-only-w'};
 assert.equal(app.pageCharacters()[0].image_base64,'ep-only-w');
 assert.equal(app.pageCharacters()[0].face_image_base64,null);
 assert.equal(app.characters[0].face_image_base64,'adult-face');
 assert.equal(app.characters[0].image_base64,'lib-w');
 app.episode().script={panels:[{scene_description_en:'Wang Peng [Ref 2]'}]};
 app.clearEpisodePhoto('w');
 assert.equal(app.pageCharacters()[0].image_base64,'lib-w');
 assert.equal(app.episode().script.panels[0].scene_description_en,'');
});
test('reletterCover composes chapter cover without regenerating art',async()=>{
 const app=setup();
 const ch=app.project.chapters[0];
 ch.cover.renders=[{id:'cv1',model:'gemini-3-pro-image',platform:'gemini_api',result:{status:'success',image_url:'composed_v1',panel_artworks:['raw_art_1'],panels_meta:[]}}];
 ch.cover.selected_render_id='cv1';
 app.characters=[{id:'w',name:'王鹏',image_base64:'lib-w'}];
 app.pui.coverTitlePlacement={value:'overlay_bottom'};
 app.pui.coverTitle={value:'新章节标题'};
 app.pui.coverSubtitle={value:'新副标题'};
 app.pui.coverPrompt={value:'scene'};
 app.captureCover=()=>methods.captureCover.call(app);

 const calls=[];
 app.api=async(url,opt)=>{
  calls.push({url,body:JSON.parse(opt.body)});
  return {status:'success',image_url:'composed_v2',panel_artworks:['raw_art_1'],panels_meta:[]};
 };
 await app.reletterCover();
 assert.equal(calls.length,1);
 assert.equal(calls[0].url,'/api/cover/compose');
 assert.equal(calls[0].body.raw_image,'raw_art_1');
 assert.equal(calls[0].body.title,'新章节标题');
 assert.equal(calls[0].body.title_placement,'overlay_bottom');
 assert.equal(ch.cover.renders.length,2);
 assert.equal(ch.cover.selected_render_id,ch.cover.renders[1].id);
});
test('cancelCoverTask aborts cover generation immediately and unlocks controls',async()=>{
 const app=setup();
 app.api=(url,opt)=>new Promise((resolve,reject)=>{
  opt.signal?.addEventListener('abort',()=>{const err=new Error('Aborted');err.name='AbortError';reject(err);},{once:true});
 });
 const run=app.generateCover();
 await new Promise(r=>setImmediate(r));
 assert.equal(app.busy(),true);
 assert.equal(app.cancelCoverTask(),true);
 await run;
 assert.equal(app.busy(),false);
 assert.equal(app.project.chapters[0].cover.renders.length,0);
 assert.equal(app.tasks.items[0].status,'warning');
 assert.equal(app.tasks.items[0].phase,'cancelled');
});
