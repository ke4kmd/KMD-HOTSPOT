'use strict';
const boot=JSON.parse(document.getElementById('bootstrap').textContent);
let state=boot.config;
const $=id=>document.getElementById(id);
const csrf=document.querySelector('meta[name="csrf-token"]').content;
const text=(tag,value,cls='')=>{const e=document.createElement(tag);e.textContent=String(value);if(cls)e.className=cls;return e;};
function alertMsg(message,error=false){const e=$('toast');e.textContent=message;e.className=error?'error':'ok';}
async function api(path,data,method='POST'){
  try{const res=await fetch(path,{method,headers:{'X-CSRF-Token':csrf,'Content-Type':'application/json'},body:method==='DELETE'?undefined:JSON.stringify(data||{})});
    const j=await res.json();if(!res.ok||j.ok===false||j.error){alertMsg(j.error||'Request failed',true);return null;}
    if(j.config){state=j.config;render();}if(j.message)alertMsg(j.message);return j;
  }catch(e){alertMsg('Network error: '+e.message,true);return null;}
}
function fill(sel,arr){sel.replaceChildren();arr.forEach(v=>{const o=text('option',v);o.value=v;sel.append(o);});}
function render(){
  for(const key of ['callsign','dmr_id','rx_mhz','tx_mhz','modem_port','color_code','nac','ran','ysf_startup','ysf_type','dstar_module','dstar_gateway_host','dtmf_device','p25_prefix','nxdn_prefix','dapnet_host','dapnet_port','pocsag_mhz','dstar_family','dstar_number','dstar_ref_module','analog_device','analog_gain','id_wav_path','id_delay_ms','asl_node'])$(key).value=state[key]??'';
  $('duplex').value=String(!!state.duplex);for(const k of ['rx_offset','tx_offset','rssi_reference'])$(k).value=state[k]??'';
  $('p25_static').value=state.p25_static.join(',');$('nxdn_static').value=state.nxdn_static.join(',');$('dtmf_enabled').checked=state.dtmf_enabled; $('analog_enabled').checked=!!state.analog_enabled;for(const k of ['vocoder_type','analog_target','id_signal','id_when'])$(k).value=state[k]||({vocoder_type:'none',analog_target:'none',id_signal:'off',id_when:'ptt-start'}[k]);
  $('modeChecks').replaceChildren();boot.modes.forEach(m=>{const label=document.createElement('label');const check=document.createElement('input');check.type='checkbox';check.value=m;check.checked=state.modes.includes(m);label.append(check,text('span',m));$('modeChecks').append(label);});
  $('mode-status').textContent=state.modes.join(' · ');$('network-status').textContent=String(state.profiles.filter(p=>p.enabled).length)+' enabled';
  const ps=$('profiles');ps.replaceChildren();
  state.profiles.forEach(p=>{const line=document.createElement('div');line.className='item';const d=document.createElement('div');d.className='details';d.append(text('b',p.id+' · '+p.network));d.append(text('small',p.host+':'+p.port+' · DTMF '+(p.dtmf||'not set')+' · '+(p.enabled?'Connected on Apply':'Disabled')));d.append(text('small','Password: '+(p.has_password?'Saved':'Not set')+' · API key: '+(p.has_api_key?'Saved':'Not set')));line.append(d);
    const buttons=document.createElement('div');buttons.className='buttons';const edit=text('button','Edit');edit.className='outline';edit.onclick=()=>{for(const [field,key] of [['profile_id','id'],['profile_network','network'],['profile_ssid','ssid'],['profile_host','host'],['profile_port','port'],['profile_dtmf','dtmf'],['profile_rf_prefix','rf_prefix'],['profile_network_prefix','network_prefix']])$(field).value=p[key]??'';listMasters(p);$('profile_password').value='';$('profile_api_key').value='';$('profile_clear_password').checked=false;$('profile_clear_api_key').checked=false;$('profile_enabled').checked=p.enabled;alertMsg('Editing '+p.id+' (leave password blank to retain saved password)');};
    const switchBtn=text('button','Switch');switchBtn.onclick=async()=>{if(confirm('Switch to '+p.id+' and restart radio services?')){const j=await api('/api/activate/'+encodeURIComponent(p.id));if(j)refreshStatus();}};
    const del=text('button','Delete');del.className='danger';del.onclick=async()=>{if(confirm('Delete '+p.id+' and its routes?'))await api('/api/profiles/'+encodeURIComponent(p.id),null,'DELETE');};
    buttons.append(edit,switchBtn,del);line.append(buttons);ps.append(line);});
  $('route_profile').replaceChildren(...state.profiles.map(p => new Option(p.id + ' — ' + p.host + ':' + p.port, p.id)));
  const rs=$('routes');rs.replaceChildren();state.routes.forEach((r,i)=>{const line=document.createElement('div');line.className='item';line.append(text('span',r.profile_id+' · slot '+r.slot+(r.automatic_prefix?' · TG '+r.network_tg+' (automatic routing)':' · RF TG '+r.rf_tg+' → network TG '+r.network_tg)));const del=text('button','Remove');del.className='danger';del.onclick=()=>api('/api/routes/'+i,null,'DELETE');line.append(del);rs.append(line);});
}
async function refreshStatus(){try{const res=await fetch('/api/status');const data=await res.json();if(!data.services){$('host-status').textContent='Helper offline';$('host-status').className='bad';return;}
  $('host-status').textContent=data.services['kmd-mmdvmhost']||'unknown';$('host-status').className=data.services['kmd-mmdvmhost']==='active'?'good':'bad';$('modem-status').textContent=(data.serial_devices||[]).length+' detected';$('services').replaceChildren();Object.entries(data.services).forEach(([s,v])=>{const line=document.createElement('div');line.className='item';line.append(text('span',s));line.append(text('strong',v,v==='active'?'good':'bad'));$('services').append(line);});
}catch(e){$('host-status').textContent='Status unavailable';$('host-status').className='bad';}}
function settingsPayload(){const d={};for(const k of ['callsign','dmr_id','rx_mhz','tx_mhz','modem_port','color_code','nac','ran'])d[k]=$(k).value;d.duplex=$('duplex').value==='true';d.rx_offset=Number($('rx_offset').value);d.tx_offset=Number($('tx_offset').value);d.rssi_reference=$('rssi_reference').value;d.modes=[...$('modeChecks').querySelectorAll('input:checked')].map(i=>i.value);return d;}
function ids(field){return $(field).value.split(',').map(s=>s.trim()).filter(Boolean);}
function listMasters(profile) {
  const menu = $('profile_master');
  const rows = dmrMasters[$('profile_network').value] || [];
  menu.replaceChildren(new Option('Custom server — enter address below', ''));
  for (const [name, host, port] of rows) {
    menu.add(new Option(name + ' — ' + host + ':' + port, host + ':' + port));
  }
  if (profile) {
    const endpoint = profile.host + ':' + profile.port;
    menu.value = rows.some(([,h,p]) => h + ':' + p === endpoint) ? endpoint : '';
  } else {
    menu.selectedIndex = rows.length ? 1 : 0;
    selectMaster();
  }
}
function selectMaster() {
  const [host, port] = $('profile_master').value.split(':');
  $('profile_host').value = host || '';
  $('profile_port').value = port || '62031';
}
fill($('profile_network'),boot.networks);
const dispatchOption=new Option('KMD DMR Dispatch (coming soon)','');
dispatchOption.disabled=true;
$('profile_network').append(dispatchOption);
$('profile_network').onchange = () => listMasters();
$('profile_master').onchange = selectMaster;
for (const id of ['profile_host','profile_port']) $(id).oninput = () => { $('profile_master').value = ''; };
listMasters();
$('saveSettings').onclick=()=>api('/api/settings',settingsPayload());
async function saveProfile(){if(await api('/api/profiles',{id:$('profile_id').value,network:$('profile_network').value,ssid:$('profile_ssid').value,host:$('profile_host').value,port:$('profile_port').value,password:$('profile_password').value,api_key:$('profile_api_key').value,clear_password:$('profile_clear_password').checked,clear_api_key:$('profile_clear_api_key').checked,dtmf:$('profile_dtmf').value,rf_prefix:$('profile_rf_prefix').value,network_prefix:$('profile_network_prefix').value,enabled:$('profile_enabled').checked})){for(const k of ['profile_password','profile_api_key'])$(k).value='';for(const k of ['profile_clear_password','profile_clear_api_key'])$(k).checked=false;return true;}return false;}
$('addProfile').onclick=saveProfile;
$('applyProfile').onclick=async()=>{
  if (!confirm('Save this server and restart the radio services? This can interrupt a QSO.')) return;
  if (!await saveProfile()) return;
  const result = await api('/api/apply');
  if (result) { alertMsg('Server saved and radio settings applied.'); refreshStatus(); }
  else { alertMsg('Server saved. Apply failed: ' + $('toast').textContent, true); }
};
$('route_auto').onchange=()=>{$('route_rf').disabled=$('route_auto').checked;};
$('addRoute').onclick=()=>api('/api/routes',{profile_id:$('route_profile').value,automatic_prefix:$('route_auto').checked,rf_tg:$('route_rf').value,network_tg:$('route_net').value,slot:$('route_slot').value});
$('saveReflectors').onclick=()=>api('/api/settings',{...Object.fromEntries(['asl_node','dapnet_host','dapnet_port','dapnet_key','pocsag_mhz','dstar_family','dstar_number','dstar_ref_module'].map(k=>[k,$(k).value])),ysf_startup:$('ysf_startup').value,ysf_type:$('ysf_type').value,dstar_module:$('dstar_module').value,dstar_gateway_host:$('dstar_gateway_host').value,p25_prefix:$('p25_prefix').value,nxdn_prefix:$('nxdn_prefix').value,p25_static:ids('p25_static'),nxdn_static:ids('nxdn_static')});
$('saveDtmf').onclick=()=>api('/api/settings',{dtmf_enabled:$('dtmf_enabled').checked,dtmf_device:$('dtmf_device').value});
$('saveAnalog').onclick=()=>api('/api/settings',{analog_enabled:$('analog_enabled').checked,analog_device:$('analog_device').value,analog_gain:Number($('analog_gain').value),vocoder_type:$('vocoder_type').value,analog_target:$('analog_target').value});
$('saveId').onclick=()=>api('/api/settings',{id_signal:$('id_signal').value,id_wav_path:$('id_wav_path').value,id_delay_ms:Number($('id_delay_ms').value),id_when:$('id_when').value});
$('apply').onclick=async()=>{if(!confirm('Apply settings and restart MMDVM radio services? Existing QSOs may be interrupted.'))return;const j=await api('/api/apply');if(j)refreshStatus();};
$('applySaved').onclick=()=>$('apply').click();
$('refresh').onclick=refreshStatus;
$('getLogs').onclick=async()=>{const s=$('log_service').value;const r=await fetch('/api/logs/'+encodeURIComponent(s));const j=await r.json();$('logs').textContent=j.logs||j.error||'No logs';};
$('changePassword').onclick=async()=>{const j=await api('/api/password',{old:$('oldpass').value,new:$('newpass').value});if(j)window.location='/login';};
render();refreshStatus();

