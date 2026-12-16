// =========================================================
// KomaBanana 3 - Comic Workspace
// =========================================================

const DEFAULT_TEXT_MODEL = 'gemini-2.5-flash';
const I18N = {
  zh: {
    brand_title: "分格工坊",
    brand_sub: "KomaBanana 3 · 漫画创作工作台",
    tagline: "把灵感变成一格格故事。",
    page_title: "分格工坊 | KomaBanana 3",
    settings_btn: "设置",
    lang_btn: "English",
    
    // Step 1: Characters
    step1_title: "角色库与参考图 (Character Anchors)",
    step1_hint: "上传清晰正面照片并简述外貌特征（发型、眼镜、服装等）。每集仅传入本页勾选角色的参考图。",
    add_char_btn: "添加角色",
    char_name_placeholder: "角色姓名 (如: 小明)",
    char_role_placeholder: "外貌特征 (如: 戴黑框眼镜短发)",
    upload_hint: "点击或拖拽上传自拍",
    turnaround_btn: "🪪 生成三视图",
    turnaround_title: "生成角色三视图（支持不同年龄时期）",
    turnaround_source_label: "原输入照片",
    turnaround_result_label: "三视图结果（白底无字）",
    turnaround_age_label: "目标年龄段 / 时期",
    age_same: "保持原照年龄（默认）",
    age_child: "童年时期（约 8~10 岁）",
    age_teen: "少年 / 中学时期（约 14~16 岁）",
    age_young_adult: "青年 / 初入职场（约 20~24 岁）",
    age_mature: "成年巅峰期（约 32~42 岁）",
    age_elder: "中老年时期（约 55~65 岁）",
    turnaround_notes_label: "时期服饰 / 发型补充（选填）",
    turnaround_notes_ph: "如：穿高中蓝白校服、青涩短发",
    turnaround_new_name_label: "另存为新角色名（不覆盖原角色）",
    turnaround_new_name_ph: "如：少年王鹏",
    turnaround_save_new: "➕ 另存为新角色",
    turnaround_generate: "✨ 开始生成三视图",
    turnaround_reroll: "✨ 按设定重新生成",
    turnaround_download: "⬇️ 下载三视图",
    turnaround_apply: "✅ 覆盖当前角色图",
    
    // Step 2: Story Idea
    step2_title: "本集剧情提示词与画风",
    idea_label: "本集故事 / 提示词",
    idea_placeholder: "这一集发生了什么？写下场景、人物动作和你想保留的对白…",
    style_label: "画风",
    layout_label: "排版",
    gen_script_btn: "AI 编剧：生成本集分镜",
    generating_script: "正在按提示词编排分镜...",

    // Step 3: Script Review
    step3_title: "分镜剧本微调 (Storyboard Review)",
    step3_hint: "直接修改每格画面描述、镜头、台词和音效。生成图像时会自动把画面描述转为英文传给生图模型，气泡台词保留中文原文。",
    dialogue_placeholder: "💬 台词气泡内容",
    sfx_placeholder: "💥 拟声词 / 音效 (可留空)",
    gen_comic_btn: "生成本集漫画",
    generating_comic: "正在生成本集漫画...",

    // Preview Stage
    preview_title: "本集成稿",
    empty_title: "等待剧本与原稿生成",
    empty_desc: "在左侧上传角色照片并输入故事提示词，即可一键生成本集漫画！",
    download_btn: "下载成稿",
    copy_prompt_btn: "复制绘图提示词",
    reletter_btn: "重新排印对白",
    reroll_btn: "🎲 重新出图",
    reroll_panel_btn: "🎲 单独重绘此格",
    panel_art_hint: "单格无字原画 · 修改画面可单独重绘此格",

    // Settings Modal
    modal_title: "模型与 API 设置",
    platform_label: "接入平台",
    platform_gemini: "Google AI Studio (推荐，直接使用 API Key)",
    platform_vertex: "Google Cloud Gemini Platform (Vertex AI API Key)",
    apikey_label: "API Key (密钥)",
    apikey_placeholder: "输入 API 密钥，并手动选择对应的接入平台",
    key_storage_help: "🔒 密钥保存在本地浏览器，请求时由本地 Python 后端发送给 Google API。",
    project_id_label: "GCP 项目 ID（可选）",
    vertex_auth_help: "绑定 SA 的 key：填写目标项目 ID。Express 模式：留空，使用全局无项目端点。密钥前缀不能确定接入平台。",
    location_label: "模型区域 (Location)",
    model_label: "图像模型选择",
    text_model_label: "文本模型（分镜与英译）",
    text_model_help: "可选择下列模型或直接输入自定义模型 ID。用于分镜生成及出图前视觉描述英译，与图像模型分别设置；使用上方平台与密钥。模型须支持文本及 JSON 输出。",
    text_model_invalid: "请输入文本模型 ID，ID 中不能包含空格。",
    text_model_next: "当前文本模型：",
    test_key_btn: "测试密钥有效性",
    save_settings_btn: "保存设置",
    close_btn: "关闭",
    settings_saved: "设置已保存至本地浏览器！",
    no_key_warning: "当前未配置 API 密钥，将为您生成高保真预览分镜板（配置 Key 后可直接调用云端生图）。"
  },
  en: {
    brand_title: "KomaBanana",
    brand_sub: "KomaBanana 3 · Comic Workspace",
    tagline: "Turn an idea into a story, one panel at a time.",
    page_title: "KomaBanana 3 | Comic Workspace",
    settings_btn: "Settings",
    lang_btn: "中文",
    
    // Step 1: Characters
    step1_title: "Character Anchors",
    step1_hint: "Store up to 12 characters with clear photos and visual traits. Only characters checked for the current episode are sent to the image model.",
    add_char_btn: "Add Character",
    char_name_placeholder: "Name (e.g. Alex)",
    char_role_placeholder: "Visual Traits (e.g. glasses, short hair)",
    upload_hint: "Click or drop photo here",
    turnaround_btn: "🪪 3-View Sheet",
    turnaround_title: "Generate 3-View Character Sheet (Multi-Age)",
    turnaround_source_label: "Source Portrait",
    turnaround_result_label: "3-View Sheet (White BG)",
    turnaround_age_label: "Target Age / Life Stage",
    age_same: "Same age as source photo",
    age_child: "Childhood (~8–10 yrs)",
    age_teen: "Teenager / School (~14–16 yrs)",
    age_young_adult: "Young Adult (~20–24 yrs)",
    age_mature: "Mature Prime (~32–42 yrs)",
    age_elder: "Middle-to-Senior (~55–65 yrs)",
    turnaround_notes_label: "Attire / Era Notes (optional)",
    turnaround_notes_ph: "e.g. high school uniform, no glasses",
    turnaround_new_name_label: "Save as new character name",
    turnaround_new_name_ph: "e.g. Teen Wang Peng",
    turnaround_save_new: "➕ Save as New Character",
    turnaround_generate: "✨ Generate 3-View Sheet",
    turnaround_reroll: "✨ Re-roll with Settings",
    turnaround_download: "⬇️ Download Sheet",
    turnaround_apply: "✅ Replace Current Photo",

    // Step 2: Story Idea
    step2_title: "Episode Prompt & Style",
    idea_label: "Episode Story / Prompt",
    idea_placeholder: "What happens in this episode? Describe the scene, actions and dialogue you want to keep…",
    style_label: "Art Style",
    layout_label: "Comic Layout",
    gen_script_btn: "AI Scriptwriter: Generate Storyboard",
    generating_script: "Directing storyboard panels...",

    // Step 3: Script Review
    step3_title: "Storyboard & Dialogues",
    step3_hint: "Edit each panel's scene, camera shot, dialogue, and sound effect. Visual descriptions are automatically translated to English before image generation while keeping dialogue verbatim.",
    dialogue_placeholder: "💬 Speech Bubble Dialogue",
    sfx_placeholder: "💥 Comic SFX (optional)",
    gen_comic_btn: "Render Episode",
    generating_comic: "Rendering comic page...",

    // Preview Stage
    preview_title: "Episode Artwork",
    empty_title: "Awaiting Storyboard & Generation",
    empty_desc: "Upload character photos and write your episode prompt on the left to generate your comic!",
    download_btn: "Download",
    copy_prompt_btn: "Copy drawing prompt",
    reletter_btn: "Reletter dialogue",
    reroll_btn: "🎲 Re-roll",
    reroll_panel_btn: "🎲 Re-roll This Panel",
    panel_art_hint: "Standalone artwork · re-roll just this panel without touching others",

    // Settings Modal
    modal_title: "Models & API settings",
    platform_label: "Platform Gateway",
    platform_gemini: "Google AI Studio (Recommended, direct API Key)",
    platform_vertex: "Google Cloud Gemini Platform (Vertex AI API Key)",
    apikey_label: "API Key",
    apikey_placeholder: "Enter API key and select its platform manually",
    key_storage_help: "🔒 The key is stored in this browser and sent by the local Python backend to Google APIs when making requests.",
    project_id_label: "GCP Project ID (optional)",
    vertex_auth_help: "SA-bound key: enter the target project ID. Express mode: leave blank for the global projectless endpoint. Key prefixes do not determine the platform.",
    location_label: "Model Location",
    model_label: "Image Engine Model",
    text_model_label: "Text model (storyboards & translation)",
    text_model_help: "Choose a suggestion or enter a custom model ID. Used for storyboards and translating visual descriptions to English before image generation.",
    text_model_invalid: "Enter a text model ID without spaces.",
    text_model_next: "Current text model: ",
    test_key_btn: "Test API Key",
    save_settings_btn: "Save Settings",
    close_btn: "Close",
    settings_saved: "Settings successfully saved locally!",
    no_key_warning: "No API Key configured yet. Generating in Storyboard Preview Mode."
  }
};

