import json,subprocess,os,re,sys,datetime,collections
def sh(c,**k): return subprocess.run(c,shell=True,capture_output=True,text=True,**k).stdout
repos=json.loads(sh("gh repo list LindaMosep --limit 200 --json name,isPrivate,isFork,description,primaryLanguage,pushedAt,url,createdAt"))
EX=["':(exclude)*node_modules*'","':(exclude)*package-lock.json'","':(exclude)*yarn.lock'","':(exclude)*pnpm-lock.yaml'","':(exclude)*dist/*'","':(exclude)*.min.js'","':(exclude)*.lock'","':(exclude)*build/*'","':(exclude)*.png'","':(exclude)*.jpg'","':(exclude)*.svg'","':(exclude)*.json'"]
EX=" ".join(EX)
def gitstats(gd,local=False):
    base=f"git -C {gd}"
    log=sh(f"{base} log --all --no-merges --format='@%H|%at' --numstat -- . {EX}" )
    commits=set();add=dele=0;days=set();ts=[]
    for l in log.splitlines():
        if l.startswith('@'):
            h,t=l[1:].split('|');commits.add(h);t=int(t);ts.append(t);days.add(datetime.datetime.fromtimestamp(t,datetime.timezone.utc).date().isoformat())
        elif l.strip():
            p=l.split('\t')
            if len(p)==3 and p[0].isdigit() and p[1].isdigit(): add+=int(p[0]);dele+=int(p[1])
    # total commits incl all files
    allc=sh(f"{base} log --all --no-merges --format='%H|%at'").splitlines()
    ts=[int(x.split('|')[1]) for x in allc]
    days={datetime.datetime.fromtimestamp(t,datetime.timezone.utc).date().isoformat() for t in ts}
    return dict(commits=len(allc),added=add,deleted=dele,first=min(ts) if ts else None,last=max(ts) if ts else None,days=sorted(days),daycount=dict(collections.Counter(datetime.datetime.fromtimestamp(t,datetime.timezone.utc).date().isoformat() for t in ts)))
out=[]
for r in repos:
    if r['isFork']: out.append(dict(name=r['name'],private=r['isPrivate'],fork=True,desc=r['description'],url=r['url']));continue
    gd=os.environ.get('CLONES','clones')+'/'+r['name']+'.git'
    if not os.path.isdir(gd): subprocess.run(f"timeout 300 gh repo clone LindaMosep/{r['name']} {gd} -- --bare -q",shell=True,capture_output=True)
    if not os.path.isdir(gd): print("fail",r['name']);continue
    st=gitstats(gd)
    langs=json.loads(sh(f"gh api repos/LindaMosep/{r['name']}/languages") or "{}")
    d=dict(name=r['name'],private=r['isPrivate'],fork=False,desc=r['description'],url=r['url'],primary=(r['primaryLanguage'] or {}).get('name'),langs=langs,**st)
    out.append(d);print(r['name'],st['commits'],st['added'],st['deleted'],flush=True)
# local repos (not on GitHub / unpushed work)
loc=[]
for n in ([] if os.environ.get("CI") else ["tk","fryway-ops","rivals-site","rentall","adpilot"]):
    gd=f"/home/n1/{n}"
    if os.path.isdir(gd+"/.git"):
        st=gitstats(gd+"/.git");st['name']=n;st['remote']=sh(f"git -C {gd} remote get-url origin").strip();loc.append(st)
out_f=os.environ.get("RAW","raw.json")
json.dump(dict(generated=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),repos=out,local=loc),open(out_f,"w"))
