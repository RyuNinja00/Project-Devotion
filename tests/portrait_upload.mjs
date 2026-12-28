// Neutral real event-handler fixture for a confirmed local portrait upload.
// No image generation, provider connection, hardware or private files.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
const src=readFileSync(new URL("../static/events.js",import.meta.url),"utf8");
function fixture(){
  const handlers={},posts=[],opened=[],notices=[],errors=[];
  const file={name:"portrait.png",size:123,type:"image/png"};
  const form={dataset:{resident:"elena"},inert:false,getAttribute:()=>"upload"};
  let current=form,decodeRelease,readRelease,sendRelease,holdRead=false,holdSend=false,failSend=false,resolvePost;
  const modal={open:true};
  const ctx=vm.createContext({
    document:{addEventListener:(name,fn)=>handlers[name]=fn},
    $:id=>id==="#upload"?current:null,
    modal,who:"elena",s:{},sessionEpoch:1,
    Image:class {decode(){return new Promise(resolve=>decodeRelease=resolve)}},
    URL:{createObjectURL:()=>"blob:fixture",revokeObjectURL:()=>{}},
    act:async(op,data,paint)=>{
      posts.push({op,data:JSON.parse(JSON.stringify(data)),paint});
      resolvePost?.();
      if(holdSend)await new Promise(resolve=>sendRelease=resolve);
      if(failSend)throw Error("response lost");
      return "portrait-id";
    },
    photo:id=>opened.push(id),toast:text=>notices.push(text),render:()=>{},
    console,
  });
  vm.runInContext(src.replace(/\nboot\(\);\s*$/,""),ctx);
  ctx.form=form;ctx.values={file,confirmed:true};
  ctx.asData=()=>holdRead?new Promise(resolve=>readRelease=resolve):Promise.resolve("fixture-bytes");
  ctx.userError=e=>errors.push(e.message);ctx.dataOf=()=>({...ctx.values});
  return {posts,opened,notices,errors,form,ctx,
    begin:()=>handlers.submit({preventDefault(){},target:form}),
    decode:()=>decodeRelease(),read:()=>readRelease("fixture-bytes"),
    holdRead:()=>{holdRead=true;},holdSend:()=>{holdSend=true;},release:()=>sendRelease(),
    failSend:()=>{failSend=true;},
    waitForPost:()=>posts.length?Promise.resolve():new Promise(resolve=>resolvePost=resolve),
    leave:()=>{modal.open=false;current=null;ctx.who="jade";},
    signOut:()=>{ctx.sessionEpoch++;modal.open=false;current=null;ctx.s=null;},
    async tick(){await Promise.resolve();await Promise.resolve();await Promise.resolve();}
  };
}
test("closing import and switching resident during decode never submits to the next resident",async()=>{
  const f=fixture();const p=f.begin();
  f.leave();f.decode();await p;
  assert.deepEqual(f.posts,[]);
  assert.deepEqual(f.opened,[]);
});
test("normal confirmed upload uses the resident captured by the import form",async()=>{
  const f=fixture();const p=f.begin();f.decode();await p;
  assert.equal(f.posts.length,1);assert.equal(f.posts[0].data.id,"elena");
  assert.deepEqual(f.opened,["portrait-id"]);
});
test("closing during base64 conversion cancels before the write",async()=>{
  const f=fixture();f.holdRead();const p=f.begin();f.decode();await f.tick();
  f.leave();f.read();await p;assert.equal(f.posts.length,0);
});
test("a committed upload acknowledgement cannot open another resident's gallery",async()=>{
  const f=fixture();f.holdSend();const p=f.begin();f.decode();await f.waitForPost();
  assert.equal(f.posts[0].data.id,"elena");f.leave();f.release();await p;
  assert.equal(f.posts.length,1);assert.deepEqual(f.opened,[]);assert.match(f.notices[0],/original resident/);
});
test("a lost response is reported without replay or changing the destination view",async()=>{
  const f=fixture();f.holdSend();f.failSend();const p=f.begin();f.decode();await f.waitForPost();
  f.leave();f.release();await p;assert.equal(f.posts.length,1);
  assert.equal(f.opened.length,0);assert.match(f.notices[0],/before retrying/);
});
test("an unconfirmed file never gets read or uploaded",async()=>{
  const f=fixture();f.ctx.values.confirmed=false;await f.begin();
  assert.equal(f.posts.length,0);assert.match(f.errors[0],/Confirm permission/);
});
test("sign-out while decoding prevents an obsolete upload",async()=>{
  const f=fixture();const p=f.begin();f.signOut();f.decode();await p;
  assert.equal(f.posts.length,0);assert.equal(f.notices.length,0);
});
