from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

from compactor import compact_match
from riot_api import RiotAPI

ROOT = Path(__file__).resolve().parent


def get_puuid(riot_id: str) -> str:
    """Resuelve un Riot ID a PUUID sin mostrar la API key."""
    if "#" not in riot_id:
        raise ValueError("RIOT_ID debe tener el formato Nombre#TAG")

    name, tag = riot_id.rsplit("#", 1)
    if not name.strip() or not tag.strip():
        raise ValueError("RIOT_ID inválido")

    api = RiotAPI(os.getenv("RIOT_API_KEY", "").strip())
    try:
        account = api.account(name.strip(), tag.strip())
        puuid = account.get("puuid")
        if not isinstance(puuid, str) or not puuid.strip():
            raise ValueError("Riot no devolvió un PUUID válido")
        return puuid
    finally:
        api.close()


def main() -> int:
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("RIOT_API_KEY", "").strip()
    riot_id = os.getenv("RIOT_ID", "").strip()

    if not api_key:
        print("ERROR: RIOT_API_KEY no está definida en .env")
        return 1
    if not riot_id:
        print("ERROR: RIOT_ID no está definido en .env")
        return 1

    api = None
    try:
        puuid = get_puuid(riot_id)
        print("OK: Riot ID resuelto a PUUID.")

        api = RiotAPI(api_key)
        # Se solicita solo el primer ID; no se pagina ni se descarga todo el historial.
        match_ids = api._get(
            f"{api.BASE}/lol/match/v5/matches/by-puuid/{quote(puuid, safe='')}/ids",
            params={"start": 0, "count": 1},
        )
        if not isinstance(match_ids, list) or not match_ids:
            print("ERROR: no se encontró ninguna partida en el historial.")
            return 1

        match_id = match_ids[0]
        match_payload = api.match(match_id)
        compact = compact_match(match_payload, puuid)

        # Se mide la misma estructura base que se guarda en una línea JSONL.
        line = json.dumps(
            {"id": match_id, **compact},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        size = len(line.encode("utf-8"))
        print(f"Partida comprobada: {match_id}")
        print(f"Tamaño compacto: {size} bytes")

        if size > 2048:
            print("ERROR: la línea supera el límite de 2048 bytes.")
            return 1

        print("OK: compactación dentro del límite de 2048 bytes.")
        return 0
    except Exception as exc:
        print(f"ERROR en smoke test: {exc}")
        return 1
    finally:
        if api is not None:
            api.close()


if __name__ == "__main__":
    raise SystemExit(main())
