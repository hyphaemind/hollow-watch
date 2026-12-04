import path from 'node:path';import {pathToFileURL,fileURLToPath} from 'node:url';import {readFileSync,writeFileSync} from 'node:fs';import assert from 'node:assert/strict';
const [dir,mode='all']=process.argv.slice(2); const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'); const {chromium}=await import(pathToFileURL(path.join(root,'frontend/greybox/node_modules/playwright-core/index.mjs')));
const expected=JSON.parse(readFileSync(path.join(root,'mock/outcomes.json'))).cases;
const browser=await chromium.launch({executablePath:process.env.HW_BROWSER || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--use-angle=swiftshader','--enable-unsafe-swiftshader'],headless:true});
try{for(const [aspect,w,h] of [['desktop',1280,720],['vertical',360,640]]){
 const ctx=await browser.newContext({viewport:{width:w,height:h},offline:true,deviceScaleFactor:1,reducedMotion:'reduce'});const p=await ctx.newPage();const errs=[],network=[],runs=[];
 p.on('pageerror',e=>errs.push(String(e)));p.on('console',x=>{if(x.type()==='error')errs.push(x.text())});p.on('request',r=>{if(/^https?:/.test(r.url())) network.push(r.url())});
 await p.clock.install({time:new Date('2026-01-01T12:00:00Z')});await p.clock.pauseAt(new Date('2026-01-01T12:00:01Z'));
 await p.goto(pathToFileURL(path.resolve(dir,'extracted/Hollow Watch.html')).href);await p.waitForSelector('#spin:enabled',{timeout:15000});
 const menu=await p.locator('#case option').evaluateAll(a=>a.map(x=>x.value).filter(x=>x!=='rotation'));if(mode==='all')assert.deepEqual([...menu].sort(),Object.keys(expected).sort());
 for(const name of menu){await p.selectOption('#case',name);await p.locator('#spin').press('Enter');let got,shot=false;for(let k=0;k<230;k++){
   await p.clock.fastForward(2400);got=await p.evaluate(()=>({phase:document.querySelector('#stage').dataset.phase,win:document.querySelector('#win').textContent,status:document.querySelector('#status').textContent,ready:!document.querySelector('#case').disabled}));
   if(got.phase==='error')throw Error(JSON.stringify(got));
   if(!shot&&((name==='boss_tier_1'&&got.phase==='boss-grid')||(name==='night_watch_retrigger'&&got.phase.includes('retrigger'))||(name==='descent_win'&&got.phase.includes('floor')))){await p.clock.fastForward(90);const cdp=await ctx.newCDPSession(p);const {data}=await cdp.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});writeFileSync(path.join(dir,`${aspect}-${name}.png`),Buffer.from(data,'base64'));await cdp.detach();shot=true;}
   if(got.phase==='settled'&&got.ready)break;
  }
  assert.ok(got.ready && got.phase==='settled',name+': '+JSON.stringify(got));assert.equal(got.win,(expected[name].payoutMultiplier/100).toFixed(2)+'x'); runs.push({name,...got});
 }
 assert.deepEqual(errs,[]);assert.deepEqual(network,[]);console.log(aspect,`${runs.length}/${menu.length} recorded outcomes settled; HTTP requests: ${network.length}; browser errors: ${errs.length}`,runs.map(r=>r.name).join(','));writeFileSync(path.join(dir,`offline-${aspect}.json`),JSON.stringify({aspect,runs,network,errs},null,2));await ctx.close();
}}finally{await browser.close()}