// v2.4 hardware and monitor: read-only authenticated endpoints.
const dashView=$('dashboardView'),monitorView=$('monitorView');
$('navDashboard').onclick=()=>showTab('dashboard');$('navMonitor').onclick=()=>showTab('monitor');$('navAudio').onclick=()=>showTab('audio');
async function loadWeather(){try{const res=await fetch('/api/weather-audio');if(!res.ok)throw Error('HTTP '+res.status);const d=await res.json();const box=$('weatherRooms');box.replaceChildren();for(const r of [{id:'all-warnings',name:'All NWS offices — any warning (automatic)'},{id:'tornado',name:'Tornado room — warnings only'},{id:'severe',name:'Severe weather room — severe thunderstorm warnings only'},...d.catalog]){const label=text('label',r.name,'inline-check');const input=document.createElement('input');input.type='checkbox';input.value=r.id;input.checked=d.rooms.includes(r.id);label.prepend(input);box.append(label);}$('weatherStatus').textContent=d.status.state;}catch(e){$('weatherStatus').textContent=e.message;}}
$('weatherSave').onclick=async()=>{if(await api('/api/weather-audio',{rooms:Array.from($('weatherRooms').querySelectorAll('input:checked'),x=>x.value)}))loadWeather();};
$('monitorFullscreen').onclick=()=>{if(!document.fullscreenElement)monitorView.requestFullscreen?.();else document.exitFullscreen?.();};
async function refreshHardware(){try{const r=await fetch('/api/hardware');if(!r.ok)return;const d=await r.json();const box=$('hardwareRows');box.replaceChildren();if(d.host){box.append(text('p',d.host.model+' · '+d.host.architecture+' · '+d.host.ram_mib+' MiB RAM'+(d.host.legacy?' · Legacy hardware profile':'')));}if(!d.boards.length)box.append(text('p','No serial modem detected; check power, USB/UART wiring and permissions.'));d.boards.forEach(b=>{const row=document.createElement('div');row.className='item hardware-row'+((b.port===d.configured_port||b.resolved_port===d.configured_port||(b.aliases||[]).includes(d.configured_port))?' detected':'');row.append(text('strong',b.model));row.append(text('span',b.port));row.append(text('small',b.description));if((b.port===d.configured_port||b.resolved_port===d.configured_port||(b.aliases||[]).includes(d.configured_port)))row.append(text('span','Configured port ✓','good'));box.append(row);});}catch(e){$('hardwareRows').textContent='Hardware detection unavailable';}}
function cell(row,value){row.append(text('td',value??'—'));}

