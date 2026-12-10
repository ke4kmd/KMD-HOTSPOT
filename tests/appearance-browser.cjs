const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
(async()=>{
const browser=await chromium.launch({headless:true});
try{
const page=await browser.newPage();
const html=fs.readFileSync('templates/index.html','utf8');
const dialog=html.match(/<dialog id="appearanceDialog"[\s\S]*?<\/dialog>/)[0];
await page.route('http://kmd.test/**',async route=>{
const path=new URL(route.request().url()).pathname;
if(path==='/static/appearance.js')return route.fulfill({contentType:'application/javascript',body:fs.readFileSync('static/appearance.js')});
if(path==='/static/style.css')return route.fulfill({contentType:'text/css',body:fs.readFileSync('static/style.css')});
return route.fulfill({contentType:'text/html',headers:{'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'"},body:'<link rel="stylesheet" href="/static/style.css"><button id="appearanceOpen">Appearance</button>'+dialog+'<script src="/static/appearance.js" defer></script>'});
});
await page.goto('http://kmd.test/');
await page.click('#appearanceOpen');
await page.selectOption('#appearancePreset','dark');
assert.equal(await page.locator('html').getAttribute('data-kmd-theme'),'custom');
assert.equal(await page.locator('html').evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(17, 24, 39)');
await page.click('#appearanceSave');
await page.reload();
assert.equal(await page.locator('html').getAttribute('data-kmd-theme'),'custom');
await page.click('#appearanceOpen');
await page.selectOption('#appearancePreset','green');
assert.equal(await page.locator('html').evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(16, 35, 28)');
await page.click('#appearanceCancel');
assert.equal(await page.locator('html').evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(17, 24, 39)');
await page.click('#appearanceOpen');
await page.selectOption('#appearancePreset','green');
await page.keyboard.press('Escape');
assert.equal(await page.locator('html').evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(17, 24, 39)');
await page.click('#appearanceOpen');
await page.locator('#appearanceText').fill('#111827');
assert.equal(await page.locator('#appearanceSave').isDisabled(),true);
await page.click('#appearanceReset');
await page.click('#appearanceSave');
assert.equal(await page.locator('html').getAttribute('data-kmd-theme'),null);
}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
