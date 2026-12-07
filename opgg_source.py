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
        from opgg.params import Region,SearchReturnType,GameType
    except ImportError as exc:
        return {"opgg_estado":f"omitido: opgg.py no compatible/instalado ({exc})"}
    async def run():
        async with OPGG() as client:
            results=await client.search_async(riot_id,region=Region.LAN,returns=SearchReturnType.FULL)
            time.sleep(1.5)
            if not results:return {"opgg_estado":"sin resultados"}
            selected=results[0]
            summoner=getattr(selected,"summoner",selected)
            data=plain(summoner)
            if not isinstance(data,dict):data={"raw":data}
            # MostChampions is a documented Summoner model field in opgg.py.
            champions=data.get("most_champions") or data.get("champions") or []
            if isinstance(champions,dict):
                champions=champions.get("data") or champions.get("champions") or list(champions.values())
            top=[]
            if isinstance(champions,list):
                for item in champions[:10]:
                    if isinstance(item,dict):
                        top.append({"champ":item.get("name") or item.get("champion_name") or item.get("champion"),
                            "games":item.get("games") or item.get("played") or item.get("play"),
                            "wr":item.get("win_rate") or item.get("winrate")})
            time.sleep(1.5)
            # NORMAL includes normal queues such as Quickplay where OPGG exposes them.
            games=await client.get_recent_games_async(search_result=selected,results=50,game_type=GameType.NORMAL)
            recent=[plain(game) for game in games]
            wins=sum(1 for game in recent if isinstance(game,dict) and game.get("is_win") is True)
            known=sum(1 for game in recent if isinstance(game,dict) and isinstance(game.get("is_win"),bool))
            recent_wr=round(wins*100/known,1) if known else None
            return {"mmr_estimado_opgg":find_num(data,("mmr","mmr_estimate","estimated_mmr")),
                "winrate_agregado_opgg":find_num(data,("win_rate","winrate","winRate")),
                "winrate_muestra_normales_opgg":recent_wr,"top_champs":top,
                "historial_resumido_opgg":recent[:10],"opgg_partidas_normales_consultadas":len(recent),
                "opgg_estado":"consultado; MMR/WR agregado solo se informa si el modelo lo entrega"}
    try:return asyncio.run(run())
    except Exception as exc:
        log.warning("OP.GG falló: %s",exc); return {"opgg_estado":f"error: {str(exc)[:160]}"}