// Country metadata is registration data, not physical location.
const countryNames = new Intl.DisplayNames(['en'], {type:'region',fallback:'none'});
const localFlags = new Set(['AU','CA','DE','FR','GB','US']);
function countryCode(value){
  const c=String(value||'').trim().toUpperCase();
  return /^[A-Z]{2}$/.test(c)&&countryNames.of(c)?c:'';
}
function countryRows(rows, prefix){
  const filter=document.getElementById(prefix+'CountryFilter');
  const sort=document.getElementById(prefix+'CountrySort');
  const q=(filter?.value||'').trim().toLowerCase();
  const list=rows.filter(s=>!q||countryCode(s.country).toLowerCase()===q||(countryNames.of(countryCode(s.country)||'ZZ')||'Unknown country').toLowerCase().includes(q));
  return sort?.checked?list.sort((a,b)=>(countryNames.of(countryCode(a.country)||'ZZ')||'Unknown country').localeCompare(countryNames.of(countryCode(b.country)||'ZZ')||'Unknown country')):list;
}
function flagCell(row,value){
  const c=countryCode(value), name=c?countryNames.of(c):'Unknown country';
  const td=document.createElement('td');td.title=name;td.setAttribute('aria-label',name);
  const emoji=c?String.fromCodePoint(...Array.from(c,x=>127397+x.charCodeAt(0))):'🌐';
  if(localFlags.has(c)){
    const img=document.createElement('img');img.src='/static/flags/'+c+'.png';img.alt=name;img.width=28;img.style.verticalAlign='middle';img.onerror=()=>td.replaceChildren(document.createTextNode(emoji));td.append(img);
  }else td.textContent=emoji;
  row.append(td);
}

