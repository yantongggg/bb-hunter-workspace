#!/usr/bin/env python3
"""Sequential HTTP test runner. No network unless --execute. No raw bodies saved."""
from __future__ import annotations
import argparse,datetime as dt,hashlib,json,os,re,shlex,sys,time
from pathlib import Path
import urllib.parse,urllib.request,urllib.error
ROOT=Path(__file__).resolve().parents[1]
VARS=re.compile(r"[$][{]([A-Z][A-Z0-9_]*)[}]")
METHODS={"GET","HEAD","OPTIONS","POST","PUT","PATCH","DELETE"}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None
def interpolate(s):
    def subst(m):
        key=m.group(1)
        if key not in os.environ: raise ValueError("Missing environment variable: "+key)
        return os.environ[key]
    return VARS.sub(subst,s)
def expand(obj):
    if isinstance(obj,str): return interpolate(obj)
    if isinstance(obj,list): return [expand(x) for x in obj]
    if isinstance(obj,dict): return {k:expand(v) for k,v in obj.items()}
    return obj
def check_path(path):
    parsed=urllib.parse.urlsplit(path)
    if not path.startswith("/") or path.startswith("//") or parsed.scheme or parsed.netloc or "\\" in path:
        raise ValueError("Case path must be same-host relative /path")
    return parsed
def cases_at(directory,selected):
    paths=[directory/selected] if selected else sorted(directory.glob("*.json"))
    if not paths: raise ValueError("No case files")
    for fp in paths:
        if not fp.is_file() or fp.parent.resolve()!=directory.resolve() or fp.suffix!=".json":
            raise ValueError("Case must be a .json file immediately inside cases/")
        data=json.loads(fp.read_text(encoding="utf-8"))
        req=data.get("request",{})
        method=str(req.get("method","GET")).upper()
        if method not in METHODS: raise ValueError("Unsupported HTTP method")
        parsed=check_path(str(req.get("path","")))
        yield fp,data,method,parsed
def run_one(base,case,method,timeout):
    req=case["request"]
    path=interpolate(req["path"])
    check_path(path)
    url=base.rstrip("/")+path
    a,b=urllib.parse.urlsplit(base),urllib.parse.urlsplit(url)
    if (a.scheme.lower(),a.hostname,a.port)!=(b.scheme.lower(),b.hostname,b.port):
        raise ValueError("Request URL leaves configured origin")
    headers=expand(req.get("headers",{}))
    if not isinstance(headers,dict) or any(not isinstance(k,str) or not isinstance(v,str) for k,v in headers.items()):
        raise ValueError("Headers must be string:string")
    if any(k.lower()=="host" for k in headers): raise ValueError("Host override not allowed")
    obj=expand(req.get("body"))
    body=None
    if obj is not None:
        if isinstance(obj,str): body=obj.encode("utf-8")
        else:
            body=json.dumps(obj,ensure_ascii=False).encode("utf-8")
            if not any(k.lower()=="content-type" for k in headers): headers["Content-Type"]="application/json"
    request=urllib.request.Request(url,headers=headers,data=body,method=method)
    client=urllib.request.build_opener(NoRedirect)
    start=time.monotonic()
    try:
        with client.open(request,timeout=timeout) as resp:
            status=resp.status
            raw=resp.read(1024*1024)
    except urllib.error.HTTPError as err:
        status=err.code
        raw=err.read(1024*1024)
    ms=round((time.monotonic()-start)*1000)
    text=raw.decode("utf-8",errors="replace")
    assertion=case.get("assert",{})
    checks={}
    if "status" in assertion:
        target=assertion["status"]
        checks["status"]=status in target if isinstance(target,list) else status==target
    for s in assertion.get("body_contains",[]):
        checks["contains_sha256:"+hashlib.sha256(s.encode()).hexdigest()[:12]]=s in text
    for s in assertion.get("body_not_contains",[]):
        checks["not_contains_sha256:"+hashlib.sha256(s.encode()).hexdigest()[:12]]=s not in text
    return {"status":status,"duration_ms":ms,"response_bytes_capped":len(raw),"response_sha256":hashlib.sha256(raw).hexdigest(),"assertions":checks,"verdict":("PASS" if all(checks.values()) else "FAIL") if checks else "OBSERVED"}