class ComicStudioApp {
  constructor() {
    this.lang = localStorage.getItem("koma_lang") || "zh";
    this.apiKey = localStorage.getItem("koma_api_key") || "";
    this.platform = localStorage.getItem("koma_platform") || "gemini_api";
    this.selectedModel = localStorage.getItem("koma_model") || "gemini-2.5-flash-image";
    this.selectedTextModel = localStorage.getItem("koma_text_model")?.trim() || DEFAULT_TEXT_MODEL;
    this.projectId = localStorage.getItem("koma_project_id") || "";
    this.location = localStorage.getItem("koma_location") || "global";

    this.characters = [
      {
        id: "char_1",
        name: this.lang === "zh" ? "主角小明" : "Alex",
        role_description: this.lang === "zh" ? "戴黑框眼镜的短发青年，穿连帽衫" : "Young developer with black-rimmed glasses, hoodie",
        image_base64: null
      }
    ];

    this.currentScript = null;
    this.currentComicResult = null;
    this.isGeneratingScript = false;
    this.isGeneratingComic = false;

    this.initElements();
    this.applyLanguage();
    this.bindEvents();
    this.loadPresets();
    this.renderCharacters();
  }

  escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;", "'":"&#39;"}[c]));
  }

  initElements() {
    this.el = {
      langBtn: document.getElementById("langToggleBtn"),
      settingsBtn: document.getElementById("settingsBtn"),
      settingsModal: document.getElementById("settingsModal"),
      closeModalBtn: document.getElementById("closeModalBtn"),
      saveModalBtn: document.getElementById("saveModalBtn"),
      testKeyBtn: document.getElementById("testKeyBtn"),
      testKeyStatus: document.getElementById("testKeyStatus"),
      apiKeyInput: document.getElementById("apiKeyInput"),
      platformSelect: document.getElementById("platformSelect"),
      modelSelect: document.getElementById("modelSelect"),
      textModelInput: document.getElementById("textModelInput"),
      projectIdInput: document.getElementById("projectIdInput"),
      locationSelect: document.getElementById("locationSelect"),
      vertexFieldsGroup: document.getElementById("vertexFieldsGroup"),

      // Step 1
      charGrid: document.getElementById("charGrid"),
      addCharBtn: document.getElementById("addCharBtn"),

      // Step 2
      storyIdeaInput: document.getElementById("storyIdeaInput"),
      styleSelect: document.getElementById("styleSelect"),
      layoutSelect: document.getElementById("layoutSelect"),
      genScriptBtn: document.getElementById("genScriptBtn"),

      // Step 3
      scriptReviewCard: document.getElementById("scriptReviewCard"),
      storyboardList: document.getElementById("storyboardList"),
      genComicBtn: document.getElementById("genComicBtn"),

      // Canvas
      canvasViewport: document.getElementById("canvasViewport"),
      downloadBtn: document.getElementById("downloadBtn"),
      copyPromptBtn: document.getElementById("copyPromptBtn"),
      reletterComicBtn: document.getElementById("reletterComicBtn"),
      rerollBtn: document.getElementById("rerollBtn")
    };

    if (this.apiKey) {
      this.el.apiKeyInput.value = this.apiKey;
    }
    this.el.platformSelect.value = this.platform;
    this.el.modelSelect.value = this.selectedModel;
    this.el.textModelInput.value = this.getTextModel();
    if (this.el.projectIdInput) this.el.projectIdInput.value = this.projectId;
    if (this.el.locationSelect) this.el.locationSelect.value = this.location;
    this.toggleVertexFields();
  }

  toggleVertexFields() {
    if (!this.el.vertexFieldsGroup) return;
    const isVertex = this.el.platformSelect.value === "vertex_ai";
    this.el.vertexFieldsGroup.style.display = isVertex ? "block" : "none";
  }

  t(key) {
    return I18N[this.lang][key] || key;
  }

  applyLanguage() {
    document.title = this.t("page_title");
    if (document.documentElement) document.documentElement.lang = this.lang === "zh" ? "zh-CN" : "en";
    document.querySelectorAll("[data-i18n]").forEach(node => {
      const key = node.getAttribute("data-i18n");
      node.textContent = this.t(key);
    });

    document.querySelectorAll("[data-i18n-aria]").forEach(node => {
      node.setAttribute("aria-label", this.t(node.getAttribute("data-i18n-aria")));
    });

    document.querySelectorAll("[data-i18n-ph]").forEach(node => {
      const key = node.getAttribute("data-i18n-ph");
      node.setAttribute("placeholder", this.t(key));
    });

    this.el.langBtn.textContent = this.t("lang_btn");
    this.updateTextModelStatus();
  }

  getTextModel() { return this.selectedTextModel || DEFAULT_TEXT_MODEL; }
  updateTextModelStatus() {
    const status = document.getElementById('textModelStatus');
    if (status) status.textContent = this.t('text_model_next') + this.getTextModel();
  }

  toggleLanguage() {
    this.lang = this.lang === "zh" ? "en" : "zh";
    localStorage.setItem("koma_lang", this.lang);
    this.applyLanguage();
    this.loadPresets();
    this.renderCharacters();
    if (this.currentScript) {
      this.renderStoryboard();
    }
  }

  async loadPresets() {
    try {
      const resp = await fetch("/api/presets");
      const data = await resp.json();
      
      // Update styles dropdown
      this.el.styleSelect.innerHTML = "";
      data.styles.forEach(s => {
        const opt = document.createElement("option");
        opt.value = s.id;
        opt.textContent = this.lang === "zh" ? s.name_zh : s.name_en;
        this.el.styleSelect.appendChild(opt);
      });

      // Update layouts dropdown
      this.el.layoutSelect.innerHTML = "";
      data.layouts.forEach(l => {
        const opt = document.createElement("option");
        opt.value = l.id;
        opt.textContent = this.lang === "zh" ? l.name_zh : l.name_en;
        this.el.layoutSelect.appendChild(opt);
      });
    } catch (e) {
      console.warn("Could not load presets from server:", e);
    }
  }

  renderCharacters() {
    this.el.charGrid.innerHTML = "";
    this.characters.forEach((char, index) => {
      const slot = document.createElement("div");
      slot.className = `char-slot ${char.image_base64 ? "has-image" : ""}`;
      slot.dataset.characterId = char.id;

      const deleteBtn = `<button class="char-delete-btn" onclick="app.removeCharacter(${index})" title="Remove">✕</button>`;

      slot.innerHTML = `
        ${deleteBtn}
        <div class="char-preview-box" onclick="app.triggerCharUpload(${index})">
          ${
            char.image_base64
              ? `<img src="${char.image_base64}" alt="${this.escapeHtml(char.name)}">`
              : `<div class="char-empty-hint">
                   <span style="font-size:26px">📷</span>
                   <span style="font-weight:900;">${this.t("upload_hint")}</span>
                 </div>`
          }
          <input type="file" id="charFileInput_${index}" style="display:none" accept="image/*" onchange="app.handleCharImageUpload(${index}, event)">
        </div>
        <div class="char-fields">
          <input type="text" class="char-input" value="${this.escapeHtml(char.name)}" placeholder="${this.t("char_name_placeholder")}" oninput="app.updateCharField(${index}, 'name', this.value)">
          <input type="text" class="char-input" value="${this.escapeHtml(char.role_description)}" placeholder="${this.t("char_role_placeholder")}" oninput="app.updateCharField(${index}, 'role_description', this.value)">
          ${char.face_image_base64 ? `<div class="char-face-reference"><img src="${char.face_image_base64}" alt=""><span>${this.lang==='zh'?'已设人脸基准':'Face anchor set'}</span></div>` : ''}
          ${char.image_base64 ? `<div class="char-actions"><button type="button" class="btn btn-sm" data-face-anchor onclick="app.openFaceAnchor?.(${index})">${this.lang==='zh'?(char.face_image_base64?'调整人脸基准':'设置人脸基准'):(char.face_image_base64?'Edit face anchor':'Set face anchor')}</button><button type="button" class="btn btn-sm" onclick="app.generateTurnaround?.(${index})">${this.t("turnaround_btn")}</button></div>` : ""}
        </div>
      `;
      this.el.charGrid.appendChild(slot);
    });

    this.el.addCharBtn.style.display = this.characters.length >= 12 ? "none" : "inline-flex";
  }

  addCharacter() {
    if (this.characters.length >= 12) return;
    const nextIdx = this.characters.length + 1;
    this.characters.push({
      id: `char_${nextIdx}`,
      name: this.lang === "zh" ? `角色${nextIdx}` : `Character ${nextIdx}`,
      role_description: "",
      image_base64: null
    });
    this.renderCharacters();
  }

  removeCharacter(index) {
    if (this.characters.length <= 1) return;
    this.characters.splice(index, 1);
    this.renderCharacters();
  }

  triggerCharUpload(index) {
    document.getElementById(`charFileInput_${index}`).click();
  }

  handleCharImageUpload(index, event) {
    const file = event.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (e) => {
      this.characters[index].image_base64 = e.target.result;
      this.renderCharacters();
    };
    reader.readAsDataURL(file);
  }

  updateCharField(index, field, value) {
    this.characters[index][field] = value;
    if (field === 'role_description') this.characters[index].role_description_en = '';
  }

  async generateScript() {
    const prompt = this.el.storyIdeaInput.value.trim();
    if (!prompt) {
      alert(this.lang === "zh" ? "请输入一句话灵感或情境！" : "Please enter a story idea or prompt!");
      return;
    }

    this.isGeneratingScript = true;
    this.el.genScriptBtn.disabled = true;
    this.el.genScriptBtn.innerHTML = `⏳ ${this.t("generating_script")}`;

    try {
      const res = await fetch("/api/script/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt,
          characters: this.characters,
          style: this.el.styleSelect.value,
          language: this.lang,
          api_key: this.apiKey || undefined,
          model: this.getTextModel(),
          platform: this.platform,
          project_id: this.projectId || undefined,
          location: this.location || "global"
        })
      });

      if (!res.ok) {
        throw new Error(`Server returned ${res.status}`);
      }

      this.currentScript = await res.json();
      this.renderStoryboard();
      this.el.scriptReviewCard.style.display = "block";
      this.el.scriptReviewCard.scrollIntoView({ behavior: "smooth" });
    } catch (err) {
      alert(`Error: ${err.message}`);
    } finally {
      this.isGeneratingScript = false;
      this.el.genScriptBtn.disabled = false;
      this.el.genScriptBtn.innerHTML = `⚡ ${this.t("gen_script_btn")}`;
    }
  }

  getKanjiPhase(num, phaseStr) {
    const kanjis = ["起 (Setup)", "承 (Build)", "転 (Twist)", "結 (Punchline)"];
    return kanjis[num - 1] || phaseStr;
  }

  panelBubbles(panel) {
    if (Array.isArray(panel.bubbles)) return panel.bubbles;
    const text = (panel.speech_bubble || '').trim();
    if (!text) return [];
    return text.split('\n').filter(Boolean).map(line => {
      const match = line.match(/^([^：:]{1,24})[：:]\s*(.*)$/);
      return {speaker:match ? match[1].replace(/[（(].*?[）)]/g,'').trim() : '',kind:/内心|心想|心理|thought/i.test(match?.[1] || '') ? 'thought' : 'speech',text:match ? match[2] : line};
    });
  }

  renderStoryboard() {
    if (!this.currentScript?.panels) return;
    this.el.storyboardList.innerHTML = '';
    this.currentScript.panels.forEach((panel, index) => {
      panel.bubbles = this.panelBubbles(panel);
      const panelArt = this.currentComicResult?.panel_artworks?.[index];
      const artHtml = panelArt ? `
        <div class="panel-artwork-bar">
          <img class="panel-thumb" data-panel-thumb="${index}" src="${panelArt}" alt="Panel ${panel.panel_number}">
          <div class="panel-artwork-meta">
            <span class="panel-artwork-note">${this.t('panel_art_hint')}</span>
            <button class="btn btn-sm" type="button" data-reroll-panel="${index}" onclick="app.rerollPanel?.(${index})">${this.t('reroll_panel_btn')}</button>
          </div>
        </div>` : '';
      const card = document.createElement('div');
      card.className = 'panel-card';
      card.innerHTML = `
        <div class="panel-card-header"><div class="panel-badge-group">
          <span class="panel-num-tag">${String(panel.panel_number).padStart(2,'0')}</span>
          <span class="panel-kanji-pill phase-${panel.panel_number}">${this.escapeHtml(this.getKanjiPhase(panel.panel_number,panel.phase))}</span>
        </div><input type="text" class="panel-camera" aria-label="${this.lang === 'zh' ? '镜头' : 'Camera'} ${panel.panel_number}" value="${this.escapeHtml(panel.shot_type || '')}" oninput="app.updatePanelShot(${index}, this.value)"></div>
        ${artHtml}
        <textarea aria-label="${this.lang === 'zh' ? '画面描述' : 'Scene'} ${panel.panel_number}" class="panel-desc-edit" oninput="app.updatePanelDesc(${index}, this.value)">${this.escapeHtml(panel.scene_description)}</textarea>
        <div class="bubble-list">${panel.bubbles.map((bubble,bi) => `
          <div class="bubble-editor">
            <div class="bubble-routing">
              <input class="bubble-speaker" aria-label="${this.lang === 'zh' ? '说话人' : 'Speaker'} ${panel.panel_number}-${bi+1}" list="cast_${index}_${bi}" placeholder="${this.t('bubble_speaker')}" value="${this.escapeHtml(bubble.speaker || '')}" oninput="app.updateBubble(${index},${bi},'speaker',this.value)">
              <datalist id="cast_${index}_${bi}">${this.characters.map(c=>`<option value="${this.escapeHtml(c.name)}"></option>`).join('')}</datalist>
              <select aria-label="${this.lang === 'zh' ? '气泡类型' : 'Bubble type'} ${panel.panel_number}-${bi+1}" onchange="app.updateBubble(${index},${bi},'kind',this.value)">${['speech','thought','whisper','shout'].map(kind=>`<option value="${kind}" ${kind===bubble.kind?'selected':''}>${this.t('bubble_'+kind)}</option>`).join('')}</select>
              <button class="bubble-remove" type="button" aria-label="${this.t('remove_bubble')}" onclick="app.removeBubble(${index},${bi})">×</button>
            </div>
            <textarea class="bubble-text" aria-label="${this.lang === 'zh' ? '台词' : 'Dialogue'} ${panel.panel_number}-${bi+1}" placeholder="${this.t('bubble_text_hint')}" rows="2" oninput="app.updateBubble(${index},${bi},'text',this.value)">${this.escapeHtml(bubble.text)}</textarea>
          </div>`).join('')}</div>
        <div class="bubble-footer">
          <button class="btn btn-sm" type="button" data-add-bubble="${index}" onclick="app.addBubble(${index})" ${panel.bubbles.length>=6?'disabled':''}>${this.t('add_bubble')}</button>
          <input type="text" class="panel-sfx-input" aria-label="${this.lang === 'zh' ? '音效' : 'SFX'} ${panel.panel_number}" placeholder="${this.t('sfx_placeholder')}" value="${this.escapeHtml(panel.sound_effect || '')}" oninput="app.updatePanelSfx(${index}, this.value)">
        </div>`;
      this.el.storyboardList.appendChild(card);
    });
  }

  addBubble(index) {
    const panel=this.currentScript?.panels[index]; if (!panel || (this.pageBusy?.() ?? this.busy?.())) return;
    panel.bubbles=this.panelBubbles(panel); if(panel.bubbles.length>=6)return;
    panel.bubbles.push({speaker:this.characters[0]?.name || '',kind:'speech',text:''});
    panel.speech_bubble=null; this.renderStoryboard(); this.markDirty?.();
  }
  removeBubble(index, bubbleIndex) {
    const panel=this.currentScript?.panels[index]; if(!panel || (this.pageBusy?.() ?? this.busy?.()))return;
    panel.bubbles=this.panelBubbles(panel); panel.bubbles.splice(bubbleIndex,1);
    panel.speech_bubble=null; this.renderStoryboard(); this.markDirty?.();
  }
  updateBubble(index,bubbleIndex,field,value) {
    const panel=this.currentScript?.panels[index]; if(!panel || !['speaker','kind','text'].includes(field))return;
    panel.bubbles=this.panelBubbles(panel); if(!panel.bubbles[bubbleIndex])return;
    panel.bubbles[bubbleIndex][field]=value; panel.speech_bubble=null;
    this.markDirty?.();
  }

  updatePanelShot(idx, val) {
    if (this.currentScript && this.currentScript.panels[idx]) {
      this.currentScript.panels[idx].shot_type = val;
      this.currentScript.panels[idx].shot_type_en = '';
    }
  }

  updatePanelDesc(idx, val) {
    if (this.currentScript && this.currentScript.panels[idx]) {
      this.currentScript.panels[idx].scene_description = val;
      this.currentScript.panels[idx].scene_description_en = '';
    }
  }

  updatePanelDialogue(idx, val) {
    if (this.currentScript && this.currentScript.panels[idx]) {
      this.currentScript.panels[idx].speech_bubble = val;
    }
  }

  updatePanelSfx(idx, val) {
    if (this.currentScript && this.currentScript.panels[idx]) {
      this.currentScript.panels[idx].sound_effect = val;
    }
  }

  async generateComic() {
    if (!this.currentScript) return;

    this.isGeneratingComic = true;
    this.el.genComicBtn.disabled = true;
    this.el.genComicBtn.innerHTML = `💥 ${this.t("generating_comic")}`;

    // Render manga loading state in canvas
    this.el.canvasViewport.innerHTML = `
      <div class="loading-box">
        <div class="manga-spinner"></div>
        <div style="font-family:var(--font-display); font-size:26px; color:var(--banana-gold); letter-spacing:2px; margin-bottom:8px">
          ゴゴゴ... RENDERING原稿 ...ゴゴゴ
        </div>
        <h3 style="font-size:16px; font-weight:900; margin-bottom:6px">
          ${this.lang === "zh" ? "Nano Banana 3 正在爆速作画中！" : "Nano Banana 3 is rendering full spread!"}
        </h3>
        <p style="font-size:12px; color:#D5CEBF; font-weight:600;">
          ${this.lang === "zh" ? "对齐多图角色面部特征 · 4格分镜布局合成 · 矢量对话框一体成形" : "Locking multi-ref facial identity · Synthesizing 4-panel gutters · Rendering integrated speech bubbles"}
        </p>
      </div>
    `;

    try {
      const reqPayload = {
        title: this.currentScript.title || "四格漫画",
        panels: this.currentScript.panels,
        characters: this.characters,
        style: this.el.styleSelect.value,
        layout: this.el.layoutSelect.value,
        api_key: this.apiKey || undefined,
        model: this.selectedModel,
        text_model: this.getTextModel(),
        platform: this.platform,
        project_id: this.projectId || undefined,
        location: this.location || "global"
      };

      const res = await fetch("/api/comic/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(reqPayload)
      });

      if (!res.ok) {
        throw new Error(`Comic generation failed with HTTP ${res.status}`);
      }

      this.currentComicResult = await res.json();
      this.displayComicResult();
    } catch (err) {
      this.el.canvasViewport.innerHTML = `
        <div class="empty-stage-box" style="color:var(--jump-red)">
          <span style="font-family:var(--font-display); font-size:54px; display:block;">WARNING // ERROR</span>
          <h3 style="font-weight:900;">${this.lang === "zh" ? "作画出错了" : "Generation Error"}</h3>
          <p style="font-size:12px; margin-top:8px">${err.message}</p>
        </div>
      `;
    } finally {
      this.isGeneratingComic = false;
      this.el.genComicBtn.disabled = false;
      this.el.genComicBtn.innerHTML = `💥 ${this.t("gen_comic_btn")}`;
    }
  }

  displayComicResult() {
    if (!this.currentComicResult || !this.currentComicResult.image_url) return;

    this.el.canvasViewport.innerHTML = `
      <img src="${this.currentComicResult.image_url}" class="comic-render-image" alt="${this.currentScript.title || 'Comic'}">
    `;

    this.el.downloadBtn.style.display = "inline-flex";
    this.el.copyPromptBtn.style.display = "inline-flex";
    this.el.rerollBtn.style.display = "inline-flex";
  }

  downloadComic() {
    if (!this.currentComicResult || !this.currentComicResult.image_url) return;
    const a = document.createElement("a");
    a.href = this.currentComicResult.image_url;
    a.download = `ShonenBanana_${Date.now()}.png`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  copyPrompt() {
    if (!this.currentComicResult || !this.currentComicResult.revised_prompt) return;
    navigator.clipboard.writeText(this.currentComicResult.revised_prompt);
    alert(this.lang === "zh" ? "全量提示词已复制到剪贴板！" : "Master prompt copied to clipboard!");
  }

  openSettings() {
    this.el.textModelInput.value = this.getTextModel();
    this.el.textModelInput.setCustomValidity('');
    this.el.settingsModal.style.display = "flex";
  }

  closeSettings() {
    this.el.settingsModal.style.display = "none";
  }

  async testKey() {
    const key = this.el.apiKeyInput.value.trim();
    if (!key) {
      this.el.testKeyStatus.innerHTML = `<span style="color:var(--jump-red)">⚠️ Key is empty</span>`;
      return;
    }

    this.el.testKeyStatus.innerHTML = `<span>⏳ Verifying...</span>`;
    try {
      const res = await fetch("/api/auth/validate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          api_key: key,
          platform: this.el.platformSelect.value,
          project_id: this.el.projectIdInput.value.trim() || undefined,
          location: this.el.locationSelect.value || "global"
        })
      });
      const data = await res.json();
      if (data.valid) {
        this.el.testKeyStatus.textContent = `✅ ${data.message}`;
        if (data.active_platform) {
          this.el.platformSelect.value = data.active_platform;
          this.toggleVertexFields();
        }
      } else {
        this.el.testKeyStatus.textContent = `❌ ${data.message || data.detail || "Connection test failed"}`;
      }
    } catch (e) {
      this.el.testKeyStatus.textContent = `❌ Error: ${e.message}`;
    }
  }

  saveSettings() {
    const textModel = this.el.textModelInput.value.trim();
    this.el.textModelInput.setCustomValidity(!textModel || /\s/.test(textModel) ? this.t('text_model_invalid') : '');
    if (!this.el.textModelInput.reportValidity()) return;
    this.apiKey = this.el.apiKeyInput.value.trim();
    this.platform = this.el.platformSelect.value;
    this.selectedModel = this.el.modelSelect.value;
    this.selectedTextModel = textModel;
    this.projectId = this.el.projectIdInput.value.trim();
    this.location = this.el.locationSelect.value;

    localStorage.setItem("koma_api_key", this.apiKey);
    localStorage.setItem("koma_platform", this.platform);
    localStorage.setItem("koma_model", this.selectedModel);
    localStorage.setItem("koma_text_model", this.selectedTextModel);
    localStorage.setItem("koma_project_id", this.projectId);
    localStorage.setItem("koma_location", this.location);

    this.updateTextModelStatus();
    alert(this.t("settings_saved"));
    this.closeSettings();
  }

  bindEvents() {
    this.el.langBtn.addEventListener("click", () => this.toggleLanguage());
    this.el.settingsBtn.addEventListener("click", () => this.openSettings());
    this.el.closeModalBtn.addEventListener("click", () => this.closeSettings());
    this.el.saveModalBtn.addEventListener("click", () => this.saveSettings());
    this.el.platformSelect.addEventListener("change", () => this.toggleVertexFields());
    this.el.testKeyBtn.addEventListener("click", () => this.testKey());
    this.el.textModelInput.addEventListener('input', () => this.el.textModelInput.setCustomValidity(''));
    this.el.apiKeyInput.addEventListener("input", () => {
      this.el.testKeyStatus.textContent = "";
    });

    this.el.addCharBtn.addEventListener("click", () => this.addCharacter());
    this.el.genScriptBtn.addEventListener("click", () => this.generateScript());
    this.el.genComicBtn.addEventListener("click", () => this.generateComic());

    this.el.downloadBtn.addEventListener("click", () => this.downloadComic());
    this.el.copyPromptBtn.addEventListener("click", () => this.copyPrompt());
    this.el.rerollBtn.addEventListener("click", () => this.generateComic());

    // Close modal on click outside
    this.el.settingsModal.addEventListener("click", (e) => {
      if (e.target === this.el.settingsModal) {
        this.closeSettings();
      }
    });
  }
}

// Global instance
window.app = null;
window.addEventListener("DOMContentLoaded", () => {
  window.app = new (window.SeriesStudioApp || ComicStudioApp)();
});
