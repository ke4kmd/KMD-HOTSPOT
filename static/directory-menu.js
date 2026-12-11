'use strict';
(() => {
  const byId = id => document.getElementById(id);
  byId('dapnetPreset').onchange=event=>{
    if(event.target.value){byId('dapnet_host').value=event.target.value;byId('dapnet_port').value=43434;}
  };
  const catalog = {
    YSF: 'YSF_Hosts.txt', FCS: 'FCSRooms.txt', P25: 'P25_Hosts.txt', NXDN: 'NXDN_Hosts.txt',
    REF: 'DPlus_Hosts.txt', XRF: 'DExtra_Hosts.txt', DCS: 'DCS_Hosts.txt'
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
        const response=await fetch('/static/directories/'+file);
        if(!response.ok)throw Error();
        const lines=(await response.text()).split(/\r?\n/).filter(line=>line.trim()&&!line.startsWith('#'));
        rows=lines.map(line=>entry(mode,line));
        filter();
      }catch{list.replaceChildren(new Option('Directory unavailable. Reopen to retry.',''));}
    };
    search.oninput=()=>{if(rows)filter();};
    select.onclick=()=>{choose(mode,list.value);menu.open=false;};
    menu.append(summary,search,list,select);byId('directoryPickers').append(menu);
  }
})();
