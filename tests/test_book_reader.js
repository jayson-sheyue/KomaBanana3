const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {execFileSync}=require('node:child_process');
// Synthetic artwork only; this test never reads the user's exported book.
const html=execFileSync('python3',['-c',`
from app.series_store import SeriesProject
from app.publishing import export_book,BookRequest,png_url
from PIL import Image
img=png_url(Image.new('RGB',(4,6),'red'))
def page(i,c):return dict(id=str(i),chapter_id=c,title='Page '+str(i),renders=[dict(id='v',result=dict(image_url=img,revised_prompt='private'))],selected_render_id='v')
p=SeriesProject(name='Reader test',chapters=[dict(id='a',title='A'),dict(id='b',title='B')],episodes=[page(1,'a'),page(2,'a'),page(3,'b')])
print(export_book(p,BookRequest(chapter_ids=['a','b'])))
`],{encoding:'utf8'});
function reader(){
 const nodes={};let keyHandler;
 const element=tag=>({tag,children:[],options:[],hidden:false,append(...children){this.children.push(...children);},add(option){this.options.push(option);},scrollIntoView(){this.scrolled=true;}});
 for(const id of ['pages','mode','chapters','counter','prev','next'])nodes[id]=element(id);
 nodes.bookData={textContent:html.match(/id="bookData">([\s\S]*?)<\/script>/)[1]};
 const document={body:{},activeElement:{tagName:'BODY'},getElementById:id=>nodes[id],createElement:element,addEventListener:(event,fn)=>{if(event==='keydown')keyHandler=fn;}};
 const scope={document,window:{scrollTo(){}},Option:class{constructor(label,value){this.label=label;this.value=value;}},IntersectionObserver:class{observe(){}},JSON};
 vm.createContext(scope);vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],scope);
 return {nodes,document,key:event=>keyHandler(event)};
}
test('exported reader flips pages and preserves correct boundaries',()=>{
 const {nodes}=reader();assert.equal(nodes.counter.textContent,'1 / 3');assert.equal(nodes.prev.disabled,true);
 nodes.next.onclick();assert.equal(nodes.counter.textContent,'2 / 3');assert.equal(nodes.pages.children[1].hidden,false);assert.equal(nodes.pages.children[0].hidden,true);
 nodes.next.onclick();assert.equal(nodes.next.disabled,true);nodes.prev.onclick();assert.equal(nodes.counter.textContent,'2 / 3');
});
test('exported reader switches scroll mode and jumps to a chapter',()=>{
 const {nodes}=reader();nodes.mode.value='scroll';nodes.mode.onchange();assert.ok(nodes.pages.children.every(f=>!f.hidden));
 nodes.chapters.value='2';nodes.chapters.onchange();assert.equal(nodes.counter.textContent,'3 / 3');assert.equal(nodes.pages.children[2].scrolled,true);
 nodes.mode.value='paged';nodes.mode.onchange();assert.equal(nodes.pages.children.filter(f=>!f.hidden).length,1);
});
test('reader arrow shortcuts do not steal input or select navigation',()=>{
 const {nodes,document,key}=reader();document.activeElement.tagName='SELECT';key({key:'ArrowRight',preventDefault(){}});assert.equal(nodes.counter.textContent,'1 / 3');
 document.activeElement.tagName='BODY';key({key:'ArrowRight',preventDefault(){}});assert.equal(nodes.counter.textContent,'2 / 3');
});
