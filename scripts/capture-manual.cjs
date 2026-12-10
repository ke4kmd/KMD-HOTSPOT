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
 await locator.evaluate(e=>{e.hidden=false; if(e.tagName!=='DIALOG') e.style.display='block';});
 const file=String(manifest.length+1).padStart(2,'0')+'.png';
 await locator.screenshot({path:path.join(out,file),animations:'disabled',timeout:15000});
 const controls=await locator.locator('button,input:not([type=hidden]),select,textarea').evaluateAll(es=>es.map(e=>({id:e.id,label:(e.closest('label')?.innerText||e.innerText||e.getAttribute('aria-label')||e.placeholder||e.id||e.name||'').trim().split('\\n')[0],options:e.tagName==='SELECT'?Array.from(e.options).map(o=>o.text):[]})).filter(e=>e.label));
 manifest.push({title,file,controls});
 }
 for(const [url,title] of [['/login','Sign in'],['/setup-password','First sign-in password'],['/recovery','Password recovery']]){
 await page.goto('http://kmd.test'+url);await capture(page.locator('body'),title);
 }
 await page.goto('http://kmd.test/');
 await capture(page.locator('header'),'Header and quick actions');
 await capture(page.locator('nav'),'Navigation');
 await capture(page.locator('#overview'),'Dashboard overview');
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
