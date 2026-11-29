"""Renders animated SVG cards (CSS + SMIL only, no JS). Usage: render.py raw.json [fiverr.json]"""
import json,datetime,collections,sys,html,os
UTC=datetime.timezone.utc
raw=json.load(open(sys.argv[1]))
fv=None
if len(sys.argv)>2 and os.path.exists(sys.argv[2]):
    try: fv=json.load(open(sys.argv[2]))
    except Exception: fv=None
own=[r for r in raw["repos"] if not r.get("fork")]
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
E=html.escape
CSS="""<style>
:root{--bg1:#05070f;--bg2:#0b1224;--fg:#e8f1ff;--mut:#7f8fb0;--line:#1c2a4a;--tile:#0e1730;--c1:#00e5ff;--c2:#b26bff;--c3:#ff2bd6;--c4:#7cff6b}
@media (prefers-color-scheme:light){:root{--bg1:#f4f7ff;--bg2:#e6ecfb;--fg:#0b1530;--mut:#55658a;--line:#c5d1ee;--tile:#ffffff;--c1:#0097c4;--c2:#7a35e0;--c3:#d4149f;--c4:#1f9d3a}}
text{font-family:'Inter','SF Pro Display','Segoe UI',Helvetica,Arial,sans-serif}
.t{fill:var(--fg)}.m{fill:var(--mut)}.a{fill:var(--c1)}
.h{font-size:11px;letter-spacing:.22em;font-weight:600}.big{font-size:26px;font-weight:700}.sm{font-size:11px}
.sweep{animation:sw 5.5s ease-in-out infinite}
@keyframes sw{0%{transform:translateX(-340px)}55%,100%{transform:translateX(1000px)}}
.glow{animation:gl 3.6s ease-in-out infinite}
@keyframes gl{0%,100%{opacity:.55}50%{opacity:1}}
.draw{stroke-dasharray:1200;stroke-dashoffset:1200;animation:dr 2.2s .3s ease-out forwards}
@keyframes dr{to{stroke-dashoffset:0}}
.fade{opacity:0;animation:fi .9s ease-out forwards}
@keyframes fi{to{opacity:1}}
.dot{animation:pl 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes pl{0%,100%{transform:scale(1)}50%{transform:scale(1.7)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.draw{stroke-dashoffset:0}.fade{opacity:1}}
</style>"""
def head(w,h,title,sub,uid):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{E(title)}">
<title>{E(title)}</title>{CSS}
<defs>
<linearGradient id="bg{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--bg1)"/><stop offset="1" stop-color="var(--bg2)"/></linearGradient>
<linearGradient id="ac{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="var(--c1)"/><stop offset=".55" stop-color="var(--c2)"/><stop offset="1" stop-color="var(--c3)"/></linearGradient>
<linearGradient id="sw{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#9fe9ff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="ar{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--c1)" stop-opacity=".45"/><stop offset="1" stop-color="var(--c1)" stop-opacity="0"/></linearGradient>
<filter id="gf{uid}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="cp{uid}"><rect width="{w}" height="{h}" rx="16"/></clipPath>
<pattern id="gr{uid}" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="var(--line)" stroke-width=".5" opacity=".5"/></pattern>
</defs>
<g clip-path="url(#cp{uid})">
<rect width="{w}" height="{h}" fill="url(#bg{uid})"/><rect width="{w}" height="{h}" fill="url(#gr{uid})"/>
<circle cx="{w-60}" cy="-20" r="140" fill="var(--c2)" opacity=".13" class="glow"/><circle cx="40" cy="{h+10}" r="120" fill="var(--c1)" opacity=".10" class="glow"/>
<rect x="0" y="0" width="3" height="{h}" fill="url(#ac{uid})"/>
<text x="28" y="36" class="h a">{E(title.upper())}</text>
<text x="28" y="56" class="sm m">{E(sub)}</text>
<circle cx="{w-30}" cy="32" r="4" fill="var(--c4)" class="dot"/><text x="{w-42}" y="36" text-anchor="end" class="sm m">live · {raw["generated"][:10]}</text>
<rect class="sweep" x="0" y="0" width="300" height="{h}" fill="url(#sw{uid})"/>'''
def foot(w,h,uid): return f'</g><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="16" fill="none" stroke="url(#ac{uid})" stroke-opacity=".55"/></svg>'
def counter(x,y,final,delay,cls="big t",uid=""):
    """count-up using SMIL discrete frames; final is a string like '1,232' or '+680.0K'"""
    import re
    m=re.match(r'^([^\d]*)([\d,]*\.?\d+)(.*)$',final)
    if not m: return f'<text x="{x}" y="{y}" class="{cls}" filter="url(#gf{uid})">{E(final)}</text>'
    pre,num,suf=m.groups();dec=len(num.split('.')[1]) if '.' in num else 0
    v=float(num.replace(',',''));N=14;frames=[]
    for i in range(1,N+1):
        f=v*(1-(1-i/N)**3)
        s=f"{f:,.{dec}f}" if ',' in num else f"{f:.{dec}f}"
        frames.append(pre+s+suf)
    frames[-1]=final
    out=[]
    for i,t in enumerate(frames):
        t0=delay+i*0.07
        a=f'<set attributeName="opacity" to="1" begin="{t0:.2f}s" fill="freeze"/>'
        b=f'<set attributeName="opacity" to="0" begin="{t0+0.07:.2f}s" fill="freeze"/>' if i<N-1 else ''
        out.append(f'<text x="{x}" y="{y}" class="{cls}" opacity="0" filter="url(#gf{uid})">{E(t)}{a}{b}</text>')
    return "".join(out)
def tile(x,y,w,h,label,value,delay,color,uid):
    return (f'<g class="fade" style="animation-delay:{delay:.2f}s"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="var(--tile)" stroke="var(--line)"/>'
            f'<rect x="{x}" y="{y+h-3}" width="{w*0.45:.0f}" height="3" rx="1.5" fill="{color}" opacity=".9"/>'
            f'<text x="{x+16}" y="{y+22}" class="sm m" letter-spacing=".08em">{E(label.upper())}</text></g>'
            + counter(x+16,y+h-20,value,delay+0.2,"big t",uid))
def write(name,svg): open(name,"w").write(svg)

# ---- Overview
W,H=800,300;u="o"
tl=[("Commits",f'{commits:,}',"var(--c1)"),("Lines added","+"+k(add),"var(--c4)"),("Net lines",k(add-dele),"var(--c2)"),
    ("Repositories",str(len(own)),"var(--c3)"),("Active days",str(len(ds)),"var(--c1)"),("Longest streak",f"{best} days","var(--c4)")]
s=[head(W,H,"GitHub Overview",f'LindaMosep · {S["first_commit"]} to {S["last_commit"]} · {S["repos_public"]} public + {S["repos_private"]} private repos',u)]
for i,(a,b,c) in enumerate(tl):
    s.append(tile(28+(i%3)*250,78+(i//3)*84,236,72,a,b,0.3+i*0.12,c,u))
y=256
s.append(f'<text x="28" y="{y}" class="sm m" letter-spacing=".08em">TOP LANGUAGES</text>')
x=28;bw=744
for i,l in enumerate(S["languages"][:8]):
    wd=bw*l["bytes"]/sum(z["bytes"] for z in S["languages"][:8])
    col=["var(--c1)","var(--c2)","var(--c3)","var(--c4)","#ffb347","#5b8cff","#ff6b6b","#9aa7c7"][i]
    s.append(f'<rect x="{x:.1f}" y="{y+10}" width="0" height="8" rx="2" fill="{col}"><animate attributeName="width" from="0" to="{max(wd-2,1):.1f}" dur="1.1s" begin="{0.9+i*0.1:.1f}s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 .8 .2 1"/></rect>')
    x+=wd
s.append(f'<text x="{W-28}" y="{y}" text-anchor="end" class="sm m">'+" · ".join(f'{l["name"]} {l["pct"]:.0f}%' for l in S["languages"][:4])+'</text>')
s.append(foot(W,H,u));write("overview.svg","".join(s))

# ---- Languages
n=8;W=800;H=96+n*34;u="l"
cols=["var(--c1)","var(--c2)","var(--c3)","var(--c4)","#ffb347","#5b8cff","#ff6b6b","#9aa7c7"]
s=[head(W,H,"Languages",f'~{k(S["approx_code_lines"])} lines of code across all repositories (estimated from bytes)',u)]
mx=S["languages"][0]["pct"]
for i,l in enumerate(S["languages"][:n]):
    y=84+i*34
    wd=480*l["pct"]/mx
    s.append(f'<g class="fade" style="animation-delay:{0.2+i*0.1:.1f}s"><text x="28" y="{y+14}" class="t" font-size="13" font-weight="600">{E(l["name"])}</text>'
             f'<rect x="150" y="{y+4}" width="480" height="12" rx="6" fill="var(--tile)" stroke="var(--line)"/></g>'
             f'<rect x="150" y="{y+4}" width="0" height="12" rx="6" fill="{cols[i]}" filter="url(#gf{u})"><animate attributeName="width" from="0" to="{max(wd,6):.1f}" dur="1.3s" begin="{0.4+i*0.12:.2f}s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 .8 .2 1"/></rect>'
             f'<text x="{W-28}" y="{y+14}" text-anchor="end" class="sm m">{l["pct"]}% · ~{k(l["approx_lines"])} lines</text>')
s.append(foot(W,H,u));write("languages.svg","".join(s))

# ---- Activity (30 days)
W,H=800,300;u="a"
s=[head(W,H,"Activity · last 30 days",f'{S["commits_last30"]} commits · {sum(1 for v in series if v)} active days · peak {max(series)} in one day',u)]
cx0,cy0,cw,ch=48,84,724,170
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
s.append(f'<path d="{line}" fill="none" stroke="url(#ac{u})" stroke-width="2.5" stroke-linecap="round" pathLength="1200" class="draw" filter="url(#gf{u})"/>')
s.append(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4.5" fill="var(--c3)" class="dot"/>')
for i in (0,7,14,21,29):
    s.append(f'<text x="{cx0+cw*i/29:.1f}" y="{cy0+ch+22}" text-anchor="middle" class="sm m">{last30[i].strftime("%b %d")}</text>')
s.append(foot(W,H,u));write("activity.svg","".join(s))

# ---- Fiverr
W,H=800,230;u="f"
sub="Seller profile · lindamosep" 
s=[head(W,H,"Fiverr",sub,u)]
keys=[("rating","Rating",lambda v:f"{float(v):.1f}","var(--c4)"),("reviews","Reviews",lambda v:f"{int(v):,}","var(--c1)"),("orders_completed","Orders completed",lambda v:f"{int(v):,}","var(--c2)"),
      ("level","Level",lambda v:str(v),"var(--c3)"),("response_time","Avg. response",lambda v:str(v),"var(--c1)"),("active_gigs","Active gigs",lambda v:str(int(v)),"var(--c4)")]
if fv:
    for i,(kk,lab,f,c) in enumerate(keys):
        val=fv.get(kk); txt=f(val) if val not in (None,"") else "n/a"
        s.append(tile(28+(i%3)*250,78+(i//3)*66,236,58,lab,txt,0.3+i*0.12,c,u))
    s.append(f'<text x="28" y="{H-16}" class="sm m">Member since {E(str(fv.get("member_since","n/a")))} · synced {E(str(fv.get("updated",""))[:10])}</text>')
else:
    s.append(f'<text x="28" y="130" class="t" font-size="15" font-weight="600">Awaiting first data sync</text><text x="28" y="152" class="sm m">Rating, reviews, completed orders, level, response time and active gigs appear here once the stats feed is connected.</text>')
s.append(foot(W,H,u));write("fiverr.svg","".join(s))
print(json.dumps({x:S[x] for x in S if x in("repos_own","commits","added","deleted","net","active_days","longest_streak","commits_last30")}))
