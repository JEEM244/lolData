import json,logging
from pathlib import Path
log=logging.getLogger("lolData.cache")

class MatchCache:
    def __init__(self,path:Path):
        self.path=path; path.parent.mkdir(parents=True,exist_ok=True); path.touch(exist_ok=True)
    def read(self):
        rows=[]
        with self.path.open(encoding="utf-8") as f:
            for n,line in enumerate(f,1):
                try: rows.append(json.loads(line))
                except json.JSONDecodeError: log.warning("JSONL corrupto línea %d",n)
        return rows
    def ids(self): return {str(x["id"]) for x in self.read() if x.get("id")}
    def append(self,mid,item):
        row={"id":mid,**item}
        encoded=json.dumps(row,ensure_ascii=False,separators=(",",":"))
        # Keep the requested per-match target by dropping the least important
        # timeline events first; participant performance/objective stats remain.
        timeline=row.get("tl")
        while len(encoded.encode("utf-8"))>1900 and isinstance(timeline,list) and timeline:
            timeline.pop()
            encoded=json.dumps(row,ensure_ascii=False,separators=(",",":"))
        if len(encoded.encode("utf-8"))>1990:
            log.warning("El detalle %s supera 1.99 KB incluso sin más eventos de timeline",mid)
        with self.path.open("a",encoding="utf-8") as f:
            f.write(encoded+"\n"); f.flush()
