(() => {
  "use strict";
  const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const pct = n => Number.isFinite(n) ? n.toFixed(1) : "—";
  const avg = (rows, key) => rows.length ? rows.reduce((s, m) => s + (Number(m[key]) || 0), 0) / rows.length : 0;
  const ratio = (wins, total) => total ? wins / total * 100 : 0;
  function render(matches) {
    const host = document.getElementById("insightResults");
    const lab = document.getElementById("dataLabResults");
    if (!host || !lab) return;
    if (!matches.length) {
      host.innerHTML = '<div class="analysis-empty">Importa partidas para generar conclusiones basadas en tus datos.</div>';
      lab.innerHTML = '<div class="analysis-empty">El laboratorio aparecerá cuando haya datos disponibles.</div>';
      return;
    }
    const insights = [];
    const wins = matches.filter(m => Number(m.win) === 1).length;
    const wr = ratio(wins, matches.length);
    insights.push({kind:"OVERVIEW", title:`Resultado del filtro: ${pct(wr)}% de victorias`, body:`${wins} victorias en ${matches.length} partidas. Esta cifra describe el conjunto filtrado; no predice resultados futuros.`});
    const byRole = new Map();
    const byChamp = new Map();
    const byDay = new Map();
    matches.forEach(m => {
      const role = m.role || "UNKNOWN";
      if (!byRole.has(role)) byRole.set(role, []);
      byRole.get(role).push(m);
      const champ = m.champ || "Unknown";
      if (!byChamp.has(champ)) byChamp.set(champ, []);
      byChamp.get(champ).push(m);
      const day = (m.date || "").slice(0,10);
      if (day) byDay.set(day, (byDay.get(day) || 0) + 1);
    });
    const roleRows = [...byRole.entries()].filter(([,a]) => a.length >= 5).map(([role,a]) => ({role,a,wr:ratio(a.filter(m=>Number(m.win)===1).length,a.length)})).sort((a,b)=>b.wr-a.wr);
    if (roleRows.length >= 2) {
      const best=roleRows[0], low=roleRows[roleRows.length-1];
      insights.push({kind:"ROLES",title:`Mejor win rate por rol: ${esc(best.role)}`,body:`${pct(best.wr)}% en ${best.a.length} partidas. El rol con menor win rate entre los que tienen al menos 5 partidas es ${esc(low.role)} (${pct(low.wr)}%, ${low.a.length} partidas).`});
    }
    const champRows=[...byChamp.entries()].filter(([,a])=>a.length>=5).map(([champ,a])=>({champ,a,wr:ratio(a.filter(m=>Number(m.win)===1).length,a.length),kda:(avg(a,"k")+avg(a,"a"))/(avg(a,"d")||1)})).sort((a,b)=>b.wr-a.wr);
    if(champRows.length) {
      const best=champRows[0];
      insights.push({kind:"CHAMPION",title:`Campeón destacado: ${esc(best.champ)}`,body:`${pct(best.wr)}% de victorias en ${best.a.length} partidas; KDA medio de ${pct(best.kda)}. Solo se destacan campeones con 5 partidas o más.`});
    } else {
      insights.push({kind:"CHAMPION",title:"Aún faltan partidas por campeón",body:"Se necesitan al menos 5 partidas con un mismo campeón para generar una comparación básica."});
    }
    const durations=matches.filter(m=>Number(m.duration)>0);
    if(durations.length>=5) {
      const avgMin=avg(durations,"duration")/60;
      const avgCs=avg(durations,"cs");
      const avgDmg=avg(durations,"damage");
      const avgVision=avg(durations,"vision");
      insights.push({kind:"PACE",title:"Ritmo promedio de tus partidas",body:`Duración: ${avgMin.toFixed(1)} min · CS: ${avgCs.toFixed(1)} · Daño a campeones: ${Math.round(avgDmg).toLocaleString("es-MX")} · Visión: ${avgVision.toFixed(1)}. Son promedios generales, no una calificación de desempeño.`});
    }
    const ordered=[...matches].filter(m=>m.date).sort((a,b)=>String(a.date).localeCompare(String(b.date)));
    if(ordered.length>=10) {
      const half=Math.floor(ordered.length/2);
      const older=ordered.slice(0,half), newer=ordered.slice(half);
      const oldWr=ratio(older.filter(m=>Number(m.win)===1).length,older.length);
      const newWr=ratio(newer.filter(m=>Number(m.win)===1).length,newer.length);
      const delta=newWr-oldWr;
      insights.push({kind:"TREND",title:delta>=0?"Tendencia reciente al alza":"Tendencia reciente a la baja",body:`La mitad más reciente del historial tiene ${pct(newWr)}% WR frente a ${pct(oldWr)}% en la mitad anterior (${delta>=0?"+":""}${pct(delta)} puntos porcentuales). Es una comparación descriptiva; otros factores pueden explicar el cambio.`});
    }
    const daily=[...byDay.entries()].sort((a,b)=>b[1]-a[1]).slice(0,3);
    const labRows=[
      ["CS por minuto",durations.length?avg(durations,m=>m.cs)/Math.max(1,avg(durations,"duration")/60):0],
      ["Daño por minuto",durations.length?avg(durations,m=>m.damage)/Math.max(1,avg(durations,"duration")/60):0],
      ["Visión por minuto",durations.length?avg(durations,m=>m.vision)/Math.max(1,avg(durations,"duration")/60):0]
    ];
    const csPerMin=durations.length?durations.reduce((s,m)=>s+(Number(m.cs)||0),0)/durations.reduce((s,m)=>s+(Number(m.duration)||0),0)*60:0;
    const dmgPerMin=durations.length?durations.reduce((s,m)=>s+(Number(m.damage)||0),0)/durations.reduce((s,m)=>s+(Number(m.duration)||0),0)*60:0;
    const visionPerMin=durations.length?durations.reduce((s,m)=>s+(Number(m.vision)||0),0)/durations.reduce((s,m)=>s+(Number(m.duration)||0),0)*60:0;
    lab.innerHTML=`<div class="lab-metrics"><article><span>CS / MIN</span><strong>${pct(csPerMin)}</strong></article><article><span>DAÑO / MIN</span><strong>${Math.round(dmgPerMin).toLocaleString("es-MX")}</strong></article><article><span>VISIÓN / MIN</span><strong>${pct(visionPerMin)}</strong></article><article><span>DÍAS ACTIVOS</span><strong>${byDay.size}</strong></article></div><div class="lab-note">Métricas calculadas con duración real de las partidas disponibles. No se comparan contra otros jugadores.</div><div class="lab-days"><b>Días con más actividad</b>${daily.length?daily.map(([day,count])=>`<div><span>${esc(day)}</span><strong>${count} partidas</strong></div>`).join(""):"<p>Sin fechas disponibles.</p>"}</div>`;
    host.innerHTML=insights.map(x=>`<article class="insight-card"><span>${esc(x.kind)}</span><h3>${x.title}</h3><p>${x.body}</p></article>`).join("");
  }
  window.LolDataAnalytics = { render };
})();