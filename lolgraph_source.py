import logging,os,requests
log=logging.getLogger("lolData.leagueofgraphs")

def fetch_leagueofgraphs(riot_id):
    key=os.getenv("NOTTE_API_KEY","").strip()
    endpoint=os.getenv("NOTTE_PROFILE_URL","").strip()
    if not key:return {"leagueofgraphs_estado":"omitido: NOTTE_API_KEY no configurada"}
    if not endpoint:
        return {"leagueofgraphs_estado":"omitido: configura NOTTE_PROFILE_URL para tu flujo Notte"}
    response=requests.post(endpoint,headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},
        json={"tool":"get_summoner_profile","riot_id":riot_id,"region":"lan","match_limit":50},timeout=60)
    response.raise_for_status(); data=response.json()
    if not isinstance(data,dict):raise ValueError("Respuesta Notte inválida: se esperaba objeto JSON")
    return {"rango_actual_leagueofgraphs":data.get("current_rank") or data.get("rank"),
        "peak_ranks_leagueofgraphs":data.get("peak_ranks") or data.get("peakRanks") or {},
        "historial_reciente_leagueofgraphs":(data.get("recent_matches") or data.get("matches") or [])[:50],
        "leagueofgraphs_estado":"consultado"}
