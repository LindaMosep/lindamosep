import json,datetime,collections,sys,html
raw=json.load(open(sys.argv[1] if len(sys.argv)>1 else "raw.json"))
repos=[r for r in raw["repos"]]
own=[r for r in repos if not r.get("fork")]
for r in own:
    if r["commits"]<=2 and r["added"]>100000: r["added"]=r["deleted"]=0
 # toplu iceri aktarma (vendored) sayilmaz
BPL=38  # bayt/satir tahmini
lang=collections.Counter()
for r in own:
    for k,v in r.get("langs",{}).items(): lang[k]+=v
days=set()
for r in own: days|=set(r.get("days",[]))
ds=sorted(datetime.date.fromisoformat(d) for d in days)
best=cur=0;prev=None;streaks=[]
for d in ds:
    cur=cur+1 if prev and (d-prev).days==1 else 1
    best=max(best,cur);prev=d
today=datetime.date.today()
cur=0
if ds and (today-ds[-1]).days<=1:
    cur=1
    for i in range(len(ds)-1,0,-1):
        if (ds[i]-ds[i-1]).days==1: cur+=1
        else: break
commits=sum(r["commits"] for r in own);add=sum(r["added"] for r in own);dele=sum(r["deleted"] for r in own)
firsts=[r["first"] for r in own if r.get("first")];lasts=[r["last"] for r in own if r.get("last")]
fd=lambda t:datetime.datetime.utcfromtimestamp(t).date().isoformat()
tot=sum(lang.values()) or 1
S=dict(generated=raw["generated"],repos_total=len(repos),repos_own=len(own),repos_private=sum(1 for r in own if r["private"]),repos_public=sum(1 for r in own if not r["private"]),
 commits=commits,added=add,deleted=dele,net=add-dele,active_days=len(ds),longest_streak=best,current_streak=cur,first_commit=fd(min(firsts)),last_commit=fd(max(lasts)),
 languages=[dict(name=k,bytes=v,pct=round(100*v/tot,1),approx_lines=round(v/BPL)) for k,v in lang.most_common(12)],
 approx_code_lines=round(tot/BPL),
 per_repo=sorted([dict(name=r["name"],private=r["private"],commits=r["commits"],added=r["added"],deleted=r["deleted"],first=fd(r["first"]) if r.get("first") else None,last=fd(r["last"]) if r.get("last") else None) for r in own],key=lambda x:-x["commits"]),
 local=raw.get("local",[]))
json.dump(S,open("stats.json","w"),indent=1)
def k(n):
    return f"{n/1e6:.1f}M" if n>=1e6 else f"{n/1e3:.1f}K" if n>=1e4 else f"{n:,}"
C=dict(bg="#0d1117",fg="#e6edf3",mut="#8b949e",ac="#58a6ff",br="#30363d")
PAL=["#58a6ff","#3fb950","#d29922","#f778ba","#a371f7","#ff7b72","#79c0ff","#56d4dd","#e3b341","#7ee787","#ffa657","#8b949e"]
tiles=[("Commit",k(commits)),("Eklenen satir","+"+k(add)),("Net satir",k(add-dele)),("Repo",str(len(own))),("Aktif gun",str(len(ds))),("En uzun seri",f"{best} gun")]
w=600;h=250
s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Segoe UI,Helvetica,Arial,sans-serif">',
f'<rect width="{w}" height="{h}" rx="12" fill="{C["bg"]}" stroke="{C["br"]}"/>',
f'<text x="24" y="38" font-size="18" font-weight="700" fill="{C["fg"]}">LindaMosep / GitHub istatistikleri</text>',
f'<text x="24" y="58" font-size="11" fill="{C["mut"]}">{S["first_commit"]} - {S["last_commit"]} · {S["repos_public"]} acik + {S["repos_private"]} ozel repo</text>']
for i,(a,b) in enumerate(tiles):
    x=24+(i%3)*187;y=80+(i//3)*66
    s+= [f'<rect x="{x}" y="{y}" width="175" height="56" rx="8" fill="#161b22" stroke="{C["br"]}"/>',
         f'<text x="{x+14}" y="{y+25}" font-size="22" font-weight="700" fill="{C["ac"]}">{html.escape(b)}</text>',
         f'<text x="{x+14}" y="{y+44}" font-size="11" fill="{C["mut"]}">{a}</text>']
# dil bar
x0=24;bw=552;y=226
s.append(f'<text x="24" y="{y-14}" font-size="11" fill="{C["mut"]}">En cok kullanilan: '+", ".join(f'{l["name"]} {l["pct"]:.0f}%' for l in S["languages"][:5])+'</text>')
x=x0
for i,l in enumerate(S["languages"]):
    wd=bw*l["bytes"]/tot
    s.append(f'<rect x="{x:.1f}" y="{y}" width="{wd:.1f}" height="8" fill="{PAL[i%12]}"/>');x+=wd
s.append(f'<text x="{w-24}" y="38" text-anchor="end" font-size="10" fill="{C["mut"]}">guncelleme {raw["generated"][:10]}</text></svg>')
open("stats.svg","w").write("\n".join(s))
# diller svg
n=min(8,len(S["languages"]));n=min(8,len(S["languages"]))
h2=70+n*26
d=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h2}" viewBox="0 0 {w} {h2}" font-family="Segoe UI,Helvetica,Arial,sans-serif">',
f'<rect width="{w}" height="{h2}" rx="12" fill="{C["bg"]}" stroke="{C["br"]}"/>',
f'<text x="24" y="38" font-size="18" font-weight="700" fill="{C["fg"]}">Dil dagilimi</text>',
f'<text x="24" y="56" font-size="11" fill="{C["mut"]}">Yaklasik {k(S["approx_code_lines"])} satir kod (bayttan tahmin)</text>']
for i,l in enumerate(S["languages"][:n]):
    y=76+i*26
    d+= [f'<text x="24" y="{y+12}" font-size="12" fill="{C["fg"]}">{html.escape(l["name"])}</text>',
         f'<rect x="150" y="{y+3}" width="330" height="10" rx="5" fill="#161b22"/>',
         f'<rect x="150" y="{y+3}" width="{max(3,330*l["pct"]/100*1.0):.1f}" height="10" rx="5" fill="{PAL[i%12]}"/>',
         f'<text x="{w-24}" y="{y+12}" text-anchor="end" font-size="11" fill="{C["mut"]}">{l["pct"]}% · ~{k(l["approx_lines"])} satir</text>']
d.append("</svg>")
open("languages.svg","w").write("\n".join(d))
print(json.dumps({x:S[x] for x in S if x not in("per_repo","local","languages")}))
