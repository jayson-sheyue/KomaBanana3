const {test}=require('node:test');
const assert=require('node:assert/strict');
const {clampRegion,regionFromPoints,valid}=require('../static/face-anchor.js');
test('face crop coordinates remain inside the original image and reject accidental clicks',()=>{
 assert.deepEqual(clampRegion({x:-10,y:20,width:300,height:300},120,100),{x:0,y:20,width:120,height:80});
 assert.equal(valid({width:0,height:0}),false);
 assert.equal(valid({width:15,height:80}),false);
 assert.equal(valid({width:16,height:16}),true);
});
test('dragging from either corner selects exactly the same face region',()=>{
 const a={x:20,y:15},b={x:75,y:90};
 assert.deepEqual(regionFromPoints(a,b,120,120),{x:20,y:15,width:55,height:75});
 assert.deepEqual(regionFromPoints(b,a,120,120),regionFromPoints(a,b,120,120));
});
