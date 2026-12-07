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
        with self.path.open("a",encoding="utf-8",newline="\\n") as f:
            f.write(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\\n")
            f.flush()
