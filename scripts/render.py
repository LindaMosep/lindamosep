"""Renders the GitHub stats cards (overview, activity, languages). Usage: render.py raw.json
The Fiverr, showcase and QR cards come from devcard.py."""
import json,datetime,collections,sys,html,os
UTC=datetime.timezone.utc
raw=json.load(open(sys.argv[1]))
own=[r for r in raw["repos"] if not r.get("fork")]
missing=[r.get("name","?") for r in own if "daycount" not in r]
if not own or missing:
    sys.exit(f"raw.json has no repos or repos without daycount (old collect.py output): {missing[:5]}; rerun scripts/collect.py, refusing to draw a wrong activity card")
for r in own:
    if r["commits"]<=2 and r["added"]>100000: r["added"]=r["deleted"]=0  # bulk vendored imports are not counted
BPL=38
lang=collections.Counter()
for r in own:
    for k,v in r.get("langs",{}).items(): lang[k]+=v
tot=sum(lang.values()) or 1
dc=collections.Counter()
for r in own:
    for d,n in r.get("daycount",{}).items(): dc[d]+=n
days=set()
for r in own: days|=set(r.get("days",[]))
ds=sorted(datetime.date.fromisoformat(d) for d in days)
best=cur=0;prev=None
for d in ds:
    cur=cur+1 if prev and (d-prev).days==1 else 1
    best=max(best,cur);prev=d
today=datetime.datetime.now(UTC).date()
cur=0
if ds and (today-ds[-1]).days<=1:
    cur=1
    for i in range(len(ds)-1,0,-1):
        if (ds[i]-ds[i-1]).days==1: cur+=1
        else: break
commits=sum(r["commits"] for r in own);add=sum(r["added"] for r in own);dele=sum(r["deleted"] for r in own)
# Commits made on the owner's PC, WSL and server that never reached GitHub are counted by the daily
# local job (scripts/code_lines.py -> data/code.json, numbers only, union of all machines and the GitHub
# clones by commit hash). Use it when it is fresh; otherwise keep the GitHub-only numbers.
code_src="GitHub";code_days=len(ds)
try:
    _cp=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","data","code.json")
    _c=json.load(open(_cp))
    if (today-datetime.date.fromisoformat(_c["generated"])).days<=3 and int(_c["added"])>0:
        if int(_c["added"])>=add:
            commits=max(commits,int(_c["commits"]));add=int(_c["added"]);dele=int(_c["deleted"])
            best=max(best,int(_c.get("longest_streak") or 0))
            code_days=max(len(ds),int(_c.get("active_days") or 0))
            code_src="all machines"
except Exception as _e:
    print("code.json not used:",type(_e).__name__,file=sys.stderr)
fd=lambda t:datetime.datetime.fromtimestamp(t,UTC).date().isoformat()
firsts=[r["first"] for r in own if r.get("first")];lasts=[r["last"] for r in own if r.get("last")]
last30=[(today-datetime.timedelta(days=29-i)) for i in range(30)]
series=[dc.get(d.isoformat(),0) for d in last30]
S=dict(generated=raw["generated"],repos_own=len(own),repos_private=sum(1 for r in own if r["private"]),repos_public=sum(1 for r in own if not r["private"]),
 commits=commits,added=add,deleted=dele,net=add-dele,active_days=len(ds),longest_streak=best,current_streak=cur,first_commit=fd(min(firsts)),last_commit=fd(max(lasts)),
 approx_code_lines=round(tot/BPL),commits_last30=sum(series),series30=series,
 languages=[dict(name=k,bytes=v,pct=round(100*v/tot,1),approx_lines=round(v/BPL)) for k,v in lang.most_common(12)],
 per_repo=sorted([dict(name=r["name"],private=r["private"],commits=r["commits"],added=r["added"],deleted=r["deleted"]) for r in own],key=lambda x:-x["commits"]),local=raw.get("local",[]))
json.dump(S,open("stats.json","w"),indent=1)

def k(n):
    n=int(n)
    return f"{n/1e6:.1f}M" if n>=1e6 else f"{n/1e3:.1f}K" if n>=1e4 else f"{n:,}"
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from cardkit import E,counter,tile,write,foot,head as _head
GEN=raw["generated"][:10]
def head(w,h,title,sub,uid): return _head(w,h,title,sub,uid,stamp=GEN)

# ---- Overview
W,H=800,336;u="o"
tl=[("Commits",f'{commits:,}',"var(--c1)"),("Lines added","+"+k(add),"var(--c4)"),("Net lines",k(add-dele),"var(--c2)"),
    ("Repositories",str(len(own)),"var(--c3)"),("Active days",str(code_days),"var(--c1)"),("Longest streak",f"{best} days","var(--c4)")]
