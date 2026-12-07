import asyncio,logging
from typing import Any
log=logging.getLogger("lolData.opgg")

def plain(v:Any):
    if v is None or isinstance(v,(str,int,float,bool)): return v
    if isinstance(v,dict): return {str(k):plain(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [plain(x) for x in v]
    if hasattr(v,"model_dump"): return plain(v.model_dump(mode="json"))
    if hasattr(v,"__dict__"): return plain({k:x for k,x in vars(v).items() if not k.startswith("_")})
    return str(v)

def fetch_opgg_profile(riot_id):
    try:
        from opgg.opgg import OPGG
        from opgg.params import Region,SearchReturnType,GameType,By
        # opgg.py 3.1.0 usa Region.LAN; LA1 queda como respaldo para variantes que lo expongan.
        region = getattr(Region, "LAN", getattr(Region, "LA1", None))
        if region is None:
            return {"opgg_estado":"omitido: la versión instalada de opgg.py no define región LAN"}
    except ImportError as exc:
        return {"opgg_estado":f"omitido: opgg.py no compatible/instalado ({exc})"}
    async def run():
        async with OPGG() as client:
            results=await client.search_async(riot_id,region=region,returns=SearchReturnType.FULL)
            await asyncio.sleep(1.5)
            if not results:return {"opgg_estado":"sin resultados"}
            selected=results[0]
            summoner=getattr(selected,"summoner",selected)
            profile=plain(summoner)
            if not isinstance(profile,dict):profile={}
            most=profile.get("most_champions") or {}
            if not isinstance(most,dict):most={}
            played=most.get("play") or 0
            wins=most.get("win") or 0
            aggregate_wr=round(wins*100/played,1) if played else None
            champion_stats=most.get("champion_stats") or []
            top=[]
            for stat in champion_stats[:10]:
                if not isinstance(stat,dict):continue
                champ_id=stat.get("id")
                champ_name=str(champ_id) if champ_id is not None else "unknown"
                if champ_id is not None:
                    try:
                        await asyncio.sleep(1.5)
                        champ=await client.get_champion_by_async(By.ID,int(champ_id))
                        champ_data=plain(champ)
                        if isinstance(champ_data,dict):
                            champ_name=champ_data.get("name") or champ_data.get("key") or champ_name
                    except Exception as exc:
                        log.info("No se resolvió nombre de campeón %s: %s",champ_id,exc)
                games=stat.get("play") or 0
                champ_wins=stat.get("win") or 0
                top.append({"champ":champ_name,"games":games,
                    "wr":round(champ_wins*100/games,1) if games else None})
            await asyncio.sleep(1.5)
            games=await client.get_recent_games_async(search_result=selected,results=50,game_type=GameType.NORMAL)
            recent=[plain(game) for game in games]
            wins_recent=sum(1 for g in recent if isinstance(g,dict) and g.get("is_win") is True)
            known=sum(1 for g in recent if isinstance(g,dict) and isinstance(g.get("is_win"),bool))
            return {"mmr_estimado_opgg":None,"winrate_agregado_opgg":aggregate_wr,
                "top_champs":top,"historial_resumido_opgg":recent[:10],
                "winrate_muestra_normales_opgg":round(wins_recent*100/known,1) if known else None,
                "opgg_partidas_normales_consultadas":len(recent),
                "opgg_estado":"consultado; MMR no disponible en el modelo de perfil"}
    try:return asyncio.run(run())
    except Exception as exc:
        log.warning("OP.GG falló: %s",exc); return {"opgg_estado":f"error: {str(exc)[:160]}"}
