const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
let extension;
const tasks = [];
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../web/image_inputs.js'), 'utf8').replace(/^import .*;\r?\n/, ''), {
  app: { registerExtension(value) { extension = value; } },
  queueMicrotask(fn) { tasks.push(fn); },
});
class Node {
  constructor() {
    this.inputs = [{name:'vae',link:1},{name:'images',link:2},
      ...Array.from({length:63}, (_,i)=>({name:`image_${i+2}`,link:null})),
      {name:'name',link:3}];
    this.size = [300,1000];
  }
  addInput(name,type) { this.inputs.push({name,type,link:null}); }
  removeInput(index) {
    assert.equal(this.inputs[index].link,null);
    this.inputs.splice(index,1);
    this.onConnectionsChange();
  }
  computeSize() { return [200,100+20*this.inputs.length]; }
  setSize(size) { this.size=size; }
  setDirtyCanvas() {}
}
function flush() { while(tasks.length) tasks.shift()(); }
extension.beforeRegisterNodeDef(Node,{name:'BExplainsH3EncodeImages'});
const n=new Node(); n.onNodeCreated(); flush();
assert.deepEqual(n.inputs.map(i=>i.name),['vae','images','image_2','name']);
assert.equal(n.inputs[1].label,'image');
n.inputs[2].link=4; n.onConnectionsChange(); flush();
assert.equal(n.inputs.at(-1).name,'image_3');
n.inputs.at(-1).link=5; n.onConnectionsChange(); flush();
n.inputs[2].link=null; n.onConnectionsChange(); flush();
assert.equal(n.inputs.find(i=>i.name==='image_3').link,5);
assert.equal(n.inputs.find(i=>i.name==='name').link,3);
const restored=new Node(); restored.onNodeCreated();
restored.inputs=JSON.parse(JSON.stringify(n.inputs)); restored.onConfigure(); flush();
assert.deepEqual(restored.inputs,n.inputs);
// Old workflows contain only the original sockets and converted widgets.
const old=new Node(); old.onNodeCreated();
old.inputs=[{name:'vae',link:1},{name:'images',link:2},{name:'name',link:3}];
old.onConfigure(); flush();
assert.deepEqual(old.inputs.map(i=>i.name),['vae','images','name','image_2']);
const full=new Node(); full.inputs.forEach((i,index)=>{i.link=index;});
full.onConfigure(); flush();
assert.equal(full.inputs.filter(i=>i.name==='images'||i.name.startsWith('image_')).length,64);
console.log('Image input growth, workflow restoration, legacy inputs, unrelated sockets and 64-input limit passed.');
