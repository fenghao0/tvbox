import json,re
pat=re.compile(r"^(\.{0,2}/)?[^/]+(/[^/]+)*\.(txt|json|js|py|m3u|m3u8|php|list)$",re.I)
def walk(v,out):
    if isinstance(v,str):
        if not v.startswith(("http","//")) and pat.match(v.strip()): out.append(v)
    elif isinstance(v,dict):
        for x in v.values(): walk(x,out)
    elif isinstance(v,list):
        for x in v: walk(x,out)
for f in ("nuer","fty","feimao","xiaosa"):
    d=json.load(open(f+".json",encoding="utf-8"))
    hits=[]
    for s in d["sites"]:
        out=[]; walk(s.get("ext"),out)
        if out: hits.append((s.get("name"),out))
    print("==",f,len(hits))
    for n,o in hits[:10]: print("   ",n,"->",o)