async function refreshMonitor(){if(monitorView.hidden)return;try{const r=await fetch('/api/monitor');if(!r.ok)throw Error('HTTP '+r.status);const d=await r.json();const tbody=$('monitorRows');tbody.replaceChildren();const filter=$('monitorFilter').value.trim();const mode=$('monitorMode').value;const stations=d.stations.filter(s=>(!filter||String(s.talkgroup||'').includes(filter))&&(!mode||s.mode===mode));$('monitorSource').textContent='Source: '+d.source+' · '+d.warning;if(!stations.length){const tr=document.createElement('tr');const td=text('td','No matching locally observed transmissions.');td.colSpan=10;tr.append(td);tbody.append(tr);}countryRows(stations.filter(s=>!$('monitorConnectionFilter').value||s.connection_type===$('monitorConnectionFilter').value),'monitor').sort((a,b)=>$('monitorConnectionSort').checked?String(a.device||'Unknown').localeCompare(String(b.device||'Unknown')):0).forEach(s=>{const tr=document.createElement('tr');tr.classList.toggle('station-live',s.is_transmitting===true);tr.classList.toggle('station-doubling',s.possible_double===true);flagCell(tr,s.country);const stationCell=document.createElement('td');const stationButton=text('button',s.callsign||'Unknown');stationButton.type='button';stationButton.onclick=()=>showStationInfo(s);stationCell.append(stationButton);tr.append(stationCell);if(s.possible_double){const overlap=document.createElement('span');overlap.className='double-tag';overlap.textContent=' ⚠ POSSIBLE DOUBLE'+(s.doubling_with?.length?' · '+s.doubling_with.join(', '):'');tr.children[1].append(overlap);}if(s.is_transmitting){const live=document.createElement('span');live.className='live-tag';live.textContent=' ON AIR';tr.children[1].append(live);}cell(tr,s.first_name);const device=text('td',({hotspot:'📻 ',mobile:'📱 ',computer:'💻 ',repeater:'📡 ',unknown:'❔ '}[s.connection_type]||'')+(s.device||'Unknown')+(s.connection_version?' '+s.connection_version:''));device.title=s.connection_source?'Metadata: '+s.connection_source:'Connection metadata unavailable';tr.append(device);const audio=document.createElement('td');if(s.audio_level===null||s.audio_level===undefined)audio.textContent='Not measured';else{const n=Number(s.audio_level);const meter=document.createElement('span');meter.className='audio-meter '+(n<70?'audio-good':n<90?'audio-warn':'audio-hot');meter.textContent=n+'%';audio.append(meter);}tr.append(audio);const sig=document.createElement('td');sig.className='signal-cell';sig.append(makeSignalMeter(s.rssi_dbm,s.is_transmitting===true));tr.append(sig);cell(tr,s.ber_percent==null?null:s.ber_percent.toFixed(2)+"%"+(s.ber_percent>0?" · Error":""));cell(tr,s.signal_loss_db==null?null:s.signal_loss_db.toFixed(1)+" dB");cell(tr,s.mode);cell(tr,s.talkgroup);tbody.append(tr);});}catch(e){$('monitorSource').textContent='Monitor unavailable: '+e.message;}}
$('monitorRefresh').onclick=refreshMonitor;$('monitorFilter').oninput=refreshMonitor;$('monitorMode').onchange=refreshMonitor;
setInterval(()=>{if(!monitorView.hidden&&$('monitorAuto').checked)refreshMonitor();},5000);
refreshHardware();

// Conventional approximate S meter; -73 dBm = S9, 6 dB/S below S9.
// S9+40 is the highest displayed level; RSSI is local RF only.
function signalS(dbm){
  const v=Number(dbm);if(!Number.isFinite(v))return 'N/A';
  if(v>=-33)return 'S9+40';
  if(v>=-73){const plus=Math.floor((v+73)/10)*10;return plus?'S9+'+plus:'S9';}
  return 'S'+Math.max(0,Math.min(8,Math.floor((v+127)/6)));
}

