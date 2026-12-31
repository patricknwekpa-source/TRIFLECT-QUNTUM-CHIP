// Offline interaction smoke test. Small DOM doubles, no browser dependency.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2]||'results/twin/index.html','utf8');
const nodes={},shapes=[];
class Element{
 constructor(){this.children=[];this.value='';this.attributes={}}
 set innerHTML(s){this.children=[];this.html=s}
 insertAdjacentHTML(_,s){this.html+=s}
 append(child){this.children.push(child)}
 add(child){this.append(child)}
 setAttribute(k,v){this.attributes[k]=v}
}
for(const m of html.matchAll(/<[^>]+ id="(\w+)"[^>]*>/g)){
 const e=nodes[m[1]]=new Element();
 e.defaultValue=e.value=m[0].match(/value="([^"]+)"/)?.[1]||'';
 e.defaultChecked=e.checked=m[0].includes(' checked');
}
for(const m of html.matchAll(/<select id="(\w+)">(.+?)<\/select>/g)){
 const items=[...m[2].matchAll(/value="([^"]+)"( selected)?/g)];
 nodes[m[1]].value=(items.find(x=>x[2])||items[0])[1];
}
const inputs=['yaw','tilt','spread','zoom','guide','actuator','diamond'].map(id=>nodes[id]);
let path;
const ctx={
 scale(){},beginPath(){path=[]},closePath(){},stroke(){},
 lineTo(x,y){assert.ok(Number.isFinite(x)&&Number.isFinite(y));path.push([x,y])},
 fill(){shapes.push([this.fillStyle,path])}
};
Object.assign(nodes.view,{clientWidth:980,clientHeight:406,getContext:()=>ctx});
const document={getElementById:id=>nodes[id],createElement:()=>new Element(),querySelectorAll:()=>inputs};
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{
 document,devicePixelRatio:1,window:{},Option:class{}
},{timeout:3000});
assert.ok(shapes.length>300);
if(process.argv[3])fs.writeFileSync(process.argv[3],JSON.stringify(shapes));
assert.equal(nodes.matrix.children.length,9);
assert.match(nodes.metrics.html,/95\.08%/);
nodes.matrix.children[1].onclick();
assert.match(nodes.metrics.html,/99\.55%/);
assert.match(nodes.range.html,/504 \/ 512/);
nodes.arm.value='.5';nodes.arm.onchange();
assert.match(nodes.range.html,/>0 \/ 512/);
nodes.excite.selectedIndex=1;nodes.excite.onchange();
assert.match(nodes.emission.html,/6\.288e-8/);
for(const e of inputs)e.checked=false;
shapes.length=0;nodes.guide.oninput();assert.equal(shapes.length,0);
nodes.reset.onclick();assert.ok(shapes.length>300);
console.log('3D coordinates, layer reset, condition matrix, thermal trials and emission selectors passed');
