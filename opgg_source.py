import asyncio,logging,time
from typing import Any
log=logging.getLogger("lolData.opgg")

def plain(v:Any):
    if v is None or isinstance(v,(str,int,float,bool)): return v
    if isinstance(v,dict): return {str(k):plain(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [plain(x) for x in v]
    if hasattr(v,"model_dump"): return plain(v.model_dump(mode="json"))
    if hasattr(v,"__dict__"): return plain({k:x for k,x in vars(v).items() if not k.startswith("_")})
    return str(v)

def find_num(data,keys):
    if isinstance(data,dict):
        for k in keys:
            if isinstance(data.get(k),(int,float)): return float(data[k])
        for v in data.values():
            found=find_num(v,keys)
            if found is not None:return found
    if isinstance(data,list):
        for v in data:
            found=find_num(v,keys)
            if found is not None:return found
    return None

def fetch_opgg_profile(riot_id):
    try:
        from opgg.opgg import OPGG
        from opgg.params import Region,SearchReturnType
    except ImportError as exc:
        return {"opgg_estado":f"omitido: opgg.py no compatible/instalado ({exc})"}
    async def run():
        async with OPGG() as client:
            results=await client.search_async(riot_id,region=Region.LAN,returns=SearchReturnType.FULL)
            time.sleep(1.5)
            if not results:return {"opgg_estado":"sin resultados"}
            summoner=getattr(results[0],"summoner",results[0]); data=plain(summoner)
            if not isinstance(data,dict):data={"raw":data}
            mmr=find_num(data,("mmr","mmr_estimate","estimated_mmr"))
            wr=find_num(data,("win_rate","winrate","winRate"))
            raw_champs=data.get("champions") or data.get("most_played_champions") or []
            champs=[]
            if isinstance(raw_champs,list):
                for c in raw_champs[:10]:
                    if isinstance(c,dict):
                        champs.append({"champ":c.get("name") or c.get("champion_name"),
                            "games":c.get("games") or c.get("played"),
                            "wr":c.get("win_rate") or c.get("winrate")})
            recent=data.get("recent_games") or data.get("games") or []
            return {"mmr_estimado_opgg":mmr,"winrate_agregado_opgg":wr,
                "top_champs":champs,"historial_resumido_opgg":plain(recent[:10]) if isinstance(recent,list) else [],
                "opgg_estado":"consultado; campos ausentes se dejan vacíos"}
    try:return asyncio.run(run())
    except Exception as exc:
        log.warning("OP.GG falló: %s",exc); return {"opgg_estado":f"error: {str(exc)[:160]}"}