// Live monitor RF S-meter, with S9+40 as the maximum display value.
function makeSignalMeter(raw,isLive=false){
  const wrap=document.createElement('div');wrap.className='signal-widget';
  if(raw===null||raw===undefined||raw===''){wrap.textContent='Not available';return wrap;}
  const dbm=Number(raw);if(!Number.isFinite(dbm)){wrap.textContent='Not available';return wrap;}
  const level=signalS(dbm), percent=Math.max(0,Math.min(100,(dbm+127)/94*100));
  const heading=document.createElement('div');heading.className='signal-readout';
  const db=document.createElement('span');db.textContent=dbm+' dBm';
  const s=document.createElement('strong');s.textContent=level;
  heading.append(db,s);
  const track=document.createElement('div');track.className='signal-track';track.setAttribute('role','meter');track.setAttribute('aria-label','Local RF signal strength');track.setAttribute('aria-valuemin','-127');track.setAttribute('aria-valuemax','-33');track.setAttribute('aria-valuenow',String(Math.max(-127,Math.min(-33,dbm))));
  const fill=document.createElement('div');fill.className='signal-fill '+(percent>=80?'signal-high':percent>=55?'signal-medium':'signal-low');fill.style.width=percent+'%';track.append(fill);
  const note=document.createElement('small');note.textContent='Local RF · approximate S-meter';
  if(isLive){wrap.append(heading,track,note);}else{const last=document.createElement('small');last.textContent='Last transmission · inactive';wrap.append(heading,last);}return wrap;
}

$('recommendBer').onclick=async()=>{const j=await api('/api/calibration',{samples:$('ber_samples').value});if(j){$('rx_offset').value=j.rx_offset;$('berAdvice').textContent='Suggested RX offset: '+j.rx_offset+' Hz; median BER '+j.median_ber+'%. '+(j.zero_observed?'All supplied samples at zero. ':'Zero not consistently measured. ')+'Review, save and Apply only during maintenance.';}};

$('autoStart').onclick=async()=>{if(confirm('Interrupt hotspot service for controlled DMR RF calibration?'))await api('/api/autocal',{action:'start',station:$('autoStation').value,slot:$('autoSlot').value});};
$('autoStop').onclick=()=>api('/api/autocal',{action:'stop'});
async function autoStatus(){try{const r=await fetch('/api/autocal');const j=await r.json();$('autoState').textContent=JSON.stringify(j,null,2);}catch(e){$('autoState').textContent='Calibration status unavailable';}}
setInterval(autoStatus,3000);autoStatus();

async function txCalibration(apply){if(apply&&!confirm('Apply measured TX offset and restart hotspot during maintenance? Restore baseline before proceeding.'))return;const j=await api('/api/txcal',{samples:$('txSamples').value,baseline:Number($('txBaseline').value),apply});if(j)$('txResult').textContent=JSON.stringify(j,null,2);}
$('txRecommend').onclick=()=>txCalibration(false);$('txApply').onclick=()=>txCalibration(true);

$('txAutoStart').onclick=async()=>{if(confirm('Confirm isolated RF test setup and installed receiver adapter. Interrupt hotspot service?'))await api('/api/autocal',{action:'tx-start'});};
$('txAutoStop').onclick=()=>api('/api/autocal',{action:'stop'});

;(()=>{const e=document.getElementById('bridgeEngine'), out=document.getElementById('bridgeCommand'); if(!e||!out)return; function update(){const m=e.value; out.textContent=`sudo cp -n /etc/kmd-hotspot/bridges/${m}.example.ini /etc/kmd-hotspot/bridges/${m}.ini\nsudoedit /etc/kmd-hotspot/bridges/${m}.ini\nsudo systemctl start kmd-bridge@${m}\nsudo systemctl status kmd-bridge@${m}\nsudo systemctl stop kmd-bridge@${m}`;} e.addEventListener('change',update);update();})();
;(()=>{const e=document.getElementById('pairedBridge'),o=document.getElementById('pairedCommand');if(!e||!o)return;const update=()=>{o.textContent=`python3 -m kmd.bridge_plan ${e.value}\n# After manual isolated endpoint verification only:\nsudo python3 -m kmd.bridge_plan ${e.value} --start --confirm-isolated`;};e.addEventListener('change',update);update();})();

function renderMulti(){const list=$('multiList');list.replaceChildren();(state.multicast_destinations||[]).forEach((r,i)=>{const row=text('div',`${r.profile} · ${r.mode} ${r.number} ${r.module}`,'item');const b=text('button','Remove');b.onclick=async()=>{if(await api('/api/multicast',{destinations:state.multicast_destinations.filter((_,j)=>i!==j)}))renderMulti();};row.append(b);list.append(row);});}
$('multiAdd').onclick=async()=>{if(await api('/api/multicast',{destinations:[...(state.multicast_destinations||[]),{mode:$('multiMode').value,profile:$('multiProfile').value,number:$('multiNumber').value,module:$('multiModule').value}]}))renderMulti();};renderMulti();

async function refreshLiveBridge(){try{const r=await fetch("/api/livebridge/status");if(r.ok)$("liveBridgeStatus").textContent=(await r.json()).state;}catch(e){$("liveBridgeStatus").textContent="Status unavailable";}}
refreshLiveBridge();setInterval(refreshLiveBridge,5000);

