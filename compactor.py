import json
from datetime import datetime,timezone

COLS=["id","fecha","champ","rol","win","k","d","a","cs","oro","dmg","vision","dur","modo"]
PLAYER_COLS=["n","team","champ","role","k","d","a","cs","oro","dmg","vision","items"]

def role(p):
    value=p.get("teamPosition") or p.get("individualPosition")
    return {"TOP":"TOP","JUNGLE":"JUNGLE","MIDDLE":"MID","BOTTOM":"ADC","UTILITY":"SUPPORT"}.get(value,{"TOP":"TOP","JUNGLE":"JUNGLE","MID":"MID","BOTTOM":"ADC"}.get(p.get("lane"),"UNKNOWN"))

def date_of(ms):
    return datetime.fromtimestamp(ms/1000,tz=timezone.utc).strftime("%Y-%m-%d") if ms else None

def compact_match(payload,puuid):
    info=payload.get("info",{}); participants=info.get("participants",[])
    me=next((p for p in participants if p.get("puuid")==puuid),{})
    # Arrays with a shared column map avoid repeating long JSON keys ten times.
    players=[]
    for p in participants:
        players.append([p.get("riotIdGameName") or p.get("summonerName"),p.get("teamId"),
            p.get("championName"),role(p),p.get("kills",0),p.get("deaths",0),p.get("assists",0),
            p.get("totalMinionsKilled",0)+p.get("neutralMinionsKilled",0),p.get("goldEarned",0),
            p.get("totalDamageDealtToChampions",0),p.get("visionScore",0),
            [p.get(f"item{i}",0) for i in range(7)]])
    teams=[]
    for t in info.get("teams",[]):
        obj=t.get("objectives",{})
        teams.append([t.get("teamId"),int(bool(t.get("win"))),
            obj.get("tower",{}).get("kills",0),obj.get("dragon",{}).get("kills",0),
            obj.get("baron",{}).get("kills",0),obj.get("riftHerald",{}).get("kills",0),
            obj.get("inhibitor",{}).get("kills",0)])
    return {"fecha":date_of(info.get("gameStartTimestamp")),"champ":me.get("championName"),
        "rol":role(me),"win":int(bool(me.get("win"))),"k":me.get("kills",0),
        "d":me.get("deaths",0),"a":me.get("assists",0),
        "cs":me.get("totalMinionsKilled",0)+me.get("neutralMinionsKilled",0),
        "oro":me.get("goldEarned",0),"dmg":me.get("totalDamageDealtToChampions",0),
        "vision":me.get("visionScore",0),"dur":info.get("gameDuration",0),
        "modo":info.get("gameMode","UNKNOWN"),"queue":info.get("queueId"),
        "pc":PLAYER_COLS,"p":players,"tc":["team","win","tower","dragon","baron","herald","inhib"],
        "t":teams}

def compact_timeline(payload):
    events=[]
    for frame in payload.get("info",{}).get("frames",[]):
        for e in frame.get("events",[]):
            typ=e.get("type")
            if typ=="CHAMPION_KILL":
                events.append([e.get("timestamp"),"K",e.get("killerId"),e.get("victimId"),e.get("assistingParticipantIds",[])[:4]])
            elif typ=="BUILDING_KILL":
                events.append([e.get("timestamp"),"T",e.get("teamId"),e.get("buildingType"),e.get("laneType")])
            elif typ=="ELITE_MONSTER_KILL" and e.get("monsterType") in {"DRAGON","BARON_NASHOR","RIFTHERALD","HORDE"}:
                events.append([e.get("timestamp"),"O",e.get("killerId"),e.get("monsterType"),e.get("monsterSubType")])
    if len(events)>12:
        step=(len(events)-1)/11
        events=[events[round(i*step)] for i in range(12)]
    return events

def build_index(riot_id,match_ids,details,directory,failures=None):
    rows=[[x.get("id"),x.get("fecha"),x.get("champ"),x.get("rol"),x.get("win"),
        x.get("k"),x.get("d"),x.get("a"),x.get("cs"),x.get("oro"),x.get("dmg"),
        x.get("vision"),x.get("dur"),x.get("modo")] for x in details]
    obj={"riot_id":riot_id,"region":"LAN","cols":COLS,"rows":rows,
        "meta":{"match_ids_total":len(match_ids),"matches_with_details":len(details),"failed":failures or []}}
    directory.mkdir(parents=True,exist_ok=True)
    (directory/"partidas_indice.json").write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
