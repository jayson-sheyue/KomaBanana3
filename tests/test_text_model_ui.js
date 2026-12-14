const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
function setup(){
 const values=new Map(),status={textContent:''};
 const scope={window:{addEventListener(){}},localStorage:{getItem:key=>values.get(key)||null,setItem:(key,value)=>values.set(key,value)},document:{getElementById:id=>id==='textModelStatus'?status:null},alert(){}};
 vm.createContext(scope);vm.runInContext(fs.readFileSync('static/app.js','utf8')+'\nthis.ModelSettingsApp=ComicStudioApp;',scope);
 const a=Object.create(scope.ModelSettingsApp.prototype),input={value:'',error:'',setCustomValidity(value){this.error=value;},reportValidity(){return !this.error;}};
 Object.assign(a,{lang:'zh',selectedTextModel:'gemini-2.5-flash',selectedModel:'image-fixture',el:{textModelInput:input,settingsModal:{style:{}},apiKeyInput:{value:''},platformSelect:{value:'gemini_api'},modelSelect:{value:'image-fixture'},projectIdInput:{value:''},locationSelect:{value:'global'}}});
 return {a,input,scope,values,status};
}
test('custom text model persists and hydrates separately from the image model',()=>{
 const {a,input,scope,values,status}=setup();input.value='  publishers/google/models/custom-text-test  ';a.saveSettings();
 assert.equal(a.getTextModel(),'publishers/google/models/custom-text-test');assert.equal(values.get('koma_text_model'),a.getTextModel());assert.equal(values.get('koma_model'),'image-fixture');assert.match(status.textContent,/custom-text-test/);
 const hydrated=vm.runInContext('new (class extends ModelSettingsApp {initElements(){} applyLanguage(){} bindEvents(){} loadPresets(){} renderCharacters(){}})()',scope);
 assert.equal(hydrated.getTextModel(),'publishers/google/models/custom-text-test');assert.equal(hydrated.selectedModel,'image-fixture');
});
test('legacy settings default visibly to the existing text model',()=>{
 const {scope}=setup();const a=vm.runInContext('new (class extends ModelSettingsApp {initElements(){} applyLanguage(){} bindEvents(){} loadPresets(){} renderCharacters(){}})()',scope);assert.equal(a.getTextModel(),'gemini-2.5-flash');
});
test('empty or malformed IDs cannot overwrite previously saved settings',()=>{
 for(const invalid of ['','   ','gemini model']){const {a,input,values}=setup();input.value=invalid;a.saveSettings();assert.equal(values.size,0);assert.equal(a.getTextModel(),'gemini-2.5-flash');assert.match(input.error,/模型 ID/);}
});
test('closing without saving retains the applied model and reopening restores it',()=>{
 const {a,input}=setup();a.openSettings();input.value='unsaved-custom';a.closeSettings();assert.equal(a.getTextModel(),'gemini-2.5-flash');a.openSettings();assert.equal(input.value,'gemini-2.5-flash');
});
