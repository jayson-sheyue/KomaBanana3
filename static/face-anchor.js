/* User-reviewed face crops. No model calls or inferred facial identities. */
(() => {
  const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,Number(n)||0));
  function clampRegion(region,width,height) {
    const x=Math.round(clamp(region.x,0,width)),y=Math.round(clamp(region.y,0,height));
    return {x,y,width:Math.round(clamp(region.width,0,width-x)),height:Math.round(clamp(region.height,0,height-y))};
  }
  function regionFromPoints(a,b,width,height) {
    return clampRegion({x:Math.min(a.x,b.x),y:Math.min(a.y,b.y),width:Math.abs(a.x-b.x),height:Math.abs(a.y-b.y)},width,height);
  }
  const valid=region=>region.width>=16&&region.height>=16;
  let state=null,sequence=0;
  const words={
    zh:{title:'人脸基准',help:'框住单个人物的清晰正脸，保留发际线、耳侧与下巴。三视图请选择正面一张。也可用下方坐标调整。',local:'本地裁图；生图时与定妆图一起使用。',save:'保存人脸基准',cancel:'取消',full:'使用完整参考图',small:'请框选至少 16 × 16 像素的区域。',stale:'参考图或作品已变化，请关闭后重新设置。',load:'参考图无法读取，或超过 2500 万像素。',unsaved:'保存未完成，裁图已留在当前草稿，请按页面提示处理。',x:'左边距',y:'上边距',width:'宽度',height:'高度'},
    en:{title:'Face anchor',help:'Select one clear face, including the hairline, ears and chin. For a turnaround sheet, select its front view. You can also adjust the coordinates below.',local:'Cropped locally; used alongside the full character reference.',save:'Save face anchor',cancel:'Cancel',full:'Use full reference only',small:'Select a region of at least 16 × 16 pixels.',stale:'The reference or project changed. Close and reopen this editor.',load:'The reference cannot be read or exceeds 25 megapixels.',unsaved:'Save incomplete. The crop remains in your draft; follow the workspace message.',x:'Left',y:'Top',width:'Width',height:'Height'}
  };
  function draw() {
    const s=state;if(!s)return;
    const c=s.ui.canvas,ctx=c.getContext('2d'),r=s.region,sx=c.width/s.width,sy=c.height/s.height;
    ctx.clearRect(0,0,c.width,c.height);ctx.drawImage(s.image,0,0,c.width,c.height);
    ctx.fillStyle='rgba(0,0,0,.3)';ctx.fillRect(0,0,c.width,c.height);
    if(r.width&&r.height){
      ctx.drawImage(s.image,r.x,r.y,r.width,r.height,r.x*sx,r.y*sy,r.width*sx,r.height*sy);
      ctx.strokeStyle='#fff';ctx.lineWidth=3;ctx.strokeRect(r.x*sx,r.y*sy,r.width*sx,r.height*sy);
      ctx.strokeStyle='#191919';ctx.lineWidth=1;ctx.strokeRect(r.x*sx,r.y*sy,r.width*sx,r.height*sy);
    }
    for(const key of ['x','y','width','height'])s.ui[key].value=String(r[key]);
    s.ui.save.disabled=s.saving||!valid(r);s.ui.cancel.disabled=s.saving;s.ui.full.disabled=s.saving;
  }
  function point(event) {
    const s=state,rect=s.ui.canvas.getBoundingClientRect();
    return {x:clamp((event.clientX-rect.left)*s.width/rect.width,0,s.width),y:clamp((event.clientY-rect.top)*s.height/rect.height,0,s.height)};
  }
  async function persist(face) {
    const s=state;if(!s||s.saving)return;
    const char=s.app.characters.find(c=>c.id===s.charId);
    if(s.app.busy()||s.app.project?.id!==s.projectId||char?.image_base64!==s.source){s.ui.status.textContent=s.words.stale;return;}
    s.saving=true;draw();s.ui.status.textContent='';
    try {
      char.face_image_base64=face;s.app.renderCharacters();s.app.renderPageCast?.();s.app.markDirty();
      if(!await s.app.flushSave()){s.ui.status.textContent=s.words.unsaved;return;}
      s.ui.dialog.close();
    } catch(error) {s.ui.status.textContent=error.message;}
    finally {s.saving=false;if(state===s)draw();}
  }
  async function open(app,index) {
    const char=app.characters?.[index];if(!app.project||!char?.image_base64||app.busy())return;
    const current=++sequence,projectId=app.project.id,source=char.image_base64,image=new Image();
    image.src=source;
    try {await image.decode();if(!image.naturalWidth||image.naturalWidth*image.naturalHeight>25_000_000)throw new Error();}
    catch(_){app.say(words[app.lang||'zh'].load);return;}
    if(current!==sequence||app.project?.id!==projectId||app.characters.find(c=>c.id===char.id)?.image_base64!==source||app.busy())return;
    const ids={dialog:'faceAnchorDialog',canvas:'faceAnchorCanvas',save:'faceAnchorSave',cancel:'faceAnchorCancel',full:'faceAnchorFull',status:'faceAnchorStatus',x:'faceAnchorX',y:'faceAnchorY',width:'faceAnchorWidth',height:'faceAnchorHeight'};
    const ui=Object.fromEntries(Object.entries(ids).map(([key,id])=>[key,document.getElementById(id)])),w=words[app.lang||'zh'];
    state={app,projectId,charId:char.id,source,image,width:image.naturalWidth,height:image.naturalHeight,region:{x:0,y:0,width:0,height:0},ui,words:w,saving:false,drag:null};
    document.getElementById('faceAnchorHeading').textContent=`${char.name} · ${w.title}`;
    document.getElementById('faceAnchorHelp').textContent=w.help;document.getElementById('faceAnchorLocal').textContent=w.local;
    ui.save.textContent=w.save;ui.cancel.textContent=w.cancel;ui.full.textContent=w.full;ui.status.textContent='';
    ui.canvas.setAttribute('aria-label',w.help);
    const scale=Math.min(1,1200/state.width,800/state.height);ui.canvas.width=Math.round(state.width*scale);ui.canvas.height=Math.round(state.height*scale);
    for(const key of ['x','y','width','height']){
      ui[key].setAttribute('aria-label',w[key]);
      ui[key].oninput=()=>{if(!state||state.saving)return;state.region=clampRegion(Object.fromEntries(['x','y','width','height'].map(k=>[k,ui[k].value])),state.width,state.height);draw();};
    }
    ui.canvas.onpointerdown=event=>{if(!state||state.saving||event.button!==0)return;event.preventDefault();state.drag=point(event);ui.canvas.setPointerCapture(event.pointerId);state.region=regionFromPoints(state.drag,state.drag,state.width,state.height);draw();};
    ui.canvas.onpointermove=event=>{if(!state?.drag||state.saving)return;state.region=regionFromPoints(state.drag,point(event),state.width,state.height);draw();};
    const stopDrag=()=>{if(state)state.drag=null;};ui.canvas.onpointerup=stopDrag;ui.canvas.onpointercancel=stopDrag;
    ui.save.onclick=()=>{
      const s=state;if(!s||s.saving)return;if(!valid(s.region)){ui.status.textContent=w.small;return;}
      const r=s.region,c=document.createElement('canvas'),scale=Math.min(1,1024/Math.max(r.width,r.height));
      c.width=Math.max(1,Math.round(r.width*scale));c.height=Math.max(1,Math.round(r.height*scale));
      c.getContext('2d').drawImage(s.image,r.x,r.y,r.width,r.height,0,0,c.width,c.height);persist(c.toDataURL('image/png'));
    };
    ui.full.onclick=()=>persist(null);ui.cancel.onclick=()=>ui.dialog.close();
    ui.dialog.oncancel=event=>{if(state?.saving)event.preventDefault();};ui.dialog.onclose=()=>{
      const previous=state;sequence++;state=null;
      if(previous&&previous.app.project?.id===previous.projectId)[...document.querySelectorAll('.char-slot')].find(slot=>slot.dataset.characterId===previous.charId)?.querySelector('[data-face-anchor]')?.focus();
    };
    draw();ui.dialog.showModal();
  }
  if(typeof module!=='undefined')module.exports={clampRegion,regionFromPoints,valid};
  if(typeof window!=='undefined')window.FaceAnchorUI={open};
})();
