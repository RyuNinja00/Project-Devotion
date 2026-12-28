// Neutral fetch/render contracts: acknowledged state is distinct from painted UI.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {test} from "node:test";
import vm from "node:vm";
const source = name => readFileSync(new URL("../"+name,import.meta.url),"utf8");
function appFixture() {
  const calls=[],painted=[],element={open:false,innerHTML:""};
  const doc={activeElement:null,querySelector:q=>q==="main form.dirty"?null:q==="#message"?null:element};
  const ctx=vm.createContext({document:doc,console,painted,
    leaveHandy:()=>{},clearLab:()=>{},disconnectBridge:()=>{},scenePicks:{},
    openLetters:()=>[],fetch:(url,opts)=>new Promise(resolve=>calls.push({url,opts,resolve}))});
  vm.runInContext(source("static/main.js"),ctx);
  const run=e=>vm.runInContext(e,ctx);
  run('render=()=>{lastRev=s?.revision;painted.push(lastRev);};s={revision:1,jobs:[],paused:false};render();');
  const respond=(body,status=200)=>calls.at(-1).resolve({ok:status===200,status,json:async()=>body});
  const state=(revision,paused=false)=>({revision,jobs:[],paused,agency:{run:{state:"Idle"}}});
  return {run,calls,painted,doc,modal:element,respond,state,
    async mutate(){const p=run('act("checkpoint",{},false)');respond({state:state(2)});await p;},
    async unchanged(){const p=run("refresh()");respond({unchanged:true});await p;},
  };
}
test("unchanged poll catches up a deferred action's unpainted revision",async()=>{
  const f=appFixture();await f.mutate();assert.deepEqual(f.painted,[1]);
  await f.unchanged();assert.deepEqual(f.painted,[1,2]);
  await f.unchanged();assert.deepEqual(f.painted,[1,2]);
  assert.equal(f.calls.at(-1).opts.headers["X-Revision"],"2");
});
test("deferred catch-up waits until the modal closes and dirty form is clear",async()=>{
  const f=appFixture();await f.mutate();f.modal.open=true;await f.unchanged();
  assert.deepEqual(f.painted,[1]);f.modal.open=false;
  f.doc.activeElement={tagName:"INPUT"};await f.unchanged();assert.deepEqual(f.painted,[1]);
  f.doc.activeElement=null;await f.unchanged();assert.deepEqual(f.painted,[1,2]);
});
test("a stale unchanged response cannot repaint a different page during a save",async()=>{
  const f=appFixture();await f.mutate();
  const p=f.run("refresh()");f.run('page="Residents"');f.respond({unchanged:true});await p;
  assert.deepEqual(f.painted,[1]);
  f.run("busy=true");await f.unchanged();assert.deepEqual(f.painted,[1]);
  f.run("busy=false");await f.unchanged();assert.deepEqual(f.painted,[1,2]);
});
test("explicit force can catch up a deferred view without a second state body",async()=>{
  const f=appFixture();await f.mutate();const p=f.run("refresh(true)");f.respond({unchanged:true});await p;
  assert.deepEqual(f.painted,[1,2]);
});
function bridgeFixture() {
  const src=source("marinara/extension.js");
  const body=src.slice(src.indexOf("async function refresh6()"),src.indexOf("const cleanup6"));
  const doc={hidden:false,activeElement:null};
  const panel={contains:el=>!!el};
  const painted=[],notices=[];
  const ctx=vm.createContext({document:doc,panel,Date,painted,notices,
    active:()=>"study",binding:()=>null,launch:{},
    request6:async()=>{},console});
  vm.runInContext('let closed=false,busy6=false,conn={},nextRead=0,where="study",world={revision:1},failures=0,paintedRevision=1,autoError="",toast6=""; const notify6=t=>{toast6=t;notices.push(t)}; const paint=()=>{paintedRevision=world.revision;painted.push(paintedRevision)};'+body,ctx);
  const run=e=>vm.runInContext(e,ctx);
  return {run,painted,notices,doc,ctx,
    async tick(revision){
      ctx.request6=async()=>run("world={revision:"+revision+"}");
      await run("refresh6()");
    }
  };
}
test("companion retries painting a revision deferred while its field was focused",async()=>{
  const f=bridgeFixture();f.doc.activeElement={tagName:"TEXTAREA"};await f.tick(2);
  assert.deepEqual(f.painted,[]);assert.equal(f.notices.length,1);
  await f.tick(2);assert.deepEqual(f.painted,[]);assert.equal(f.notices.length,1);
  f.doc.activeElement=null;await f.tick(2);assert.deepEqual(f.painted,[2]);
  assert.equal(f.run("toast6"),"");
  await f.tick(2);assert.deepEqual(f.painted,[2]);
});

test("unpainted cache stays deferred while a main form remains dirty",async()=>{
  const f=appFixture();await f.mutate();
  const query=f.doc.querySelector;f.doc.querySelector=q=>q==="main form.dirty"?{}:query(q);
  await f.unchanged();assert.deepEqual(f.painted,[1]);
  f.doc.querySelector=query;await f.unchanged();assert.deepEqual(f.painted,[1,2]);
});
test("existing live-view repaint guard still defers a normal poll",async()=>{
  const f=appFixture();await f.mutate();f.run('page="Handy"');await f.unchanged();
  assert.deepEqual(f.painted,[1]);f.run('page="Estate"');await f.unchanged();
  assert.deepEqual(f.painted,[1,2]);
});
test("stale poll snapshots do not paint or lower cached state",async()=>{
  const f=appFixture();await f.mutate();const p=f.run("refresh(true)");
  f.respond({state:f.state(1)});await p;assert.deepEqual(f.painted,[1]);
  assert.equal(f.run("s.revision"),2);await f.unchanged();assert.deepEqual(f.painted,[1,2]);
});