def main():
    p=argparse.ArgumentParser(description="Dry run, then replay saved HTTPS test cases")
    p.add_argument("--platform",choices=("bugcrowd","yeswehack","hackerone"),required=True)
    p.add_argument("--target",required=True)
    p.add_argument("--case")
    p.add_argument("--execute",action="store_true")
    p.add_argument("--timeout",type=float,default=12)
    a=p.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}",a.target): p.error("Invalid target slug")
    if not 1<=a.timeout<=120: p.error("Timeout must be 1..120")
    directory=ROOT/"platforms"/a.platform/a.target
    cfgfile=directory/"target.json"
    if not cfgfile.is_file(): p.error("Missing target.json")
    config=json.loads(cfgfile.read_text(encoding="utf-8"))
    base=str(config.get("base_url","")).rstrip("/")
    if a.execute:
        parsed=urllib.parse.urlsplit(base)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            p.error("base_url must be a clean https:// host or path")
    items=list(cases_at(directory/"cases",a.case))
    print(f"Target: {a.platform}/{a.target}; mode: {'EXECUTE' if a.execute else 'DRY-RUN'}; cases: {len(items)}")
    for fp,data,method,parsed in items:
        print(f"  {fp.name}: {method} {parsed.path} ({data.get('category','other')})")
    if not a.execute:
        print("No HTTP requests sent. Add --execute after configuring target and fixtures.")
        return
    stamp=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S-UTC")
    out=directory/"runs"/stamp
    out.mkdir(parents=True,exist_ok=False)
    cmd="python3 tools/run_cases.py --platform "+shlex.quote(a.platform)+" --target "+shlex.quote(a.target)
    if a.case: cmd+=" --case "+shlex.quote(a.case)
    cmd+=" --execute --timeout "+str(a.timeout)
    (out/"command.sh").write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd "$(git rev-parse --show-toplevel)"\n'+cmd+"\n",encoding="utf-8")
    (out/"command.sh").chmod(0o755)
    results=[]
    with (out/"results.jsonl").open("w",encoding="utf-8") as fd:
        for fp,data,method,parsed in items:
            row={"case_file":fp.name,"case_id":data.get("id",fp.stem),"title":data.get("title",""),"actor":data.get("actor",""),"method":method,"path":parsed.path,"utc":dt.datetime.now(dt.timezone.utc).isoformat(),"verdict":"ERROR"}
            try: row.update(run_one(base,data,method,a.timeout))
            except Exception as exc:
                # Exceptions may include secret-bearing URLs: store only type.
                row["error_type"]=type(exc).__name__
                print(f"{fp.name}: ERROR ({type(exc).__name__})")
            else: print(f"{fp.name}: {row['verdict']} HTTP {row['status']}")
            fd.write(json.dumps(row,ensure_ascii=False)+"\n")
            results.append(row)
    counts={v:sum(r["verdict"]==v for r in results) for v in ("PASS","FAIL","OBSERVED","ERROR")}
    lines=["# Run "+stamp,"","Target: "+a.platform+"/"+a.target,"Cases: "+str(len(results)),"Summary: "+str(counts),"No raw HTTP bodies or credentials stored.","","| Case | Method / Path | HTTP | Verdict |","|---|---|---|---|"]
    for r in results:
        lines.append("| {case_id} | {method} {path} | {status} | {verdict} |".format(status=r.get("status","-"),**{k:r[k] for k in ("case_id","method","path","verdict")}))
    lines.extend(["","Replay with command.sh (supply any local credential variables again).","PASS/FAIL alone does not confirm a vulnerability."])
    (out/"summary.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("Saved:",out.relative_to(ROOT))
    if counts["FAIL"] or counts["ERROR"]: sys.exit(1)
if __name__=="__main__":
    main()
