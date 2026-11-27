// Mini-driver CDP (dev): node tools/cdp.mjs <script.mjs>  — script exporta default async (p)=>{} com p.goto/p.eval/p.shot/p.size
import {spawn} from 'node:child_process';import fs from 'node:fs';import os from 'node:os';import path from 'node:path';
const CH=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync);
const port=9300+Math.floor(Math.random()*500),prof=fs.mkdtempSync(path.join(os.tmpdir(),'cdp'));
const ch=spawn(CH,['--headless=new','--disable-gpu','--hide-scrollbars','--no-first-run','--user-data-dir='+prof,'--remote-debugging-port='+port,'about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let tg;for(let i=0;i<50;i++){try{tg=(await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t=>t.type==='page');if(tg)break}catch{}await sleep(200)}
const ws=new WebSocket(tg.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
let id=0;const pend={},logs=[];
ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id&&pend[m.id]){pend[m.id](m);delete pend[m.id]}else if(m.method==='Runtime.exceptionThrown')logs.push('EXC '+m.params.exceptionDetails.text+' '+(m.params.exceptionDetails.exception?.description||'').slice(0,200));else if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')logs.push('ERR '+m.params.args.map(a=>a.value||a.description).join(' ').slice(0,200))};
const send=(method,params={})=>new Promise(r=>{pend[++id]=r;ws.send(JSON.stringify({id,method,params}))});
await send('Runtime.enable');await send('Page.enable');
const p={
  async size(w,h,theme){await send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:w<500});if(theme)await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:theme}]})},
  async goto(u,ms=1500){await send('Page.navigate',{url:u});await sleep(ms)},
  async eval(js){const r=await send('Runtime.evaluate',{expression:js,awaitPromise:true,returnByValue:true});if(r.result.exceptionDetails)return 'EXC:'+JSON.stringify(r.result.exceptionDetails.exception?.description||r.result.exceptionDetails.text);return r.result.result.value},
  async shot(f){const r=await send('Page.captureScreenshot',{format:'png'});fs.writeFileSync(f,Buffer.from(r.result.data,'base64'))},
  sleep,logs};
try{await (await import('file:///'+path.resolve(process.argv[2]).replace(/\\/g,'/'))).default(p)}catch(e){console.log('SCRIPT ERR',e)}
console.log('LOGS',logs);ws.close();ch.kill();