s=[head(W,H,"GitHub Overview",f'LindaMosep · {S["first_commit"]} to {S["last_commit"]} · {S["repos_public"]} public + {S["repos_private"]} private repos'+(" · lines from all machines" if code_src!="GitHub" else ""),u)]
for i,(a,b,c) in enumerate(tl):
    s.append(tile(28+(i%3)*250,80+(i//3)*100,236,90,a,b,0.3+i*0.12,c,u))
y=298
s.append(f'<text x="28" y="{y}" class="lb m">TOP LANGUAGES</text>')
x=28;bw=744
for i,l in enumerate(S["languages"][:8]):
    wd=bw*l["bytes"]/sum(z["bytes"] for z in S["languages"][:8])
    col=["var(--c1)","#e8edf3","#b9c2cf","#8d97a6","#6f7a8a","#5a6575","#485262","#3a4350"][i]
    s.append(f'<rect x="{x:.1f}" y="{y+10}" width="{max(wd-2,1):.1f}" height="10" rx="2" fill="{col}" class="grow" style="animation-delay:{0.5+i*0.1:.1f}s"/>')
    x+=wd
s.append(f'<text x="{W-28}" y="{y}" text-anchor="end" class="lb m">'+" · ".join(f'{l["name"]} {l["pct"]:.0f}%' for l in S["languages"][:4])+'</text>')
s.append(foot(W,H,u));write("overview.svg","".join(s))

# ---- Languages
n=8;W=800;H=100+n*38;u="l"
cols=["var(--c1)","#e8edf3","#b9c2cf","#8d97a6","#6f7a8a","#5a6575","#485262","#3a4350"]
s=[head(W,H,"Languages",f'~{k(S["approx_code_lines"])} lines of code across all repositories (estimated from bytes)',u)]
mx=S["languages"][0]["pct"]
for i,l in enumerate(S["languages"][:n]):
    y=88+i*38
    wd=430*l["pct"]/mx
    s.append(f'<g class="fade" style="animation-delay:{0.2+i*0.1:.1f}s"><text x="28" y="{y+14}" class="t" font-size="15" font-weight="600">{E(l["name"])}</text>'
             f'<rect x="150" y="{y+4}" width="430" height="12" rx="6" fill="var(--tile)" stroke="var(--line)"/></g>'
             f'<rect x="150" y="{y+4}" width="{max(wd,6):.1f}" height="12" rx="6" fill="{cols[i]}" class="grow" style="animation-delay:{0.3+i*0.12:.2f}s"/>'
             f'<text x="{W-28}" y="{y+14}" text-anchor="end" class="sm t">{l["pct"]}% · ~{k(l["approx_lines"])} lines</text>')
s.append(foot(W,H,u));write("languages.svg","".join(s))

# ---- Activity (30 days)
W,H=800,320;u="a"
s=[head(W,H,"Activity · last 30 days",f'{S["commits_last30"]} commits · {sum(1 for v in series if v)} active days · peak {max(series)} in one day',u)]
cx0,cy0,cw,ch=56,92,716,172
mxv=max(max(series),1)
pts=[(cx0+cw*i/29, cy0+ch-ch*v/mxv*0.92) for i,v in enumerate(series)]
for g in range(4):
    gy=cy0+ch*g/3
    s.append(f'<line x1="{cx0}" x2="{cx0+cw}" y1="{gy:.1f}" y2="{gy:.1f}" stroke="var(--line)" stroke-dasharray="3 5"/><text x="{cx0-8}" y="{gy+4:.1f}" text-anchor="end" class="sm m">{round(mxv*(1-g/3))}</text>')
def smooth(p):
    d=f"M{p[0][0]:.1f},{p[0][1]:.1f}"
    for i in range(1,len(p)):
        mx_=(p[i-1][0]+p[i][0])/2
        d+=f" C{mx_:.1f},{p[i-1][1]:.1f} {mx_:.1f},{p[i][1]:.1f} {p[i][0]:.1f},{p[i][1]:.1f}"
    return d
line=smooth(pts);area=line+f" L{pts[-1][0]:.1f},{cy0+ch} L{pts[0][0]:.1f},{cy0+ch} Z"
s.append(f'<path d="{area}" fill="url(#ar{u})" class="fade" style="animation-delay:1.4s"/>')
s.append(f'<path d="{line}" fill="none" stroke="url(#ac{u})" stroke-width="2.5" stroke-linecap="round" pathLength="1200" stroke-dasharray="1200" class="draw"/>')
s.append(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4.5" fill="var(--c1)" class="dot"/>')
for i in (0,7,14,21,29):
    s.append(f'<text x="{cx0+cw*i/29:.1f}" y="{cy0+ch+26}" text-anchor="middle" class="sm m">{last30[i].strftime("%b %d")}</text>')
s.append(foot(W,H,u));write("activity.svg","".join(s))

print(json.dumps({x:S[x] for x in S if x in("repos_own","commits","added","deleted","net","active_days","longest_streak","commits_last30")}))
