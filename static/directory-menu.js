'use strict';
(() => {
  const byId = id => document.getElementById(id);
  byId('dapnetPreset').onchange=event=>{
    if(event.target.value){byId('dapnet_host').value=event.target.value;byId('dapnet_port').value=43434;}
  };
  const catalog = {
    YSF: 'YSF_Hosts.txt', FCS: 'FCSRooms.txt', P25: 'P25_Hosts.txt', NXDN: 'NXDN_Hosts.txt',
    REF: 'DPlus_Hosts.txt', XRF: 'DExtra_Hosts.txt', DCS: 'DCS_Hosts.txt', XLX: 'DCS_Hosts.txt'
  };
  function entry(mode,line) {
    if(mode==='YSF'){
      const [id,name,desc,host,port]=line.split(';');
      return [name, id+' · '+name+' · '+host+':'+port];
    }
    if(mode==='FCS'){
      const [room,name]=line.split(';');
      return [room.slice(3),room+' · '+name];
    }
    const [id,host,port]=line.trim().split(/\s+/);
    return [id,id+' · '+host+(['NXDN','P25'].includes(mode)?':'+port:'')];
  }
  function choose(mode,value){
    if(['P25','NXDN'].includes(mode)){
      const field=byId(mode.toLowerCase()+'_static');
      const ids=field.value.split(',').map(id=>id.trim()).filter(Boolean);
      field.value=[...new Set([...ids,value])].join(',');
    }else if(['YSF','FCS'].includes(mode)){
      byId('ysf_type').value=mode==='FCS'?'fcs':'legacy';
      byId('ysf_startup').value=value;
    }else{
      byId('dstar_family').value=mode;
      byId('dstar_number').value=value.slice(3);
    }
  }
  const isFamily = mode => ['REF','XRF','DCS','XLX'].includes(mode);
  const cache = new Map();
  async function readRows(mode,file){
    if(!cache.has(file)){
      const response=await fetch('/static/directories/'+file);
      if(!response.ok)throw Error();
      cache.set(file,(await response.text()).split(/\r?\n/).filter(line=>line.trim()&&!line.startsWith('#')));
    }
    return cache.get(file).filter(line=>!isFamily(mode)||line.startsWith(mode));
  }
  const multi=byId('multiDirectory');
  async function multiOptions(){
    const mode=byId('multiMode').value;
    multi.replaceChildren(new Option('Custom destination',''));
    if(mode==='DMR'){
      for(const profile of state.profiles)multi.add(new Option(profile.id+' · '+profile.host+':'+profile.port,profile.id));
      return;
    }
    try{
      const lines=await readRows(mode,catalog[mode]);
      if(byId('multiMode').value!==mode)return;
      for(const line of lines){
        const [value,label]=entry(mode,line);
        const id=mode==='YSF'?line.split(';')[0]:isFamily(mode)?value.slice(3):value;
        multi.add(new Option(label,id));
      }
    }catch{multi.add(new Option('Directory unavailable',''));}
  }
  multi.onchange=()=>{if(multi.value)byId(byId('multiMode').value==='DMR'?'multiProfile':'multiNumber').value=multi.value;};
  byId('multiMode').addEventListener('change',multiOptions);
  byId('sectionMenu').addEventListener('change',()=>{if(byId('sectionMenu').value==='5')multiOptions();});
  for(const [mode,file] of Object.entries(catalog)){
    const menu=document.createElement('details');
    const summary=document.createElement('summary');
    summary.textContent=mode+' reflector directory';
    const search=document.createElement('input');
    search.type='search';search.placeholder='Filter by name, ID or address';
    search.setAttribute('aria-label','Filter '+mode+' reflectors');
    const list=document.createElement('select');
    list.size=6;list.setAttribute('aria-label',mode+' results');
    const select=document.createElement('button');
    select.type='button';select.textContent='Use selected '+mode+' reflector';
    select.disabled=true;
    let rows;
    function filter(){
      const query=search.value.trim().toLowerCase();
      list.replaceChildren(...rows.filter(row=>row[1].toLowerCase().includes(query)).map(([value,label])=>new Option(label,value)));
      list.selectedIndex=list.options.length?0:-1;
      select.disabled=!list.value;
    }
    menu.ontoggle=async()=>{
      if(!menu.open||rows)return;
      try{
        const lines=await readRows(mode,file);
        rows=lines.map(line=>entry(mode,line));
        filter();
      }catch{list.replaceChildren(new Option('Directory unavailable. Reopen to retry.',''));}
    };
    search.oninput=()=>{if(rows)filter();};
    select.onclick=()=>{choose(mode,list.value);menu.open=false;};
    menu.append(summary,search,list,select);byId('directoryPickers').append(menu);
  }
})();