async function loadAnnouncements(){try{const res=await fetch('/api/user-announcements');if(!res.ok)throw Error('Unable to load announcements');const d=await res.json();const sel=$('annTarget'),old=sel.value;sel.replaceChildren();for(const r of d.profiles){const o=text('option',`${r.profile} · ${r.mode} ${r.number}${r.module}`);o.value=r.profile;sel.append(o);}if([...sel.options].some(o=>o.value===old))sel.value=old;const list=$('annList');list.replaceChildren();for(const r of d.rules){const row=text('div',`${r.profile} · ${r.kind} ${r.kind==='daily'||r.kind==='weekly'?r.clock:''} · ${r.message} · ${r.enabled?'ON':'OFF'}${d.history[r.id]?' · attempted (delivery unverified)':''}`,'item');if(r.kind!=='manual'){const toggle=text('button',r.enabled?'Turn OFF':'Turn ON');toggle.onclick=async()=>{if(await api('/api/user-announcements',{action:'toggle',id:r.id}))loadAnnouncements();};row.append(toggle);}const del=text('button','Remove');del.onclick=async()=>{if(await api('/api/user-announcements',{action:'remove',id:r.id}))loadAnnouncements();};row.append(del);list.append(row);}}catch(e){$('annList').textContent=e.message;}}
$('annAdd').onclick=async()=>{if(await api('/api/user-announcements',{action:'add',profile:$('annTarget').value,message:$('annMessage').value,kind:$('annKind').value,clock:$('annClock').value,day:Number($('annDay').value)})){ $('annMessage').value='';loadAnnouncements();}};
$('annRefresh').onclick=loadAnnouncements;$('navAudio').addEventListener('click',loadAnnouncements);

// Dedicated configuration views; existing form controls stay mounted.
const navRoot=document.querySelector('.kmd-nav');
const navPanels=[...document.querySelectorAll('#dashboardView .panel')];
const navNames=['Wi-Fi / Network','Radio Configuration','Digital Networks','Bridging (TG/Reflector)','Reflectors / Gateways','Multi-network TX','Paired Voice Bridges','P25 / NXDN Bridges','Firmware / Cross-mode','DTMF Switching','Analog & Vocoder','Key-Up Tone','System / Logs','Security'];
const sections = {
  dashboard: [[-1,'Configuration overview'],[1,navNames[1]],[2,navNames[2]],[4,navNames[4]],[9,navNames[9]],[11,navNames[11]]],
  bridging: [3,4,5,6,7,8,10].map(i=>[i,navNames[i]]),
  admin: [0,1,12,13].map(i=>[i,navNames[i]])
};
let currentGroup;
function openConfig(i){
  const group = sections[currentGroup]?.some(([key])=>key===i) ? currentGroup :
    Object.keys(sections).find(g=>sections[g].some(([key])=>key===i));
  if(group!==currentGroup) showTab(group);
  $('sectionMenu').value=String(i);
  $('overview').hidden=i!==-1;
  $('hardwarePanel').hidden=i!==1;
  $('displayPanel').hidden=i!==1;
  navPanels.forEach((panel,index)=>panel.hidden=index!==i);
}
function showTab(name){
  currentGroup=sections[name]?name:null;
  dashView.hidden=!currentGroup;
  monitorView.hidden=name!=='monitor';
  $('globalView').hidden=name!=='global';
  $('audioView').hidden=name!=='audio';
  $('displayPanel').hidden=$('hardwarePanel').hidden=true;
  $('navAudio').hidden=name!=='dashboard';
  document.querySelector('.stats').hidden=true;
  document.querySelector('.actions').hidden=true;
  for(const [key,id] of Object.entries({monitor:'Monitor',dashboard:'Dashboard',bridging:'Bridging',global:'Global',admin:'Admin'}))
    $('nav'+id).classList.toggle('nav-selected',key===name||(key==='dashboard'&&name==='audio'));
  if(currentGroup){
    $('sectionMenu').replaceChildren(...sections[name].map(([value,label])=>new Option(label,value)));
    openConfig(sections[name][0][0]);
  }
  if(name==='monitor') refreshMonitor();
  if(name==='audio') loadWeather();
  window.scrollTo(0,0);
};
$('sectionMenu').onchange=()=>openConfig(Number($('sectionMenu').value));
$('navBridging').onclick=()=>showTab('bridging');
$('navAdmin').onclick=()=>showTab('admin');
document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>openConfig(Number(b.dataset.open)));$('overviewApply').onclick=()=>$('apply').click();
function updateOverview(){const h=location.hostname||'Local preview';$('currentHost').textContent=h;$('overviewHost').textContent=h;for(const [a,b] of [['overviewStatus','host-status'],['overviewModes','mode-status'],['overviewModem','modem-status'],['overviewNetworks','network-status']]){$(a).textContent=$(b).textContent;$(a).className=$(b).className;}$('overviewRadio').textContent='Callsign: '+(state.callsign||'Not set')+' · DMR ID: '+(state.dmr_id||'Not set');$('overviewFrequency').textContent='RX / TX: '+state.rx_mhz+' / '+state.tx_mhz+' MHz';$('overviewColor').textContent='Color code: '+state.color_code+' · '+(state.duplex?'Duplex':'Simplex');$('overviewRoutes').textContent=state.routes.length+' saved routes';$('overviewAnalog').textContent=state.analog_enabled?'Enabled configuration · '+state.vocoder_type:'Disabled';$('overviewTone').textContent=state.id_signal||'Off';for(const [id,dtmf] of [['overviewProfiles',false],['overviewDtmf',true]]){const box=$(id);box.replaceChildren();if(!state.profiles.length)box.append(text('p','No profiles configured'));state.profiles.forEach(p=>box.append(text('div',dtmf?(p.dtmf||'—')+' · '+p.network:p.network+' · '+p.id+' · '+(p.enabled?'Enabled':'Disabled'),'overview-row')));}}
async function overviewTraffic(){if($('overview').hidden||dashView.hidden)return;try{const r=await fetch('/api/monitor');if(!r.ok)throw Error();const d=await r.json();const t=$('overviewTraffic');t.replaceChildren();const active=d.stations.filter(s=>s.is_transmitting);if(!active.length){const tr=document.createElement('tr');const td=text('td','No locally observed active transmissions');td.colSpan=4;tr.append(td);t.append(tr);}active.forEach(s=>{const tr=document.createElement('tr');[s.mode,s.callsign,s.talkgroup,'On air'].forEach(v=>tr.append(text('td',v??'—')));t.append(tr);});}catch(e){$('overviewTraffic').textContent='Activity unavailable';}}
showTab('monitor');updateOverview();overviewTraffic();setInterval(updateOverview,1000);setInterval(overviewTraffic,5000);

