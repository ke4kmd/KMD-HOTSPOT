'use strict';
(()=>{
const $=id=>document.getElementById(id), root=document.documentElement;
const dialog=$('appearanceDialog'), key='kmd.appearance.v1';
if(!dialog)return;
const presets={default:['#858585','#a0a0a0','#00baff','#000000'],dark:['#111827','#202b3b','#38bdf8','#f1f5f9'],light:['#e5e7eb','#ffffff','#2563eb','#111827'],green:['#10231c','#19392c','#34d399','#f0fdf4'],red:['#251619','#39252a','#fb7185','#fff1f2'],purple:['#21182f','#332447','#c084fc','#faf5ff']};
const fields=['Bg','Panel','Accent','Text'];
const hex=v=>typeof v==='string'&&/^#[0-9a-f]{6}$/i.test(v);
function lum(v){const c=[1,3,5].map(i=>parseInt(v.slice(i,i+2),16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*c[0]+.7152*c[1]+.0722*c[2];}
function contrast(a,b){const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);}
function valid(t){return t&&typeof t==='object'&&Array.isArray(t.colors)&&t.colors.length===4&&t.colors.every(hex)&&(t.preset==='custom'||Object.prototype.hasOwnProperty.call(presets,t.preset))&&contrast(t.colors[0],t.colors[3])>=4.5&&contrast(t.colors[1],t.colors[3])>=4.5;}
const original=()=>({preset:'default',colors:presets.default.slice()});
let saved=original();
try{const t=JSON.parse(localStorage.getItem(key));if(valid(t))saved=t;}catch(e){}
function apply(t){if(t.preset==='default'){delete root.dataset.kmdTheme;return;}
const [bg,panel,accent,txt]=t.colors;
for(const [name,value] of Object.entries({bg,panel,accent,text:txt,'accent-text':contrast(accent,'#000000')>=contrast(accent,'#ffffff')?'#000000':'#ffffff',scheme:lum(panel)<.25?'dark':'light'}))root.style.setProperty('--kmd-'+name,value);
root.dataset.kmdTheme='custom';}
function populate(t){$('appearancePreset').value=t.preset;fields.forEach((f,i)=>$('appearance'+f).value=t.colors[i]);}
function draft(){return {preset:$('appearancePreset').value,colors:fields.map(f=>$('appearance'+f).value)};}
function preview(){const t=draft(),ok=valid(t);$('appearanceSave').disabled=!ok;$('appearanceStatus').textContent=ok?'Preview — save to keep these colors.':'Choose text with at least 4.5:1 contrast against both backgrounds.';if(ok)apply(t);}
function store(t){try{localStorage.setItem(key,JSON.stringify(t));saved=t;apply(saved);dialog.close();}catch(e){$('appearanceStatus').textContent='Browser storage unavailable. Colors could not be saved.';}}
apply(saved);
$('appearanceOpen').addEventListener('click',()=>{populate(saved);preview();dialog.showModal();});
$('appearancePreset').addEventListener('change',()=>{const p=$('appearancePreset').value;if(p!=='custom')populate({preset:p,colors:presets[p]});preview();});
fields.forEach(f=>$('appearance'+f).addEventListener('input',()=>{$('appearancePreset').value='custom';preview();}));
$('appearanceSave').addEventListener('click',()=>{const t=draft();if(valid(t))store(t);});
$('appearanceReset').addEventListener('click',()=>{populate(original());preview();});
function cancelPreview(){apply(saved);dialog.close();}
$('appearanceCancel').addEventListener('click',cancelPreview);
dialog.addEventListener('cancel',event=>{event.preventDefault();cancelPreview();});
dialog.addEventListener('close',()=>apply(saved));
})();
