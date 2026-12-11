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
// Exercise the network form on the actual dashboard template.
const dashboard = require('node:child_process').execFileSync('python', ['-c', [
  'from flask import render_template',
  'from kmd.config import defaults, public, MODES, DMR_NETWORKS',
  'from kmd.web import create_app',
  'with create_app(testing=True).test_request_context():',
  ' print(render_template("index.html", csrf="test", initial=public(defaults()), modes=MODES, networks=DMR_NETWORKS))',
].join('\n')], {encoding:'utf8',env:{...process.env,KMD_DATA:require('node:os').tmpdir()+'/kmd-browser-test'}});
const requests = [];
await page.unrouteAll();
await page.route('http://kmd.test/**', async route => {
  const path = new URL(route.request().url()).pathname;
  if (path === '/') return route.fulfill({contentType:'text/html', body:dashboard});
  if (path.startsWith('/static/') && fs.existsSync('.'+path)) {
    return route.fulfill({contentType:path.endsWith('.js')?'application/javascript':'text/css', body:fs.readFileSync('.'+path)});
  }
  if (route.request().method() === 'POST') requests.push([path,route.request().postDataJSON()]);
  return route.fulfill({json:{ok:true}});
});
await page.reload();
await page.click('#navDashboard');
await page.getByRole('button',{name:'Configure networks',exact:true}).click();
await page.locator('#dmrMasterMenu summary').click();
await page.selectOption('#profile_network','AmComm');
await page.selectOption('#profile_master','3102.amcomm.network:62031');
assert.equal(await page.inputValue('#profile_host'),'3102.amcomm.network');
await page.selectOption('#profile_master','');
await page.fill('#profile_id','test-master');
await page.fill('#profile_host','local.example.org');
await page.fill('#profile_port','55000');
await page.fill('#profile_ssid','01');
page.once('dialog', dialog => dialog.accept());
await page.click('#applyProfile');
await page.waitForFunction(() => document.querySelector('#toast').textContent.includes('settings applied'));
assert.deepEqual(requests.slice(-2).map(([path])=>path), ['/api/profiles','/api/apply']);
assert.equal(requests.at(-2)[1].ssid,'01');
assert.equal(requests.at(-2)[1].host,'local.example.org');
assert.equal(requests.at(-2)[1].port,'55000');
}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
