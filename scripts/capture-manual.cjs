const {chromium}=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
 const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1.5});
 const out=path.resolve('manual-screens');fs.mkdirSync(out,{recursive:true});
 await page.route('http://kmd.test/**',async route=>{
 const p=new URL(route.request().url()).pathname;
 if(p.startsWith('/static/')){
 const file=path.resolve('.'+p);
 if(!file.startsWith(path.resolve('static')+path.sep)||!fs.existsSync(file))return route.abort();
 return route.fulfill({path:file});
 }
 if(p==='/api'||p.startsWith('/api/'))return route.fulfill({status:503,contentType:'application/json',body:'{"error":"Documentation preview: no hardware"}'});
 return route.fulfill({contentType:'text/html',body:fs.readFileSync(path.join(out,p==='/login'?'login.html':p==='/setup-password'?'setup-password.html':p==='/recovery'?'recovery.html':'index.html'),'utf8')});
 });
 await page.route('**/*',r=>new URL(r.request().url()).hostname==='kmd.test'?r.fallback():r.abort());
 const manifest=[];
 async function capture(locator,title){
 await locator.evaluate(e=>{for(let parent=e.parentElement;parent;parent=parent.parentElement)parent.hidden=false;e.hidden=false;});
 const file=String(manifest.length+1).padStart(2,'0')+'.png';
 await locator.screenshot({path:path.join(out,file),animations:'disabled',timeout:15000});
 const controls=await locator.locator('button,input:not([type=hidden]),select,textarea').evaluateAll(es=>es.map(e=>({id:e.id,label:(e.closest('label')?.innerText||e.innerText||e.getAttribute('aria-label')||e.placeholder||e.id||e.name||'').trim().split('\\n')[0],options:e.tagName==='SELECT'?e.options.length>40?[e.options.length+' directory entries; filter by name or address']:Array.from(e.options).map(o=>o.text):[]})).filter(e=>e.label));
 manifest.push({title,file,controls});
 }
 for(const [url,title] of [['/login','Sign in'],['/setup-password','First sign-in password'],['/recovery','Password recovery']]){
 await page.goto('http://kmd.test'+url);await capture(page.locator('body'),title);
 }
 await page.goto('http://kmd.test/');
 await capture(page.locator('header'),'Header and quick actions');
 await capture(page.locator('nav'),'Navigation');
 await page.click('#navDashboard');
 await capture(page.locator('#overview'),'Configuration overview');
 await page.selectOption('#sectionMenu','2');
 await page.selectOption('#profile_network','AmComm');
 await page.locator('#dmrMasterMenu summary').click();
 await capture(page.locator('#profile_master').locator('xpath=ancestor::section[1]'),'DMR server addresses and hotspot SSID');
 await page.click('#navBridging');
 await page.selectOption('#sectionMenu','4');
 for(const mode of ['YSF','P25','NXDN','REF']){
   const menu=page.locator('#directoryPickers details').filter({has:page.getByText(mode+' reflector directory',{exact:true})});
   await menu.locator('summary').click();
   await page.waitForFunction(mode=>document.querySelector('[aria-label="'+mode+' results"]').options.length>1,mode);
   await capture(menu,mode+' reflector directory open');
   await menu.locator('summary').click();
 }
 await page.click('#navDashboard');
 const panels=page.locator('main section.panel');
 for(let i=0;i<await panels.count();i++){
 const panel=panels.nth(i);const title=await panel.locator('h2').first().textContent();
 await capture(panel,title);
 }
 await page.locator('#appearanceOpen').click();
 await capture(page.locator('#appearanceDialog'),'Appearance and custom colors');
 fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify(manifest,null,2));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
