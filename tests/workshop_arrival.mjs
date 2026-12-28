// Neutral DOM-contract fixtures exercising the actual profile form and handler.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {test} from "node:test";
import vm from "node:vm";
const src = name => readFileSync(new URL("../static/"+name,import.meta.url),"utf8");
const section = (s,a,b) => s.slice(s.indexOf(a),s.indexOf(b));
function fixture(existing = "") {
  const calls=[], destinations=[], notices=[];
  let current, release, fail=false, hold=false, finish;
  const file={name:"portrait.png",size:100,type:"image/png"};
  const modal={open:true};
  const form={dataset:{resident:existing},inert:false, values:{name:"Morgan",age:34,
    arrivalFile:file,arrivalConfirmed:true,openPortraitSetup:true,"sk-0":10}};
  current=form;
  const ctx=vm.createContext({
    $:()=>current,modal,sessionEpoch:1,s:{disciplines:{Planning:"Planning"}},
    dataOf:f=>({...f.values}),readPortrait:()=>new Promise(r=>release=r),
    act:async(action,data,paint)=>{calls.push({action,data:JSON.parse(JSON.stringify(data)),paint});
      if(hold)await new Promise(resolve=>finish=resolve);
      if(fail)throw Error("transport interrupted"); return "new-id";},
    go:(page,id)=>destinations.push({page,id}),toast:t=>notices.push(t),
  });
  vm.runInContext(section(src("workshop.js"),"function makerData(","function authorStatus(")+
    section(src("events.js"),"async function submitResident(","function userError("),ctx);
  return {form,file,calls,destinations,notices,ctx,
    data:()=>{ctx.form=form;return vm.runInContext("makerData(form)",ctx);},
    begin:(args={},setup=true)=>{ctx.form=form;ctx.args={...form.values,...args};ctx.setup=setup;
      return vm.runInContext("submitResident(form,args,setup)",ctx);},
    release:()=>release("encoded-fixture"),close:()=>{current={};modal.open=false;},
    fail:()=>{fail=true;},gate:()=>{hold=true;},finish:()=>finish(),
  };
}
test("draft serialization never includes a selected file or portrait approval",()=>{
  const f=fixture();const d=f.data();
  for(const key of ["arrivalFile","arrivalConfirmed","openPortraitSetup"])assert.ok(!(key in d));
  assert.equal(d.name,"Morgan");assert.equal(d.skills.Planning,10);
});
test("one explicit move-in carries the portrait atomically and opens setup",async()=>{
  const f=fixture();const p=f.begin();assert.equal(f.form.inert,true);assert.equal(f.calls.length,0);
  f.release();await p;assert.equal(f.calls.length,1);
  assert.deepEqual(f.calls[0].data.arrivalPortrait,{confirmed:true,label:"portrait.png",data:"encoded-fixture"});
  assert.deepEqual(f.destinations,[{page:"Studio",id:"new-id"}]);assert.equal(f.form.inert,false);
});
test("selected portrait requires separate permission before any request",async()=>{
  const f=fixture();await assert.rejects(f.begin({arrivalConfirmed:false}),/Confirm permission/);
  assert.equal(f.calls.length,0);assert.equal(f.form.inert,false);
});
test("closed form cannot submit a late file read",async()=>{
  const f=fixture();const p=f.begin();f.close();f.release();await p;
  assert.equal(f.calls.length,0);assert.equal(f.destinations.length,0);
});
test("manual creation without a file can go directly to first portrait setup",async()=>{
  const f=fixture();await f.begin({arrivalFile:{size:0}});
  assert.equal(f.calls.length,1);assert.ok(!("arrivalPortrait" in f.calls[0].data));
  assert.deepEqual(f.destinations,[{page:"Studio",id:"new-id"}]);
});
test("ordinary edit returns to resident rather than submitting any arrival data",async()=>{
  const f=fixture("existing-id");await f.begin();
  assert.equal(f.calls[0].data.id,"existing-id");
  assert.ok(!("arrivalPortrait" in f.calls[0].data));
  assert.deepEqual(f.destinations,[{page:"Residents",id:"new-id"}]);
});
test("lost mutation response never causes a retry or navigation",async()=>{
  const f=fixture();f.fail();const p=f.begin();f.release();
  await assert.rejects(p,/transport interrupted/);
  assert.equal(f.calls.length,1);assert.equal(f.destinations.length,0);
  assert.equal(f.form.inert,false);
});

test("late acknowledged save respects navigation and reports the committed profile",async()=>{
  const f=fixture();f.gate();const p=f.begin({arrivalFile:{size:0}});
  assert.equal(f.calls.length,1);f.close();f.finish();await p;
  assert.equal(f.destinations.length,0);assert.match(f.notices[0],/Profile saved/);
});
test("late ambiguous save advises inspection without replaying or reopening the form",async()=>{
  const f=fixture();f.gate();f.fail();const p=f.begin({arrivalFile:{size:0}});
  f.close();f.finish();await p;assert.equal(f.calls.length,1);
  assert.equal(f.destinations.length,0);assert.match(f.notices[0],/Check Residents/);
});