function credentialStatus(){const v=(state.gateway_credentials||{})[$('credentialGateway').value]||{};$('credentialStatus').textContent='Password: '+(v.has_password?'Saved':'Not set')+' · API key: '+(v.has_api_key?'Saved':'Not set');}
function resetGatewaySecrets(){for(const k of ['gatewayPassword','gatewayApiKey'])$(k).value='';for(const k of ['gatewayClearPassword','gatewayClearApiKey'])$(k).checked=false;}
$('credentialGateway').onchange=()=>{resetGatewaySecrets();credentialStatus();};
$('saveGatewayCredentials').onclick=async()=>{if(await api('/api/gateway-credentials',{gateway:$('credentialGateway').value,password:$('gatewayPassword').value,api_key:$('gatewayApiKey').value,clear_password:$('gatewayClearPassword').checked,clear_api_key:$('gatewayClearApiKey').checked})){resetGatewaySecrets();credentialStatus();}};credentialStatus();

// Generate draft credentials; never overwrite stored keys until explicit Save.
async function generateServerKey(field,clear){
  if($(field).value && !confirm('Replace the unsaved key in this field?'))return;
  const result=await api('/api/server-key/generate',{});
  if(!result)return;
  $(field).value=result.key;$(clear).checked=false;
  alertMsg('New key generated. Save to store it; register it with your server separately.');
}
$('generateProfileKey').onclick=()=>generateServerKey('profile_api_key','profile_clear_api_key');
$('generateGatewayKey').onclick=()=>generateServerKey('gatewayApiKey','gatewayClearApiKey');

async function refreshEthernet(){
  const el=$('ethernetStatus');
  try{
    const res=await fetch('/api/ethernet',{cache:'no-store'});if(!res.ok)throw Error('Status unavailable');
    const d=await res.json();el.replaceChildren();
    if(!d.interfaces.length)el.append(text('p','No physical Ethernet interface detected.'));
    for(const i of d.interfaces){
      const line=document.createElement('div');line.className='item';
      line.append(text('strong',i.name),text('span',i.carrier===true?'Cable connected':i.carrier===false?'No link':'Link unknown',i.carrier===true?'good':i.carrier===false?'bad':''));
      line.append(text('small',(i.speed_mbps&&Number(i.speed_mbps)>0?i.speed_mbps+' Mbps · ':'')+(i.address_known?(i.addresses.join(', ')||'No global IP address'):'IP status unavailable')));el.append(line);
    }
    el.append(text('p','Default routes: '+(d.default_routes.map(r=>`${r.family}: ${r.interface||'unknown'} via ${r.gateway||'direct'} (metric ${r.metric})`).join(' · ')||(d.routes_known?'None':'Unavailable'))));
  }catch(e){el.textContent='Ethernet status unavailable';}
}
$('ethernetRefresh').onclick=refreshEthernet;refreshEthernet();setInterval(refreshEthernet,15000);

