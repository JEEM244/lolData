(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const state = { index:null, details:[], matches:[], role:"ALL", filtered:[] };
  const roles = {TOP:"TOP",JUNGLE:"JUNGLA",MID:"MID",ADC:"ADC",SUPPORT:"SUPPORT",UNKNOWN:"SIN ROL"};
  const fmt = (n) => Number(n||0).toLocaleString("es-MX");
  const pct = (n) => Number.isFinite(n) ? n.toFixed(1) : "0.0";
  const safe = (v) => String(v ?? "");
  let ddragonVersion = "16.1.1";
  fetch("https://ddragon.leagueoflegends.com/api/versions.json").then(r=>r.ok?r.json():[]).then(v=>{if(v[0]){ddragonVersion=v[0];renderChampions();}}).catch(()=>{});
  const champImage = (name) => {
    if (!name) return "";
    const normalized = name.replace(/[^A-Za-z0-9]/g,"");
    return `https://ddragon.leagueoflegends.com/cdn/${ddragonVersion}/img/champion/${normalized}.png`;
  };
  const roleName = (r) => roles[r] || r || "SIN ROL";
  const showToast = (message) => {
    const el=$("toast"); el.textContent=message; el.classList.add("show");
    clearTimeout(showToast.timer); showToast.timer=setTimeout(()=>el.classList.remove("show"),3000);
  };
  function parseIndex(obj) {
    if (!obj || !Array.isArray(obj.cols) || !Array.isArray(obj.rows)) throw new Error("El archivo no tiene el formato partidas_indice.json de lolData.");
    const ix=Object.fromEntries(obj.cols.map((c,i)=>[c,i]));
    return obj.rows.map(row=>({
      id:row[ix.id],date:row[ix.fecha],champ:row[ix.champ]||"Unknown",role:row[ix.rol]||"UNKNOWN",
      win:Number(row[ix.win]||0),k:Number(row[ix.k]||0),d:Number(row[ix.d]||0),a:Number(row[ix.a]||0),
      cs:Number(row[ix.cs]||0),gold:Number(row[ix.oro]||0),damage:Number(row[ix.dmg]||0),
      vision:Number(row[ix.vision]||0),duration:Number(row[ix.dur]||0),mode:row[ix.modo]||"UNKNOWN",queue:null
    }));
  }
  function parseDetails(text) {
    return text.split(/\r?\n/).filter(Boolean).map(line=>JSON.parse(line)).map(d=>({
      id:d.id,queue:d.queue,champ:d.champ,role:d.rol,date:d.fecha,win:Number(d.win||0),
      k:Number(d.k||0),d:Number(d.d||0),a:Number(d.a||0),cs:Number(d.cs||0),gold:Number(d.oro||0),
      damage:Number(d.dmg||0),vision:Number(d.vision||0),duration:Number(d.dur||0),mode:d.modo||"UNKNOWN",players:d.p||[]
    }));
  }
  function mergeDetails() {
    if (!state.index) return;
    const byId=new Map(state.details.map(x=>[String(x.id),x]));
    state.matches=parseIndex(state.index).map(row=>{
      const detail=byId.get(String(row.id));
      return detail ? {...row,...detail,queue:detail.queue??null} : row;
    });
    if (!state.matches.length) throw new Error("El índice no contiene partidas.");
    $("summonerName").innerHTML=`${escapeHtml(state.index.riot_id||"Tu cuenta")} <em>· LAN</em>`;
    $("avatar").textContent=(state.index.riot_id||"L").slice(0,1).toUpperCase();
    $("sourceStatus").textContent="Datos cargados";
    $("sourceMeta").textContent=`${state.matches.length} partidas disponibles`;
    $("importBanner").classList.add("loaded");
    $("importBanner").querySelector(".import-copy strong").textContent="Datos conectados correctamente";
    $("importBanner").querySelector(".import-copy span").textContent="Puedes volver a importar archivos cuando actualices tu historial.";
    $("snapshotMeta").textContent="HISTORIAL PERSONAL";
    render();
  }
  function escapeHtml(value) {
    return safe(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  }
  function applyFilters() {
    let list=[...state.matches];
    const queue=$("queueFilter").value;
    if(queue==="other") list=list.filter(m=>m.queue!=null && !["480","420","400"].includes(String(m.queue)));
    else if(queue!=="all") list=list.filter(m=>String(m.queue)===queue);
    const period=$("periodFilter").value;
    if(period!=="all"){
      const cutoff=new Date();cutoff.setDate(cutoff.getDate()-Number(period));
      list=list.filter(m=>m.date && new Date(m.date+"T00:00:00")>=cutoff);
    }
    state.filtered=list.sort((a,b)=>safe(b.date).localeCompare(safe(a.date)));
    $("filterNote").textContent=`${state.filtered.length} / ${state.matches.length} partidas`;
    renderStats();renderRoles();renderChampions();renderActivity();renderMatches();
    if(window.LolDataAnalytics) window.LolDataAnalytics.render(state.filtered);
  }
  function renderStats(){
    const ms=state.filtered,n=ms.length,w=ms.filter(m=>m.win===1).length,l=n-w;
    const sum=key=>ms.reduce((s,m)=>s+(Number(m[key])||0),0);
    const k=sum("k"),d=sum("d"),a=sum("a"),wr=n?w/n*100:0,kda=d?(k+a)/d:k+a;
    const champions=new Set(ms.map(m=>m.champ)).size;
    $("statGames").textContent=fmt(n);$("statGamesFoot").textContent=n?"Partidas en el filtro":"Sin partidas para este filtro";
    $("statWinrate").innerHTML=n?`${pct(wr)}<small>%</small>`:"—";
    $("statRecord").textContent=`${w} V / ${l} D`;$("winTrack").style.width=`${wr}%`;
    $("statKda").textContent=n?kda.toFixed(2):"—";$("statKdaFoot").textContent=n?`${(k/n).toFixed(1)} / ${(d/n).toFixed(1)} / ${(a/n).toFixed(1)}`:"K / D / A";
    $("statChampions").textContent=fmt(champions);$("statChampFoot").textContent="Campeones distintos";
    $("activityCount").textContent=`${n} partidas`;
  }
  function aggregateByRole(){
    const counts={TOP:0,JUNGLE:0,MID:0,ADC:0,SUPPORT:0,UNKNOWN:0};
    state.filtered.forEach(m=>{const r=counts[m.role]===undefined?"UNKNOWN":m.role;counts[r]++;});
    return counts;
  }
  function renderRoles(){
    const counts=aggregateByRole(),total=state.filtered.length||1;
    const order=["TOP","JUNGLE","MID","ADC","SUPPORT"];
    $("roleDistribution").innerHTML=order.map(r=>`<div class="role-row"><span class="role-name">${roleName(r)}</span><div class="role-track"><i style="width:${counts[r]/total*100}%"></i></div><span class="role-count">${counts[r]}</span></div>`).join("")+
      (counts.UNKNOWN? `<div class="role-row"><span class="role-name">SIN ROL</span><div class="role-track"><i style="width:${counts.UNKNOWN/total*100}%"></i></div><span class="role-count">${counts.UNKNOWN}</span></div>`:"");
    if(!state.filtered.length)$("roleDistribution").innerHTML='<div class="empty-state">No hay partidas con estos filtros.</div>';
  }
  function championStats(){
    const map=new Map();
    state.filtered.forEach(m=>{
      const key=m.champ+"|"+m.role;
      if(!map.has(key))map.set(key,{champ:m.champ,role:m.role,games:0,wins:0,k:0,d:0,a:0});
      const s=map.get(key);s.games++;s.wins+=m.win===1?1:0;s.k+=m.k;s.d+=m.d;s.a+=m.a;
    });
    return [...map.values()].sort((a,b)=>b.games-a.games||b.wins-a.wins);
  }
  function renderChampions(){
    const items=championStats().filter(x=>state.role==="ALL"||x.role===state.role).slice(0,12);
    $("championGrid").innerHTML=items.length?items.map(s=>{
      const wr=s.wins/s.games*100;
      return `<article class="champion-card"><div class="champion-avatar"><img loading="lazy" src="${champImage(s.champ)}" alt="" onerror="this.remove();this.parentElement.textContent='${escapeHtml(s.champ.slice(0,1))}'"></div><div class="champion-info"><div class="champion-name">${escapeHtml(s.champ)}</div><div class="champion-role">${roleName(s.role)}</div><div class="champion-stats"><span class="wr">${pct(wr)}% WR</span><span>${s.games} G</span></div></div><span class="champion-count">#${items.indexOf(s)+1}</span></article>`;
    }).join(""):'<div class="empty-wide">No hay campeones para este rol y filtro.</div>';
  }
  function renderActivity(){
    const recent=[...state.filtered].sort((a,b)=>safe(a.date).localeCompare(safe(b.date))).slice(-28);
    $("activityChart").innerHTML=recent.length?recent.map(m=>{
      const height=Math.max(18,Math.min(100,30+(m.k+m.a-m.d)*4));
      return `<div class="activity-bar ${m.win===1?"win":"loss"}" style="height:${height}%"><span>${escapeHtml(m.champ)} · ${m.win===1?"Victoria":"Derrota"} · ${m.k}/${m.d}/${m.a}</span></div>`;
    }).join(""):'<div class="empty-chart">No hay partidas para mostrar.</div>';
  }
  function renderMatches(){
    const query=$("matchSearch").value.trim().toLowerCase();
    const rows=state.filtered.filter(m=>m.champ.toLowerCase().includes(query)).slice(0,30);
    $("matchTotal").textContent=`${state.filtered.length} partidas`;
    $("matchTable").innerHTML=rows.length?rows.map(m=>{
      const mins=Math.floor(m.duration/60),secs=String(m.duration%60).padStart(2,"0");
      return `<tr><td><div class="champ-cell"><div class="champ-mini">${escapeHtml(m.champ.slice(0,1))}</div><div><strong>${escapeHtml(m.champ)}</strong><small>${roleName(m.role)}</small></div></div></td><td><span class="result-pill ${m.win===1?"win":"loss"}">${m.win===1?"VICTORIA":"DERROTA"}</span></td><td class="kda-cell">${m.k} / ${m.d} / ${m.a}</td><td>${fmt(m.cs)}</td><td>${fmt(m.damage)}</td><td>${mins}:${secs}</td><td>${escapeHtml(m.date||"—")}</td></tr>`;
    }).join(""):'<tr><td colspan="7" class="table-empty">No se encontraron partidas.</td></tr>';
  }
  function render(){applyFilters();}
  function openPicker(){ $("indexFile").click(); }
  $("openImport").addEventListener("click",openPicker);$("topImport").addEventListener("click",openPicker);$("bannerImport").addEventListener("click",openPicker);
  $("indexFile").addEventListener("change",async e=>{
    const file=e.target.files[0];if(!file)return;
    try{state.index=JSON.parse(await file.text());mergeDetails();showToast("Índice importado correctamente.");}
    catch(err){showToast(err.message||"No se pudo leer el índice.");}
    e.target.value="";
    if(state.index) setTimeout(()=>$("detailFile").click(),350);
  });
  $("detailFile").addEventListener("change",async e=>{
    const file=e.target.files[0];if(!file)return;
    try{state.details=parseDetails(await file.text());if(state.index)mergeDetails();showToast("Detalles importados correctamente.");}
    catch(err){showToast("No se pudo leer el JSONL: "+err.message);}
    e.target.value="";
  });
  $("queueFilter").addEventListener("change",applyFilters);$("periodFilter").addEventListener("change",applyFilters);
  $("matchSearch").addEventListener("input",renderMatches);$("reloadBtn").addEventListener("click",()=>state.index?render():showToast("Primero importa tu índice."));
  $("champRoleTabs").addEventListener("click",e=>{
    const btn=e.target.closest("[data-role]");if(!btn)return;
    state.role=btn.dataset.role;
    document.querySelectorAll(".role-tab").forEach(x=>x.classList.toggle("active",x===btn));
    renderChampions();
  });
  document.querySelectorAll(".nav-link").forEach(link=>link.addEventListener("click",()=>{
    document.querySelectorAll(".nav-link").forEach(x=>x.classList.toggle("active",x===link));
  }));
  // Empty-state defaults are intentional: no sample stats are fabricated.
})();