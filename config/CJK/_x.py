import json,re,urllib.parse,subprocess
pat=re.compile(r"^(\.{0,2}/)?[^/]+(/[^/]+)*\.(txt|json|js|py|m3u|m3u8|php|list)$",re.I)
bases={"nuer":"http://9280.kstore.vip/newwex.json","fty":"http://www.饭太硬.net/tv",
       "feimao":"http://肥猫.net/tv","xiaosa":"https://space.四次元.com"}
def walk(v,out):
    if isinstance(v,str):
        if not v.startswith(("http","//")) and pat.match(v.strip()): out.append(v)
    elif isinstance(v,dict):
        for x in v.values(): walk(x,out)
    elif isinstance(v,list):
        for x in v: walk(x,out)
for f in ("nuer","fty","feimao","xiaosa"):
    d=json.load(open(f+".json",encoding="utf-8"))
    paths=[]
    for s in d["sites"]:
        out=[]; walk(s.get("ext"),out)
        for p in out:
            if p not in paths: paths.append(p)
    print("==",f,len(paths))
    for p in paths:
        rel=p[2:] if p.startswith("./") else p
        u=urllib.parse.urljoin(bases[f], rel)
        code=subprocess.run(["curl.exe","-s","-o","NUL","-w","%{http_code} %{size_download}",
            "-x","http://127.0.0.1:7892","--max-time","30",u],capture_output=True).stdout.decode()
        print("   %-40s %s" % (p, code))
