import json,glob,os
for f in ("nuer","fty","feimao","xiaosa"):
    d=json.load(open(f+".json",encoding="utf-8"))
    rel=[(s.get("name"),s.get("ext")) for s in d["sites"] if str(s.get("ext") or "") and not str(s.get("ext")).startswith("http")]
    print("==",f,len(rel))
    for n,e in rel[:8]: print("   ",n,"|",e)
