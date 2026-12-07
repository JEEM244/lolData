from __future__ import annotations
import json, logging, os, time
from pathlib import Path
from dotenv import load_dotenv
from tqdm import tqdm
from cache import MatchCache
from compactor import build_index, compact_match, compact_timeline
from riot_api import RiotAPI, RiotAPIError
from opgg_source import fetch_opgg_profile
from lolgraph_source import fetch_leagueofgraphs

ROOT=Path(__file__).resolve().parent
EXPORTS=ROOT/"exports"

def setup_logging():
    logging.basicConfig(filename=ROOT/"extractor.log", level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S", force=True)
    logging.getLogger().addHandler(logging.StreamHandler())

def parse_riot_id(value):
    if "#" not in value: raise ValueError("RIOT_ID debe ser Nombre#TAG")
    name, tag=value.rsplit("#",1)
    if not name.strip() or not tag.strip(): raise ValueError("RIOT_ID inválido")
    return name.strip(),tag.strip()

def main():
    load_dotenv(ROOT/".env"); setup_logging()
    log=logging.getLogger("lolData"); started=time.perf_counter()
    key=os.getenv("RIOT_API_KEY","").strip(); riot_id=os.getenv("RIOT_ID","").strip()
    if not key or not riot_id:
        log.error("Configura RIOT_API_KEY y RIOT_ID en .env"); return 2
    try: name,tag=parse_riot_id(riot_id)
    except ValueError as exc: log.error("%s",exc); return 2
    EXPORTS.mkdir(exist_ok=True)
    cache=MatchCache(EXPORTS/"partidas_detalle.jsonl"); api=RiotAPI(key)
    try:
        account=api.account(name,tag); puuid=account["puuid"]
        riot_id=f'{account.get("gameName",name)}#{account.get("tagLine",tag)}'
        ids=api.match_ids(puuid); cached=cache.ids()
        pending=[mid for mid in ids if mid not in cached]
        log.info("Cuenta %s | partidas %d | cache %d | pendientes %d",riot_id,len(ids),len(cached),len(pending))
        failed=[]
        for mid in tqdm(pending,desc="Partidas",unit="partida"):
            try:
                match=api.match(mid)
                item=compact_match(match,puuid)
                try:
                    timeline=api.timeline(mid)
                    item["tl"]=compact_timeline(timeline)
                except Exception as timeline_error:
                    log.warning("Timeline %s omitido: %s",mid,timeline_error)
                    item["tl"]=[]
                cache.append(mid,item)
            except Exception as exc:
                log.exception("Partida %s omitida: %s",mid,exc)
                failed.append({"id":mid,"error":str(exc)[:160]})
        by_id={x["id"]:x for x in cache.read()}
        details=[by_id[mid] for mid in ids if mid in by_id]
        build_index(riot_id,ids,details,EXPORTS,failed)
        external={"riot_id":riot_id,"region":"LAN"}
        try:
            opgg_data=fetch_opgg_profile(riot_id)
            if opgg_data:
                external.update(opgg_data)
                if str(opgg_data.get("opgg_estado", "")).startswith("omitido"):
                    log.info("OP.GG omitido o sin datos; continuando solo con LeagueOfGraphs")
            else: log.info("OP.GG omitido o sin datos; continuando solo con LeagueOfGraphs")
        except Exception as exc: log.warning("OP.GG: %s",exc)
        try: external.update(fetch_leagueofgraphs(riot_id))
        except Exception as exc: log.warning("Notte/LeagueOfGraphs: %s",exc)
        external.update(riot_id=riot_id,region="LAN",fuente_actualizada=time.strftime("%Y-%m-%d"))
        (EXPORTS/"perfil_externo.json").write_text(json.dumps(external,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
        outputs=[EXPORTS/"partidas_indice.json",EXPORTS/"partidas_detalle.jsonl",EXPORTS/"perfil_externo.json"]
        log.info("RESUMEN: IDs %d | detalles %d | fallos nuevos %d",len(ids),len(details),len(failed))
        for p in outputs:
            if p.exists(): log.info("%s: %s bytes",p.relative_to(ROOT),p.stat().st_size)
        elapsed=time.perf_counter()-started; log.info("Tiempo total: %.1fs (%.1f min)",elapsed,elapsed/60)
        return 0
    except RiotAPIError as exc:
        log.error("Riot API: %s",exc); return 1
    except KeyboardInterrupt:
        log.warning("Interrumpido; puedes reanudar gracias a la caché."); return 130
    finally: api.close()

if __name__=="__main__": raise SystemExit(main())
