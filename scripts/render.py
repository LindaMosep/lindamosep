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
:root{--bg1:#05070f;--bg2:#0b1224;--fg:#e6edf3;--mut:#d6e6ff;--ext:#0c4a66;--sh:#000;--shop:.75;--tside:#060b19;--line:#1c2a4a;--tile:#0e1730;--c1:#00e5ff;--c2:#b26bff;--c3:#ff2bd6;--c4:#7cff6b}
@media (prefers-color-scheme:light){:root{--bg1:#f4f7ff;--bg2:#e6ecfb;--fg:#0b1530;--mut:#1b2a4d;--ext:#7f97c9;--sh:#fff;--shop:.9;--tside:#aebce0;--line:#c5d1ee;--tile:#ffffff;--c1:#00749a;--c2:#7a35e0;--c3:#d4149f;--c4:#1f9d3a}}
text{font-family:'Segoe UI',Inter,system-ui,-apple-system,'Helvetica Neue',Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums}
.t{fill:var(--fg)}.m{fill:var(--mut)}.a{fill:var(--c1)}
.h{font-size:13px;letter-spacing:.12em;font-weight:700}.big{font-size:34px;font-weight:700}.sm{font-size:13px;font-weight:600}.lb{font-size:13px;letter-spacing:.05em;font-weight:700}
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
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w+28}" height="{h+50}" viewBox="0 0 {w+28} {h+50}" role="img" aria-label="{E(title)}">
<title>{E(title)}</title>{CSS}
<defs>
<linearGradient id="bg{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--bg1)"/><stop offset="1" stop-color="var(--bg2)"/></linearGradient>
<linearGradient id="ac{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="var(--c1)"/><stop offset=".55" stop-color="var(--c2)"/><stop offset="1" stop-color="var(--c3)"/></linearGradient>
<linearGradient id="sw{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#9fe9ff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="ar{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--c1)" stop-opacity=".45"/><stop offset="1" stop-color="var(--c1)" stop-opacity="0"/></linearGradient>
<filter id="gf{uid}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="cp{uid}"><rect width="{w}" height="{h}" rx="16"/></clipPath>
<pattern id="gr{uid}" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="var(--line)" stroke-width=".5" opacity=".5"/></pattern>
<filter id="sh{uid}" x="-10%" y="-10%" width="120%" height="130%"><feGaussianBlur stdDeviation="9"/></filter>
<linearGradient id="gl{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".16"/><stop offset=".35" stop-color="#fff" stop-opacity=".03"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<g transform="translate(8,24) skewY(-1)">
<rect x="10" y="30" width="{w}" height="{h}" rx="16" fill="#000" opacity=".5" filter="url(#sh{uid})"/>
<rect x="8" y="14" width="{w}" height="{h}" rx="16" fill="var(--c2)" opacity=".22"/>
<rect x="4" y="7" width="{w}" height="{h}" rx="16" fill="var(--bg2)" stroke="var(--line)"/>
<g clip-path="url(#cp{uid})">
<rect width="{w}" height="{h}" fill="url(#bg{uid})"/><rect width="{w}" height="{h}" fill="url(#gr{uid})"/>
<circle cx="{w-60}" cy="-20" r="140" fill="var(--c2)" opacity=".13" class="glow"/><circle cx="40" cy="{h+10}" r="120" fill="var(--c1)" opacity=".10" class="glow"/>
<rect x="0" y="0" width="3" height="{h}" fill="url(#ac{uid})"/>
<text x="28" y="38" class="h a">{E(title.upper())}</text>
<text x="28" y="60" class="sm m">{E(sub)}</text>
<circle cx="{w-30}" cy="32" r="4" fill="var(--c4)" class="dot"/><text x="{w-42}" y="36" text-anchor="end" class="sm m">live · {raw["generated"][:10]}</text>
<rect class="sweep" x="0" y="0" width="300" height="{h}" fill="url(#sw{uid})"/>'''
def foot(w,h,uid): return f'<rect width="{w}" height="{h*0.42:.0f}" fill="url(#gl{uid})"/></g><rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="16" fill="none" stroke="url(#ac{uid})" stroke-width="1.5" stroke-opacity=".8"/><path d="M18 1.2H{w-18}" stroke="#fff" stroke-opacity=".5" stroke-width="1"/></g></svg>'
def counter(x,y,final,delay,cls="big t",uid=""):
    """count-up using SMIL discrete frames; final is a string like '1,232' or '+680.0K'"""
    import re
    m=re.match(r'^([^\d]*)([\d,]*\.?\d+)(.*)$',final)
    if not m: return f'<text x="{x}" y="{y}" class="{cls}">{E(final)}</text>'
    pre,num,suf=m.groups();dec=len(num.split('.')[1]) if '.' in num else 0
    v=float(num.replace(',',''));N=14;frames=[]
    for i in range(1,N+1):
        f=v*(1-(1-i/N)**3)
        s=f"{f:,.{dec}f}" if ',' in num else f"{f:.{dec}f}"
        frames.append(pre+s+suf)
    frames[-1]=final
    out=[]
    for i,t in enumerate(frames):
        t0=delay+i*0.07;last=i==N-1
        a=f'<set attributeName="opacity" to="1" begin="{t0:.2f}s" fill="freeze"/>'
        b=f'<set attributeName="opacity" to="0" begin="{t0+0.07:.2f}s" fill="freeze"/>' if not last else ''
        base='' if last else ' opacity="0"'
        pre0='<set attributeName="opacity" to="0" begin="0s" fill="freeze"/>' if last else ''
        out.append(f'<text x="{x}" y="{y}" class="{cls}"{base}>{E(t)}{pre0}{a}{b}</text>')
    return "".join(out)
def tile(x,y,w,h,label,value,delay,color,uid):
    return (f'<g class="fade" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{x+5}" y="{y+6}" width="{w}" height="{h}" rx="10" fill="#000" opacity=".35" filter="url(#gf{uid})"/>'
            f'<rect x="{x+4}" y="{y+5}" width="{w}" height="{h}" rx="10" fill="var(--tside)" stroke="var(--line)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="var(--tile)" stroke="var(--line)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h*0.45:.0f}" rx="10" fill="url(#gl{uid})"/>'
            f'<path d="M{x+10} {y+.8}H{x+w-10}" stroke="#fff" stroke-opacity=".6"/>'
            f'<rect x="{x}" y="{y+h-4}" width="{w*0.45:.0f}" height="4" rx="2" fill="{color}"/>'
            f'<ellipse cx="{x+60}" cy="{y+h-30}" rx="70" ry="16" fill="{color}" opacity=".16" filter="url(#gf{uid})"/>'
            f'<text x="{x+16}" y="{y+27}" class="lb m">{E(label.upper())}</text></g>'
            + counter(x+16,y+h-20,value,delay+0.2,"big t",uid))
import re as _re
def _t3d(svg):
    def rep(m):
        attrs,inner=m.group(1),m.group(2)
        big=('class="big' in attrs) or ('class="h ' in attrs)
        def lay(dx,dy,style):
            a=_re.sub(r' style="[^"]*"','',attrs)
            return f'<text{a} transform="translate({dx},{dy})" style="{style}">{inner}</text>'
        if big:
            return (lay(3,3,"fill:var(--ext)")+lay(2,2,"fill:var(--ext)")+lay(1,1,"fill:var(--ext)")+lay(-0.6,-0.8,"fill:#fff;fill-opacity:.45")+m.group(0))
        return lay(1,1,"fill:var(--sh);fill-opacity:var(--shop)")+m.group(0)
    return _re.sub(r'<text((?:(?!<text)[^>])*)>((?:(?!</text>).)*)</text>',lambda m: rep(m) if 'aria' not in m.group(1) else m.group(0),svg,flags=_re.S)
def write(name,svg): open(name,"w").write(_t3d(svg))

# ---- Overview
W,H=800,336;u="o"
tl=[("Commits",f'{commits:,}',"var(--c1)"),("Lines added","+"+k(add),"var(--c4)"),("Net lines",k(add-dele),"var(--c2)"),
    ("Repositories",str(len(own)),"var(--c3)"),("Active days",str(len(ds)),"var(--c1)"),("Longest streak",f"{best} days","var(--c4)")]
s=[head(W,H,"GitHub Overview",f'LindaMosep · {S["first_commit"]} to {S["last_commit"]} · {S["repos_public"]} public + {S["repos_private"]} private repos',u)]
for i,(a,b,c) in enumerate(tl):
    s.append(tile(28+(i%3)*250,80+(i//3)*100,236,90,a,b,0.3+i*0.12,c,u))
y=298
s.append(f'<text x="28" y="{y}" class="lb m">TOP LANGUAGES</text>')
x=28;bw=744
for i,l in enumerate(S["languages"][:8]):
    wd=bw*l["bytes"]/sum(z["bytes"] for z in S["languages"][:8])
    col=["var(--c1)","var(--c2)","var(--c3)","var(--c4)","#ffb347","#5b8cff","#ff6b6b","#9aa7c7"][i]
    s.append(f'<rect x="{x:.1f}" y="{y+10}" width="{max(wd-2,1):.1f}" height="10" rx="2" fill="{col}"><animate attributeName="width" values="0;0;{max(wd-2,1):.1f}" keyTimes="0;{(0.9+i*0.1)/2.2:.3f};1" dur="2.2s" begin="0s" fill="freeze"/></rect>')
    x+=wd
s.append(f'<text x="{W-28}" y="{y}" text-anchor="end" class="lb m">'+" · ".join(f'{l["name"]} {l["pct"]:.0f}%' for l in S["languages"][:4])+'</text>')
s.append(foot(W,H,u));write("overview.svg","".join(s))

# ---- Languages
n=8;W=800;H=100+n*38;u="l"
cols=["var(--c1)","var(--c2)","var(--c3)","var(--c4)","#ffb347","#5b8cff","#ff6b6b","#9aa7c7"]
s=[head(W,H,"Languages",f'~{k(S["approx_code_lines"])} lines of code across all repositories (estimated from bytes)',u)]
mx=S["languages"][0]["pct"]
for i,l in enumerate(S["languages"][:n]):
    y=88+i*38
    wd=480*l["pct"]/mx
    s.append(f'<g class="fade" style="animation-delay:{0.2+i*0.1:.1f}s"><text x="28" y="{y+14}" class="t" font-size="15" font-weight="600">{E(l["name"])}</text>'
             f'<rect x="150" y="{y+4}" width="480" height="12" rx="6" fill="var(--tile)" stroke="var(--line)"/></g>'
             f'<rect x="150" y="{y+4}" width="{max(wd,6):.1f}" height="12" rx="6" fill="{cols[i]}" filter="url(#gf{u})"><animate attributeName="width" values="0;0;{max(wd,6):.1f}" keyTimes="0;{(0.4+i*0.12)/2.4:.3f};1" dur="2.4s" begin="0s" fill="freeze"/></rect>'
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
s.append(f'<path d="{line}" fill="none" stroke="url(#ac{u})" stroke-width="2.5" stroke-linecap="round" pathLength="1200" class="draw" filter="url(#gf{u})"/>')
s.append(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4.5" fill="var(--c3)" class="dot"/>')
for i in (0,7,14,21,29):
    s.append(f'<text x="{cx0+cw*i/29:.1f}" y="{cy0+ch+26}" text-anchor="middle" class="sm m">{last30[i].strftime("%b %d")}</text>')
s.append(foot(W,H,u));write("activity.svg","".join(s))

# ---- Fiverr
W,H=800,250;u="f"
s=[]
items=[]
if fv:
    spec=[("rating","Rating",lambda v:f"{float(v):.1f}","var(--c4)"),("reviews","Reviews",lambda v:f"{int(v):,}","var(--c1)"),("orders_completed","Orders completed",lambda v:f"{int(v):,}","var(--c2)"),
      ("level","Level",lambda v:str(v),"var(--c3)"),("response_time","Avg. response",lambda v:str(v),"var(--c1)"),("active_gigs","Active gigs",lambda v:str(int(v)),"var(--c4)"),("member_since","Member since",lambda v:str(v),"var(--c2)"),("country","Country",lambda v:str(v),"var(--c3)")]
    items=[(lab,f(fv[kk]),c) for kk,lab,f,c in spec if fv.get(kk) not in (None,"")][:6]
rows=(len(items)+2)//3
H=118+max(rows,1)*100 if items else 190
s.append(head(W,H,"Fiverr","Seller profile · @lindamosep · public metrics only",u))
if items:
    for i,(lab,txt,c) in enumerate(items):
        s.append(tile(28+(i%3)*250,80+(i//3)*100,236,90,lab,txt,0.3+i*0.12,c,u))
else:
    s.append('<text x="28" y="130" class="t" font-size="17" font-weight="600">Awaiting first data sync</text><text x="28" y="156" class="sm m">Metrics appear here once the stats feed is connected.</text>')
s.append(foot(W,H,u));write("fiverr.svg","".join(s))
print(json.dumps({x:S[x] for x in S if x in("repos_own","commits","added","deleted","net","active_days","longest_streak","commits_last30")}))