let globalOnline=false, globalBusy=false;
$('navGlobal').onclick=()=>{showTab('global');if(!globalOnline)localPresence();const sel=$('globalMode');const old=sel.value;fill(sel,['Idle',...state.modes]);if([...sel.options].some(o=>o.value===old))sel.value=old;};
async function localPresence(){
  try{
    const response=await fetch('/api/global-live/local');
    if(!response.ok||globalOnline)return;
    const data=await response.json();
    if(globalOnline)return;
    $('globalRows').replaceChildren();
    $('globalStatus').textContent=data.message;
    if(data.call){
      const row=document.createElement('tr');flagCell(row,null);
      for(const value of [data.call,'—',data.mode,'This hotspot'])cell(row,value);
      $('globalRows').append(row);
    }
  }catch{}
}
setInterval(()=>{if(!$('globalView').hidden&&!globalOnline)localPresence();},30000);
async function globalPoll(){if(!globalOnline||globalBusy)return;globalBusy=true;try{const j=await api('/api/global-live/poll',{mode:$('globalMode').value});if(!globalOnline)return;$('globalStatus').textContent=j?'Online as '+j.self:'Relay unavailable; retrying';if(!j){$('globalRows').replaceChildren();return;}const rows=$('globalRows');rows.replaceChildren();for(const s of countryRows(j.stations,'global')){const row=document.createElement('tr');flagCell(row,s.country);for(const v of [s.call,s.name,s.mode])row.append(text('td',v));const cell=document.createElement('td');if(s.call!==j.self){const b=text('button','Message');b.onclick=()=>{$('globalTo').value=s.call;$('globalBody').focus();};cell.append(b);}row.append(cell);rows.append(row);}const msgs=$('globalMessages');msgs.replaceChildren();for(const m of j.messages)msgs.append(text('p',m.sender+' → '+m.recipient+' · '+new Date(m.stamp*1000).toLocaleString()+' — '+m.body));}finally{globalBusy=false;}}
$('globalConnect').onclick=()=>{globalOnline=true;globalPoll();};$('globalDisconnect').onclick=async()=>{globalOnline=false;while(globalBusy)await new Promise(r=>setTimeout(r,100));await api('/api/global-live/offline',{});$('globalStatus').textContent='Offline';$('globalRows').replaceChildren();};$('globalSend').onclick=async()=>{if(!globalOnline)return alertMsg('Go online first',true);const j=await api('/api/global-live/send',{recipient:$('globalTo').value.trim().toUpperCase(),body:$('globalBody').value});if(j){$('globalBody').value='';globalPoll();}};setInterval(globalPoll,30000);

// v5.8 optional display settings (reuse existing authenticated settings endpoint)
(()=>{const cfg=JSON.parse(document.getElementById('bootstrap')?.textContent||'{}').config||{};
for(const k of ['display_driver','display_rotation']){const e=document.getElementById(k);if(e)e.value=String(cfg[k]??(k==='display_rotation'?0:'none'));}
const enabled=document.getElementById('display_enabled');if(enabled)enabled.checked=!!cfg.display_enabled;
const btn=document.getElementById('saveDisplay');if(!btn)return;btn.addEventListener('click',async()=>{const out=document.getElementById('displayStatus');try{const token=document.querySelector('meta[name="csrf-token"]')?.content||'';const r=await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':token},body:JSON.stringify({display_enabled:enabled.checked,display_driver:document.getElementById('display_driver').value,display_rotation:Number(document.getElementById('display_rotation').value)})});if(!r.ok)throw new Error('Settings save failed ('+r.status+')');out.textContent='Display settings saved. The display service will use them on its next refresh.';}catch(e){out.textContent=e.message;}});})();

function showStationInfo(s){
 const d=document.createElement('dialog');d.className='station-dialog';
 const heading=text('h2','Station information');heading.id='station-dialog-title';d.setAttribute('aria-labelledby',heading.id);
 const x=text('button','×','station-close');x.type='button';x.setAttribute('aria-label','Close station information');x.onclick=()=>d.close();d.append(x,heading);
 const code=countryCode(s.country);d.append(text('h3',(code?String.fromCodePoint(...Array.from(code,c=>127397+c.charCodeAt(0))):'🌐')+' '+(s.callsign||'Unknown')));
 const section=(title,fields)=>{d.append(text('h3',title));const dl=document.createElement('dl');for(const [k,v] of Object.entries(fields)){dl.append(text('dt',k),text('dd',v??'Unknown'));}d.append(dl);};
 section('Registered information (local metadata)',{Station:s.callsign,'First name':s.first_name,Country:code?countryNames.of(code):'Unknown','Radio ID':s.radio_id});
 section('Observed activity',{Mode:s.mode,Talkgroup:s.talkgroup,Connection:s.device,Version:s.connection_version,Source:s.connection_source,'Last heard':s.last_transmit,'BER (%)':s.ber_percent,'Local RSSI (dBm)':s.rssi_dbm});
 const digital=['DMR','NXDN'].includes(s.mode);d.append(text('p','Live database lookup is not configured. Open the external callbook to verify registration.'));
 const a=text('a',digital?'Open RadioID database':'Open HamQTH callbook');a.href=digital?'https://radioid.net/database/':'https://www.hamqth.com/'+encodeURIComponent(s.callsign||'');a.target='_blank';a.rel='noopener noreferrer';d.append(a);
 const close=text('button','Close');close.onclick=()=>d.close();d.append(close);d.addEventListener('close',()=>d.remove());document.body.append(d);d.showModal();
}
