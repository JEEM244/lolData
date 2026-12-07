from __future__ import annotations
import logging,time
from urllib.parse import quote
import requests

log=logging.getLogger("lolData.riot")

class RiotAPIError(RuntimeError):
    def __init__(self,message,status=None):
        super().__init__(message); self.status=status

class RiotAPI:
    BASE="https://americas.api.riotgames.com"
    INTERVAL=1.2
    RETRIES=6
    def __init__(self,key):
        self.session=requests.Session()
        self.session.headers.update({"X-Riot-Token":key,"Accept":"application/json","User-Agent":"lolData/1.0"})
        self.last=0.0
    def close(self): self.session.close()
    def _get(self,url,params=None):
        for attempt in range(self.RETRIES):
            wait=self.INTERVAL-(time.monotonic()-self.last)
            if wait>0: time.sleep(wait)
            try: response=self.session.get(url,params=params,timeout=35)
            except requests.RequestException as exc:
                if attempt==self.RETRIES-1: raise RiotAPIError(f"Red: {exc}") from exc
                time.sleep(min(2**attempt,30)); continue
            finally: self.last=time.monotonic()
            if response.status_code==429:
                try: delay=max(float(response.headers.get("Retry-After","")),1)
                except (TypeError,ValueError):
                    delay=10
                    log.warning("HTTP 429 sin Retry-After válido; usando fallback de %.1fs",delay)
                log.warning("HTTP 429; esperando %.1fs",delay); time.sleep(delay); continue
            if response.status_code==404:
                raise RiotAPIError("HTTP 404: cuenta/partida no encontrada; revisa Riot ID y región.",404)
            if response.status_code in (401,403):
                raise RiotAPIError(f"HTTP {response.status_code}: API key inválida, vencida o sin permisos.",response.status_code)
            if response.status_code>=500:
                if attempt==self.RETRIES-1: raise RiotAPIError(f"Riot HTTP {response.status_code}",response.status_code)
                time.sleep(min(2**attempt,30)); continue
            if not response.ok: raise RiotAPIError(f"Riot HTTP {response.status_code}: {response.text[:250]}",response.status_code)
            try: return response.json()
            except ValueError as exc: raise RiotAPIError("Respuesta Riot no es JSON") from exc
        raise RiotAPIError("Reintentos agotados por rate limit/errores temporales.")
    def account(self,name,tag):
        return self._get(f"{self.BASE}/riot/account/v1/accounts/by-riot-id/{quote(name,safe='')}/{quote(tag,safe='')}")
    def match_ids(self,puuid,limit=None):
        ids=[]; start=0
        while True:
            count=100 if limit is None else min(100,limit-len(ids))
            if count<=0: break
            page=self._get(f"{self.BASE}/lol/match/v5/matches/by-puuid/{quote(puuid,safe='')}/ids",{"start":start,"count":count})
            if not page: break
            ids.extend(page)
            if len(page)<count or (limit is not None and len(ids)>=limit): break
            start+=len(page)
        return ids
    def match(self,mid): return self._get(f"{self.BASE}/lol/match/v5/matches/{quote(mid,safe='')}")
    def timeline(self,mid): return self._get(f"{self.BASE}/lol/match/v5/matches/{quote(mid,safe='')}/timeline")
