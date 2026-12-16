/* Chapter authoring, page cast selection, covers, and offline books. */
(() => {
  const zh={production:'出版与导出',close:'关闭',chapter:'所属章节',chapter_manage:'章节管理',chapter_title:'章节标题',add_chapter:'新增章节',move_up:'章节上移',move_down:'章节下移',chapter_hint:'在“本集故事”中调整每页的所属章节；合订本按章节顺序、目录中的页面顺序排列。',book_export:'导出合订本',include_covers:'包含作品封面和章节扉页',skip_unrendered:'跳过尚未出成稿的页面',initial_reading:'默认阅读方式',paged:'翻页',scroll:'下拉',download_book:'下载离线 HTML 合订本',book_hint:'导出当前选中的成稿版本。下载后双击打开，可切换翻页/下拉、跳转章节，无需联网。',covers:'封面与章节扉页',cover_scope:'制作对象',chapter_cover:'章节扉页（按章制作）',series_cover:'作品总封面（全书主封面）',cover_chapter_target:'目标章节',cover_title_placement:'文字排版位置',cover_place_top:'画面上方融入（全出血描边标题）',cover_place_bottom:'画面下方融入（底部描边标题）',cover_place_none:'不叠加文字（纯插画封面）',cover_title:'画面标题',cover_subtitle:'副标题（选填）',cover_prompt:'封面场景描述',generate_cover:'生成并保存新封面版本',reletter_cover:'✍️ 仅重排文字（不生图）',cover_hint:'标题会以描边字体直接融入全出血画面（无上方白条）；已有原画的版本可点「仅重排文字」免费改字或调位置。',download_cover:'下载所选封面',no_cover:'尚未制作封面',model_required:'此功能需要已配置的 Gemini 图像模型；不会自动切换模型。',empty_book:'请选择至少一个有成稿的章节。',chapter_default:'正文',page_cast:'出场角色',page_cast_hint:'勾选角色以沿用其外貌，也可为本集替换参考照。',cover_cast:'封面登场角色'};
  const en={production:'Chapters & publishing',close:'Close',chapter:'Chapter',chapter_manage:'Manage chapters',chapter_title:'Chapter title',add_chapter:'Add chapter',move_up:'Move chapter up',move_down:'Move chapter down',chapter_hint:'Assign each page in Story. Books follow chapter order, then page order in the directory.',book_export:'Export collected edition',include_covers:'Include book and chapter covers',skip_unrendered:'Skip pages without final artwork',initial_reading:'Initial reading mode',paged:'Paged',scroll:'Scroll',download_book:'Download offline HTML book',book_hint:'Exports selected final versions. Open the downloaded file offline, switch paged/scroll modes and jump to chapters.',covers:'Book & chapter covers',cover_scope:'Cover for',chapter_cover:'Selected chapter',series_cover:'Entire book',cover_chapter_target:'Target chapter',cover_title_placement:'Title overlay placement',cover_place_top:'Blend at top (full-bleed)',cover_place_bottom:'Blend at bottom (full-bleed)',cover_place_none:'No text overlay (art only)',cover_title:'Printed title',cover_subtitle:'Subtitle (optional)',cover_prompt:'Cover scene description',generate_cover:'Generate and save new cover version',reletter_cover:'✍️ Re-typeset text only',cover_hint:'Title is blended directly onto the full-bleed artwork with outline stroke. Re-typeset existing covers without spending image quota.',download_cover:'Download selected cover',no_cover:'No cover yet',model_required:'Configure a Gemini image model for this feature. The app will not switch models automatically.',empty_book:'Select at least one chapter with final artwork.',chapter_default:'Main story',page_cast:'Cast for this episode',page_cast_hint:'Select characters to reuse their appearance, or choose an episode-specific reference.',cover_cast:'Cover cast'};
  Object.assign(I18N.zh,zh);
  Object.assign(I18N.en,en);
  const finalVersion=e=>(e?.renders||[]).find(v=>v.id===e.selected_render_id && ['success','imported'].includes(v.result.status));
  function inferChapters(project) {
    project.chapters ||= [];project.cover ||= {title:'',subtitle:'',prompt:'',renders:[],selected_render_id:null};
    if(!project.chapters.length) {
      const groups=new Map();
      for(const episode of project.episodes) {
        const text=episode.title+'\n'+episode.idea;
        const match=text.match(/(?:^|\n)(序章|第[一二三四五六七八九十百\d]+章)(?=[\s《P])/);
        const label=match?.[1]||'正文';
        const heading=episode.idea?.match(new RegExp('(?:^|\\n)'+label+'《([^》]+)》'))?.[1];
        if(!groups.has(label)) {const chapter={id:'chapter-'+groups.size,title:label+(heading ? ' · '+heading : ''),cover:{title:'',subtitle:'',prompt:'',renders:[],selected_render_id:null},identity_reference:null};groups.set(label,chapter);project.chapters.push(chapter);}
        episode.chapter_id=groups.get(label).id;
      }
    }
    project.chapters.forEach(c=>{c.cover ||= {title:'',subtitle:'',prompt:'',renders:[],selected_render_id:null};});
    for(const episode of project.episodes) if(!project.chapters.some(c=>c.id===episode.chapter_id)) episode.chapter_id=project.chapters[0].id;
    return project;
  }
  function bookStats(project,ids) {
    const episodes=project.episodes.filter(e=>ids.includes(e.chapter_id));
    const ready=episodes.filter(finalVersion).length;
    return {total:episodes.length,ready,missing:episodes.length-ready};
  }
  window.PublishingTools={inferChapters,bookStats,finalVersion};

  window.SeriesStudioApp=class PublishingStudioApp extends window.SeriesStudioApp {
    constructor() {
      super();
      this.pui=Object.fromEntries(['pageCastChoices','pageCastSummary','coverCastChoices','productionBtn','productionDialog','episodeChapter','chapterSelect','chapterTitle','addChapterBtn','chapterUp','chapterDown','bookChapters','bookCovers','bookSkip','bookMode','bookSummary','exportBookBtn','coverScope','coverChapterRow','coverChapterSelect','coverTitlePlacement','coverTitle','coverSubtitle','coverPrompt','generateCoverBtn','reletterCoverBtn','cancelCoverBtn','coverVersions','coverPreview','downloadCoverBtn','productionStatus'].map(id=>[id,document.getElementById(id)]));
      this.bindPublishing();
      this.updateProductionButtons();
    }
    chapter() {return this.project?.chapters?.find(c=>c.id===this.episode()?.chapter_id)||this.project?.chapters?.[0];}
    pageCharacters(episode=this.episode()) {
      const ids=Array.isArray(episode?.cast_ids)?episode.cast_ids:[];
      const overrides=episode?.cast_photos||{};
      return this.characters.filter(c=>ids.includes(c.id)).map(c=>overrides[c.id]?{...c,image_base64:overrides[c.id],face_image_base64:null,role_description_en:''}:c);
    }
    selectedChapter() {return this.project?.chapters?.find(c=>c.id===this.pui?.chapterSelect.value)||this.chapter();}
    installProject(project) {inferChapters(project);super.installProject(project);this.renderChapterPicker();}
    blankEpisode(number) {return {...super.blankEpisode(number),chapter_id:number===1?'':this.episode()?.chapter_id||this.project?.chapters?.[0]?.id||'',cast_ids:[],cast_photos:{}};}
    capture() {super.capture();if(this.pui && this.project && this.pui.episodeChapter.value)this.episode().chapter_id=this.pui.episodeChapter.value;}
    renderEpisode() {super.renderEpisode();this.renderChapterPicker();this.renderPageCast();this.updateProductionButtons();}
    renderCastChoices(node,selected,onChange,characters=this.characters) {
      if(!node)return;
      node.replaceChildren(...characters.map(c=>{const label=document.createElement('label'),input=document.createElement('input');input.type='checkbox';input.value=c.id;input.checked=selected.includes(c.id);input.disabled=this.pageBusy();input.onchange=()=>onChange([...node.querySelectorAll('input:checked')].map(el=>el.value));label.append(input,document.createTextNode(c.name));return label;}));
    }
    invalidateScriptEnglish() {
      for (const panel of this.episode()?.script?.panels || []) panel.scene_description_en = '';
    }
    uploadEpisodePhoto(charId,file) {
      if(!file||this.pageBusy()||!this.project)return;
      if(!['image/png','image/jpeg','image/webp','image/gif'].includes(file.type)||file.size>8*1024*1024){this.say(this.lang==='zh'?'请选择小于 8 MB 的 PNG、JPEG、WebP 或 GIF 图片。':'Choose a PNG, JPEG, WebP or GIF image below 8 MB.');return;}
      const episode=this.episode(),projectId=this.project.id,episodeId=episode.id,reader=new FileReader();
      reader.onload=()=>{
        if(this.project?.id!==projectId||this.episode()?.id!==episodeId)return;
        episode.cast_photos=episode.cast_photos||{};
        episode.cast_photos[charId]=reader.result;
        const ids=Array.isArray(episode.cast_ids)?episode.cast_ids:[];
        if(!ids.includes(charId))episode.cast_ids=[...ids,charId];
        this.invalidateScriptEnglish();this.markDirty();this.renderPageCast();
      };
      reader.readAsDataURL(file);
    }
    clearEpisodePhoto(charId) {
      const episode=this.episode();
      if(!episode?.cast_photos?.[charId]||this.pageBusy())return;
      delete episode.cast_photos[charId];
      this.invalidateScriptEnglish();this.markDirty();this.renderPageCast();
    }
    renderPageCast() {
      if(!this.pui||!this.project)return;
      const episode=this.episode(),node=this.pui.pageCastChoices;
      const selected=Array.isArray(episode?.cast_ids)?episode.cast_ids:[];
      const overrides=episode?.cast_photos||{};
      const focusedId=node.contains(document.activeElement)&&document.activeElement?.type==='checkbox'?document.activeElement.value:null;
      node.replaceChildren(...this.characters.map(c=>{
        const isSelected=selected.includes(c.id),customPhoto=overrides[c.id],activePhoto=customPhoto||c.image_base64;
        const card=document.createElement('div');card.className='cast-choice-card'+(isSelected?' selected':'');
        const label=document.createElement('label'),input=document.createElement('input');
        input.type='checkbox';input.value=c.id;input.checked=isSelected;input.disabled=this.pageBusy();
        input.onchange=()=>{episode.cast_ids=[...node.querySelectorAll('input[type="checkbox"]:checked')].map(el=>el.value);this.invalidateScriptEnglish();this.markDirty();this.renderPageCast();};
        label.title=c.name;label.append(input);
        if(activePhoto){const img=document.createElement('img');img.className='cast-choice-thumb';img.src=activePhoto;img.alt='';label.append(img);}
        else {const portrait=document.createElement('span');portrait.className='cast-choice-placeholder';portrait.setAttribute('aria-hidden','true');portrait.textContent=Array.from(c.name||'?')[0];label.append(portrait);}
        const name=document.createElement('span');name.className='cast-choice-name';name.textContent=c.name;label.append(name);
        card.append(label);
        if(customPhoto){const tag=document.createElement('span');tag.className='cast-choice-tag';tag.textContent='EP';tag.title=this.lang==='zh'?'本集专用图':'Episode photo';card.append(tag);}
        const actions=document.createElement('span');actions.className='cast-choice-actions';
        const fileInput=document.createElement('input');fileInput.type='file';fileInput.accept='image/png,image/jpeg,image/webp,image/gif';fileInput.hidden=true;
        fileInput.onchange=event=>{this.uploadEpisodePhoto(c.id,event.target.files[0]);fileInput.value='';};
        const uploadBtn=document.createElement('button');uploadBtn.type='button';uploadBtn.className='btn btn-sm';uploadBtn.disabled=this.pageBusy();
        const uploadLabel=this.lang==='zh'?`替换${c.name}的本集参考照`:`Episode photo for ${c.name}`;
        uploadBtn.textContent='↥';uploadBtn.title=uploadLabel;uploadBtn.setAttribute('aria-label',uploadLabel);
        uploadBtn.onclick=()=>fileInput.click();
        actions.append(fileInput,uploadBtn);
        if(customPhoto){const resetBtn=document.createElement('button');resetBtn.type='button';resetBtn.className='btn btn-sm';resetBtn.disabled=this.pageBusy();resetBtn.textContent='↶';resetBtn.title=this.lang==='zh'?`恢复${c.name}的角色库照片`:`Restore library photo for ${c.name}`;resetBtn.setAttribute('aria-label',resetBtn.title);resetBtn.onclick=()=>this.clearEpisodePhoto(c.id);actions.append(resetBtn);}
        card.append(actions);
        return card;
      }));
      if(focusedId)[...node.querySelectorAll('input[type="checkbox"]')].find(input=>input.value===focusedId)?.focus();
      if(this.pui.pageCastSummary){
        const chosen=this.pageCharacters(),photoCount=chosen.filter(c=>c.image_base64).length;
        if(!chosen.length)this.pui.pageCastSummary.textContent=this.lang==='zh'?this.characters.length?'选择这一集的出场角色':'可先写故事，再添加角色':this.characters.length?'Choose who appears in this episode':'Start writing, then add your cast';
        else if(photoCount>3)this.pui.pageCastSummary.textContent=this.lang==='zh'?`已选 ${chosen.length} 位角色。多人同框时，请逐格核对出镜名单与人脸基准。`:`${chosen.length} characters selected. Check each panel's visible cast and face anchors for group shots.`;
        else {const faces=chosen.filter(c=>c.face_image_base64).length;this.pui.pageCastSummary.textContent=(this.lang==='zh'?`已选 ${chosen.length} 位角色`:`${chosen.length} character${chosen.length===1?'':'s'} selected`)+(faces?(this.lang==='zh'?` · 人脸基准 ${faces} 位`:` · Faces ${faces}`):'');}
      }
    }
    renderPreview() {super.renderPreview();this.updateProductionButtons();}
    updateCharField(...args) {super.updateCharField(...args);this.renderPageCast();}
    removeCharacter(index) {
      const id=this.characters[index]?.id;super.removeCharacter(index);
      if(!id||this.characters.some(c=>c.id===id))return;
      for(const ep of this.project.episodes){if(ep.cast_ids!=null)ep.cast_ids=ep.cast_ids.filter(value=>value!==id);if(ep.cast_photos)delete ep.cast_photos[id];}
      for(const asset of [this.project.cover,...this.project.chapters.map(c=>c.cover)])if(asset.cast_ids!=null)asset.cast_ids=asset.cast_ids.filter(value=>value!==id);
      this.markDirty();this.renderPageCast();
    }
    applyLanguage() {super.applyLanguage();if(this.pui){this.renderChapterPicker();this.renderPageCast();if(this.pui.productionDialog.open)this.renderProduction();}}
    refreshBusyUI() {
      super.refreshBusyUI();
      if(this.pui) {
        document.querySelectorAll('#productionDialog input,#productionDialog textarea,#productionDialog select,#productionDialog button:not([data-close-production]):not([data-cancel-cover])').forEach(el=>el.disabled=this.busy());
        for(const node of [this.pui.chapterSelect,this.pui.coverScope,this.pui.coverChapterSelect,this.pui.coverVersions])if(node)node.disabled=false;
        if(this.pui.reletterCoverBtn){const v=finalVersion(this.coverAsset());this.pui.reletterCoverBtn.disabled=this.busy()||!v?.result?.panel_artworks?.[0];}
        if(this.pui.cancelCoverBtn){this.pui.cancelCoverBtn.hidden=!this.busy();this.pui.cancelCoverBtn.disabled=!this.busy();}
        this.pui.episodeChapter.disabled=this.pageBusy();
        this.updateProductionButtons();
      }
    }
    updateProductionButtons() {
      if(!this.pui)return;
      this.pui.productionBtn.disabled=!this.project;
    }
    renderChapterPicker() {
      if(!this.pui || !this.project)return;
      this.pui.episodeChapter.replaceChildren(...this.project.chapters.map(c=>new Option(c.title,c.id)));
      this.pui.episodeChapter.value=this.episode()?.chapter_id||'';
      this.updateEpisodeFolio?.();
    }
    async openProduction() {
      if(!this.project)return;
      this.capture();this.pui.productionStatus.textContent='';this.pui.chapterSelect.replaceChildren(...this.project.chapters.map(c=>new Option(c.title,c.id)));this.pui.chapterSelect.value=this.chapter().id;
      this.renderProduction();this.pui.productionDialog.showModal();this.refreshBusyUI();
    }
    renderProduction() {
      const u=this.pui,chapter=this.selectedChapter();if(!chapter)return;
      const checked=new Set([...u.bookChapters.querySelectorAll('input:checked')].map(el=>el.value));
      const hadList=!!u.bookChapters.children.length;
      u.chapterSelect.replaceChildren(...this.project.chapters.map(c=>new Option(c.title,c.id)));u.chapterSelect.value=chapter.id;u.chapterTitle.value=chapter.title;
      if(u.coverChapterSelect){u.coverChapterSelect.replaceChildren(...this.project.chapters.map(c=>new Option(c.title,c.id)));u.coverChapterSelect.value=chapter.id;}
      u.bookChapters.replaceChildren(...this.project.chapters.map(c=>{
        const label=document.createElement('label'),input=document.createElement('input');input.type='checkbox';input.value=c.id;input.checked=hadList?checked.has(c.id):c.id===chapter.id;input.onchange=()=>this.updateBookSummary();
        const stat=bookStats(this.project,[c.id]);label.append(input,document.createTextNode(`${c.title} (${stat.ready}/${stat.total})`));return label;
      }));
      const index=this.project.chapters.indexOf(chapter);u.chapterUp.disabled=index===0;u.chapterDown.disabled=index===this.project.chapters.length-1;
      this.loadCoverFields();this.updateBookSummary();
      this.refreshBusyUI();
    }
    coverAsset() {return this.pui?.coverScope?.value==='series'?this.project.cover:this.selectedChapter().cover;}
    loadCoverFields() {
      const u=this.pui,asset=this.coverAsset(),chapter=this.selectedChapter(),scope=u.coverScope.value;
      if(u.coverChapterRow)u.coverChapterRow.hidden=scope!=='chapter';
      if(u.coverChapterSelect&&chapter)u.coverChapterSelect.value=chapter.id;
      u.coverTitle.value=asset.title||(scope==='series'?this.project.name:chapter.title);
      u.coverSubtitle.value=asset.subtitle||'';
      if(u.coverTitlePlacement)u.coverTitlePlacement.value=asset.title_placement||'overlay_top';
      const first=this.project.episodes.find(e=>e.chapter_id===chapter.id);
      const scene=first?.idea?.trim()||'';
      const leadName=this.coverCharacters()[0]?.name||this.characters[0]?.name||(this.lang==='zh'?'主角':'the protagonist');
      const scopeLabel=scope==='series'?'整部作品主封面':'本章扉页';
      const defaultPrompt=this.lang==='zh'?`以${leadName}为视觉中心，创作${scopeLabel}全出血插画，画面上方保留干净天空或留白空间以便融入刊头标题。${scene?'场景参考：'+scene:''}`:`A full-bleed comic cover illustration centered on ${leadName}, leaving clean negative space for the title overlay. ${scene}`;
      u.coverPrompt.value=asset.prompt||defaultPrompt;
      u.coverVersions.replaceChildren(...(asset.renders.length?asset.renders.map((v,i)=>new Option(`V${i+1} · ${v.model}`,v.id)):[new Option(this.t('no_cover'),'')]));u.coverVersions.value=asset.selected_render_id||'';
      this.renderCastChoices(u.coverCastChoices,this.coverCharacters().map(c=>c.id),ids=>{asset.cast_ids=ids;this.markDirty();});
      const version=finalVersion(asset);u.coverPreview.hidden=!version;u.downloadCoverBtn.disabled=!version;
      const rawArt=version?.result?.panel_artworks?.[0];
      if(u.reletterCoverBtn){u.reletterCoverBtn.hidden=!rawArt;u.reletterCoverBtn.disabled=!rawArt||this.busy();}
      if(this.busy())u.coverCastChoices.querySelectorAll('input').forEach(node=>node.disabled=true);
      if(version)u.coverPreview.src=version.result.image_url;else u.coverPreview.removeAttribute('src');
    }
    captureCover() {const a=this.coverAsset(),u=this.pui;a.title=u.coverTitle.value.trim();a.subtitle=u.coverSubtitle.value.trim();a.prompt=u.coverPrompt.value.trim();if(u.coverTitlePlacement)a.title_placement=u.coverTitlePlacement.value||'overlay_top';this.markDirty();}
    coverCharacters() {
      const asset=this.coverAsset(),scope=this.pui?.coverScope?.value;
      if(asset.cast_ids!=null)return this.characters.filter(c=>asset.cast_ids.includes(c.id));
      if(scope==='series')return this.characters.slice(0,1);
      return this.pageCharacters(this.project.episodes.find(e=>e.chapter_id===this.selectedChapter().id));
    }
    imageSettings(characters=this.pageCharacters()) {return {api_key:this.apiKey||undefined,platform:this.platform,project_id:this.projectId||undefined,location:this.location,model:this.selectedModel,text_model:this.getTextModel?.(),characters,style:this.project.style};}
    requireImageModel(node) {if(/imagen/i.test(this.selectedModel)){node.textContent=this.t('model_required');return false;}return true;}
    async generateCover() {
      if(this.busy()||!this.requireImageModel(this.pui.productionStatus))return;
      const asset=this.coverAsset();if(asset.renders.length>=20){this.pui.productionStatus.textContent=this.t('full_episode');return;}
      this.captureCover();
      const placement=asset.title_placement||this.pui?.coverTitlePlacement?.value||'overlay_top';
      if((placement!=='none'&&!asset.title)||!asset.prompt){this.pui.productionStatus.textContent=this.lang==='zh'?'请填写封面标题和场景描述（纯插画模式可留空标题）。':'Enter a title and cover scene (or select no-text overlay).';return;}
      const payload={...this.imageSettings(this.coverCharacters()),title:asset.title,subtitle:asset.subtitle,prompt:asset.prompt,title_placement:placement};
      await this.runImageTask('cover',async(signal)=>{
        const result=await this.api('/api/cover/generate',{...this.json('POST',payload),signal});
        asset.renders.push({id:crypto.randomUUID(),created_at:new Date().toISOString(),model:payload.model,platform:payload.platform,operation:'cover',result});asset.selected_render_id=asset.renders.at(-1).id;this.loadCoverFields();
      },this.pui.productionStatus);
    }
    async reletterCover() {
      if(this.busy())return;
      const asset=this.coverAsset(),version=finalVersion(asset),rawImage=version?.result?.panel_artworks?.[0];
      if(!rawImage)return;
      if(asset.renders.length>=20){this.pui.productionStatus.textContent=this.t('full_episode');return;}
      this.captureCover();
      const placement=asset.title_placement||this.pui?.coverTitlePlacement?.value||'overlay_top';
      if(placement!=='none'&&!asset.title){this.pui.productionStatus.textContent=this.lang==='zh'?'请填写画面标题，或选择「不叠加文字」。':'Enter a title or select no-text overlay.';return;}
      const payload={raw_image:rawImage,title:asset.title,subtitle:asset.subtitle,title_placement:placement,style:this.project.style};
      await this.runImageTask('cover',async(signal)=>{
        const result=await this.api('/api/cover/compose',{...this.json('POST',payload),signal});
        asset.renders.push({id:crypto.randomUUID(),created_at:new Date().toISOString(),model:`${version.model||'cover'} · 改字`,platform:version.platform||'local',operation:'cover',result});
        asset.selected_render_id=asset.renders.at(-1).id;
        this.loadCoverFields();
        return this.lang==='zh'?'已按新标题/位置重新融合排版并保存（零图像额度消耗）。':'Cover lettering updated into a new version.';
      },this.pui.productionStatus);
    }
    cancelCoverTask() {
      if(!this.activeCoverController)return false;
      this.activeCoverAborted=true;
      try{this.activeCoverController.abort();}catch(_){}
      return true;
    }
    async runImageTask(kind,operation,statusNode) {
      const controller=typeof AbortController==='function'?new AbortController():null;
      this.activeCoverController=controller;
      this.activeCoverAborted=false;
      this.setBusy('comic',true);const task=this.tasks?.start(kind,this.taskContext());
      try {
        this.markDirty();if(!(await this.flushSave())){this.tasks?.finish(task,'error','save_failed');statusNode.textContent=this.t('save_error');return;}
        if(this.activeCoverAborted){this.tasks?.finish(task,'warning','cancelled');statusNode.textContent=this.t('cancelled_notice');return;}
        this.tasks?.update(task,'waiting');statusNode.textContent=this.lang==='zh'?'已提交，等待模型返回…':'Submitted; waiting for the model…';
        const completion=await operation(controller?.signal||null);this.tasks?.update(task,'saving');this.markDirty();const saved=await this.flushSave();
        this.tasks?.finish(task,saved?'success':'error',saved?'done':'result_unsaved');statusNode.textContent=saved?(completion||this.t('saved')):this.t('save_error');
      }catch(error){
        if(this.activeCoverAborted||error?.name==='AbortError'||controller?.signal?.aborted){
          statusNode.textContent=this.t('cancelled_notice');this.say(this.t('cancelled_notice'));this.tasks?.finish(task,'warning','cancelled');
        }else{
          statusNode.textContent=error.message;this.say(error.message);this.tasks?.finish(task,'error','model_error',error.status);
        }
      }
      finally{this.activeCoverController=null;this.activeCoverAborted=false;this.setBusy('comic',false);if(this.pui.productionDialog.open)this.loadCoverFields();}
    }
    updateBookSummary() {
      const ids=[...this.pui.bookChapters.querySelectorAll('input:checked')].map(el=>el.value),stat=bookStats(this.project,ids);
      this.pui.bookSummary.textContent=this.lang==='zh'?`已选 ${ids.length} 章；${stat.ready} 页有成稿，${stat.missing} 页未出图${stat.missing?(this.pui.bookSkip.checked?'（将跳过）':'（需补齐或勾选跳过）'):''}。`:`${ids.length} chapters; ${stat.ready} final pages, ${stat.missing} unrendered ${stat.missing?(this.pui.bookSkip.checked?'(will be skipped)':'(generate or enable skipping)'):''}.`;
    }
    downloadBlob(blob,name) {const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name.replace(/[/\\:*?"<>|]/g,'_');a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
    async exportBook() {
      if(this.busy()||this.exportingBook)return;
      const ids=[...this.pui.bookChapters.querySelectorAll('input:checked')].map(el=>el.value),stat=bookStats(this.project,ids);
      if(!stat.ready){this.pui.productionStatus.textContent=this.t('empty_book');return;}
      if(stat.missing&&!this.pui.bookSkip.checked){this.updateBookSummary();this.pui.productionStatus.textContent=this.lang==='zh'?'请先补齐成稿，或明确勾选“跳过尚未出成稿的页面”。':'Generate missing pages or explicitly enable skipping them.';return;}
      this.exportingBook=true;this.pui.exportBookBtn.disabled=true;const task=this.tasks?.start('book',this.taskContext());
      this.setBusy('comic',true);
      try{
        this.markDirty();if(!(await this.flushSave()))throw Error(this.t('save_error'));
        this.tasks?.update(task,'exporting');this.pui.productionStatus.textContent=this.lang==='zh'?'正在打包合订本…':'Packing book…';
        const response=await fetch('/api/series/'+this.project.id+'/book',this.json('POST',{chapter_ids:ids,mode:this.pui.bookMode.value,include_covers:this.pui.bookCovers.checked,skip_unrendered:this.pui.bookSkip.checked}));
        if(!response.ok){const error=await response.json();throw Error(error.detail||'Export failed');}
        this.downloadBlob(await response.blob(),this.project.name+'.html');this.tasks?.finish(task,'success','exported');this.pui.productionStatus.textContent=this.lang==='zh'?'合订本已交给浏览器下载。':'Book handed to browser download.';
      }catch(error){this.pui.productionStatus.textContent=error.message;this.tasks?.finish(task,'error','failed');}
      finally{this.exportingBook=false;this.setBusy('comic',false);this.pui.exportBookBtn.disabled=false;}
    }
    async openTaskResult(item) {await super.openTaskResult(item);if(['cover','book'].includes(item.kind)&&!this.busy()&&this.project?.id===item.projectId)await this.openProduction();}
    bindPublishing() {
      const u=this.pui;
      u.productionBtn.onclick=()=>this.openProduction();
      document.querySelector('[data-close-production]').onclick=()=>u.productionDialog.close();
      u.episodeChapter.onchange=()=>{this.markDirty();this.updateEpisodeFolio();};
      u.chapterSelect.onchange=()=>this.renderProduction();u.coverScope.onchange=()=>this.loadCoverFields();
      if(u.coverChapterSelect)u.coverChapterSelect.onchange=()=>{u.chapterSelect.value=u.coverChapterSelect.value;this.renderProduction();};
      if(u.coverTitlePlacement)u.coverTitlePlacement.onchange=()=>this.captureCover();
      u.chapterTitle.oninput=()=>{const title=u.chapterTitle.value.trim();if(title){this.selectedChapter().title=title;this.markDirty();this.renderChapterPicker();}};
      u.chapterTitle.onchange=()=>this.renderProduction();
      u.addChapterBtn.onclick=()=>{const c={id:crypto.randomUUID(),title:this.lang==='zh'?'新章节':'New chapter',cover:{title:'',subtitle:'',prompt:'',renders:[],selected_render_id:null}};this.project.chapters.push(c);u.chapterSelect.add(new Option(c.title,c.id));u.chapterSelect.value=c.id;this.markDirty();this.renderChapterPicker();this.renderProduction();};
      for(const [node,delta] of [[u.chapterUp,-1],[u.chapterDown,1]])node.onclick=()=>{const c=this.selectedChapter(),i=this.project.chapters.indexOf(c),j=i+delta;if(j<0||j>=this.project.chapters.length)return;[this.project.chapters[i],this.project.chapters[j]]=[this.project.chapters[j],this.project.chapters[i]];this.markDirty();this.renderChapterPicker();this.renderProduction();};
      for(const node of [u.coverTitle,u.coverSubtitle,u.coverPrompt])node.oninput=()=>this.captureCover();
      u.generateCoverBtn.onclick=()=>this.generateCover();
      if(u.reletterCoverBtn)u.reletterCoverBtn.onclick=()=>this.reletterCover();
      if(u.cancelCoverBtn)u.cancelCoverBtn.onclick=()=>this.cancelCoverTask();
      u.coverVersions.onchange=()=>{this.coverAsset().selected_render_id=u.coverVersions.value;this.markDirty();this.loadCoverFields();};
      u.downloadCoverBtn.onclick=()=>{const v=finalVersion(this.coverAsset());if(v){const ext=v.result.image_url.startsWith('data:image/jpeg')?'.jpg':'.png';const a=document.createElement('a');a.href=v.result.image_url;a.download=(this.coverAsset().title||'cover').replace(/[/\\:*?"<>|]/g,'_')+ext;a.click();}};
      u.bookSkip.onchange=()=>this.updateBookSummary();u.exportBookBtn.onclick=()=>this.exportBook();
    }
  };
})();
