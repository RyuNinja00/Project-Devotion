// Neutral deferred review and save fixtures, using the actual companion handler.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
const src = readFileSync(new URL("../marinara/extension.js", import.meta.url), "utf8");
const slice = (start, end) => src.slice(src.indexOf(start), src.indexOf(end));
function fixture() {
  const calls = [], waits = [], listeners = {};
  let activeId = "study", getGate;
  const field = {value:""};
  const link = {chat:"study", resident:"r", estate:"fixture"};
  const ctx = vm.createContext({
    active: () => activeId, assertChat: id => { if (activeId !== id) throw Error("Chat changed"); },
    getChat: () => getGate || Promise.resolve({id:"study", mode:"roleplay"}),
    binding: id => id === "study" ? link : null,
    pick: id => id === "r" ? {id:"r", name:"Resident"} : null,
    confirm: () => true, closed:false, world:{estate:"fixture"}, conn:{}, where:"study",
    note:"", launch:{}, backgroundIndex:0, backgrounds:[], lastSync:"",autoError:"",toast6:"",
    panel:{isConnected:true, addEventListener:(name, fn)=>listeners[name]=fn},
    field6: key => key === "note" ? field : null,
    readReply: () => new Promise(resolve=>waits.push(resolve)),
    readTrackers: () => new Promise(resolve=>waits.push(resolve)),
    request6: (op, data) => { calls.push({op, text:data.text}); return new Promise(resolve=>waits.push(resolve)); },
  });
  vm.runInContext((src.includes("let noteRevision") ? slice("let noteRevision", "const escapeText") : "") +
    slice("function resetTools()", "function readConn") +
    slice("async function handleChat(", "async function command6(") +
    slice('panel.addEventListener("input"', 'panel.addEventListener("click"'), ctx);
  const evalJS = expr => vm.runInContext(expr,ctx);
  return { calls, waits, edit(text){field.value=text;listeners.input({target:field});},
    draft:()=>evalJS("note"),
    begin: async cmd => {
      const out = Promise.resolve(evalJS(`handleChat("${cmd}","study")`)).then(value=>({value}),error=>({error:error.message}));
      await Promise.resolve(); await Promise.resolve();
      return {out};
    },
    switchAwayBack(){evalJS("resetTools()"); activeId="other"; activeId="study"; evalJS("resetTools()");},
    replaceConn(){evalJS("conn = {}");},
    remount(){evalJS("panelEpoch++");},
    gateChat(){let finish;getGate=new Promise(resolve=>finish=resolve);
      return ()=>finish({id:"study",mode:"roleplay"});},
  };
}
test("late excerpt must not overwrite a newly edited draft", async()=>{
  const f=fixture();f.edit("original");const {out}=await f.begin("reply");
  f.edit("new text");f.waits[0]("fetched text");await out;
  assert.equal(f.draft(),"new text");
});
test("late tracker read cannot resurrect text after an observed chat switch", async()=>{
  const f=fixture();const {out}=await f.begin("facts");
  f.switchAwayBack();f.waits[0]("old tracker");await out;
  assert.equal(f.draft(),"");
});
test("late read from replaced connection is discarded", async()=>{
  const f=fixture();const {out}=await f.begin("reply");
  f.replaceConn();f.waits[0]("old connection");await out;
  assert.equal(f.draft(),"");
});
test("acknowledged save clears only its exact draft version", async()=>{
  const f=fixture();f.edit("approved");const {out}=await f.begin("memory");
  assert.deepEqual(f.calls,[{op:"memory",text:"approved"}]);
  f.edit("new text");f.edit("approved");f.waits[0]();await out;
  assert.equal(f.draft(),"approved");
});
test("ordinary excerpt stays local until explicitly saved", async()=>{
  const f=fixture();const {out}=await f.begin("reply");f.waits[0]("review");await out;
  assert.equal(f.draft(),"review");assert.equal(f.calls.length,0);
  const saved=await f.begin("memory");f.waits[1]();await saved.out;
  assert.deepEqual(f.calls,[{op:"memory",text:"review"}]);assert.equal(f.draft(),"");
});

test("a pending read cannot populate a closed and reopened panel", async()=>{
  const f=fixture();const {out}=await f.begin("reply");
  f.remount();f.waits[0]("old view");await out;
  assert.equal(f.draft(),"");
});
test("editing before the initial chat check returns requires a fresh explicit save", async()=>{
  const f=fixture();f.edit("approved");const release=f.gateChat();
  const {out}=await f.begin("memory");f.edit("new unapproved");
  release();const result=await out;
  assert.match(result.error,/Review changed/);assert.equal(f.calls.length,0);
  assert.equal(f.draft(),"new unapproved");
});
test("an acknowledged save clears its exact unchanged draft after remount", async()=>{
  const f=fixture();f.edit("approved");const {out}=await f.begin("memory");
  f.remount();f.waits[0]();await out;
  assert.equal(f.draft(),"");assert.equal(f.calls.length,1);
});
