"""Trusted operator's judge worker. Never run student source directly on host.
Use a dedicated disposable Linux VM, preferably rootless Docker.
Only public sample tests; SAMPLE_OK is not an official Accepted verdict.
"""
import getpass
import json
import os
import pathlib
import re
import secrets
import subprocess
import tempfile
import time
import urllib.request
import urllib.error

BASE = "https://cpacademy-api.ansaganakhat.workers.dev"
ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = json.loads(re.sub(r"^window\.CURRICULUM\s*=\s*", "", (ROOT/"curriculum.js").read_text(encoding="utf-8").strip()).rstrip(";"))
PROBLEMS = {(int(lid), p["id"]): p for lid,c in DATA["content"].items() for p in c["problems"]}
IMAGES = {"python":"python:3.12-slim", "cpp":"gcc:14"}
TOKEN = None

def request(path, body):
    r = urllib.request.Request(BASE+path, data=json.dumps(body).encode(),
        headers={"Authorization":"Bearer "+TOKEN,"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(r, timeout=20) as resp:
        return json.load(resp)

def valid(lid, actual, expected, inp):
    try:
        if lid == 12:
            n=int(inp); a=actual.split()
            if n in (2,3): return a==["NO"]
            a=list(map(int,a))
            return len(a)==n and sorted(a)==list(range(1,n+1)) and all(abs(x-y)!=1 for x,y in zip(a,a[1:]))
        if lid == 32:
            v=list(map(int,inp.split()));n,m=v[:2];A=v[2:2+n];B=v[2+n:]
            a=actual.split()
            if sum(A)!=sum(B):return a==["NO"]
            if len(a)!=1+n*m or a[0]!="YES":return False
            a=list(map(int,a[1:]))
            return min(a)>=0 and [sum(a[i*m:(i+1)*m]) for i in range(n)]==A and [sum(a[j::m]) for j in range(m)]==B
        return actual.split()==expected.split()
    except (ValueError,TypeError):
        return False

def sandbox(lang, folder, inp):
    name="cpj-"+secrets.token_hex(12)
    # Fixed shell script; source and input are data, not command interpolation.
    compile_cmd="g++ -std=c++17 -O2 /src/main.cpp -o /tmp/main >/tmp/compile.out 2>/tmp/compile.err || { head -c 2048 /tmp/compile.err >&2; exit 91; }; " if lang=="cpp" else "python -I -B -m py_compile /src/main.py 2>/tmp/compile.err || true; "
    cmd="/tmp/main" if lang=="cpp" else "python -I -B /src/main.py"
    script="ulimit -f 128; "+compile_cmd+"timeout -k 1s 3s "+cmd+" >/tmp/out 2>/tmp/err; result=$?; head -c 65536 /tmp/out; head -c 2048 /tmp/err >&2; exit $result"
    args=["docker","run","--rm","--name",name,"--pull","never","--network","none","--read-only",
          "--tmpfs","/tmp:rw,exec,nosuid,nodev,size=64m,mode=1777","--memory","512m","--memory-swap","512m",
          "--cpus","1","--pids-limit","32","--cap-drop","ALL","--security-opt","no-new-privileges",
          "--user","65534:65534","--ulimit","nofile=64:64","--ulimit","fsize=65536:65536","--log-driver","none",
          "--mount","type=bind,src="+str(folder)+",dst=/src,readonly","-i","--entrypoint","/bin/sh",IMAGES[lang],"-c",script]
    try:
        r=subprocess.run(args,input=(inp+"\n").encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25)
        if r.returncode==0:return "OK",r.stdout.decode("utf-8",errors="replace"),""
        if r.returncode==91:return "CE","",r.stderr.decode("utf-8",errors="replace")[:1000]
        if r.returncode==124 or r.returncode==137:return "TLE","","Time or resource limit"
        if r.returncode==125:return "ERROR","","Docker unavailable or image missing"
        return "RE","",r.stderr.decode("utf-8",errors="replace")[:1000]
    except subprocess.TimeoutExpired:
        return "TLE","","Wall-time limit"
    finally:
        subprocess.run(["docker","rm","-f",name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,check=False)

def evaluate(job):
    key=(int(job["lesson"]),job["problem"])
    p=PROBLEMS.get(key)
    lang=job["language"]
    if p is None or lang not in IMAGES:return {"status":"ERROR","passed":0,"total":1,"message":"Problem not available on runner"}
    cases=p["samples"]
    passed=0
    with tempfile.TemporaryDirectory(prefix="cpjudge-") as t:
        folder=pathlib.Path(t)
        folder.chmod(0o755)
        source=folder/("main.py" if lang=="python" else "main.cpp")
        source.write_text(job["source"],encoding="utf-8")
        source.chmod(0o644)
        for i,(inp,out) in enumerate(cases,1):
            status,actual,msg=sandbox(lang,folder,inp)
            if status!="OK":return {"status":status,"passed":passed,"total":len(cases),"message":f"Sample {i}: {msg}"}
            if not valid(key[0],actual,out,inp):return {"status":"WA","passed":passed,"total":len(cases),"message":f"Sample {i}: output differs"}
            passed+=1
    return {"status":"SAMPLE_OK","passed":passed,"total":len(cases),"message":"Public sample tests passed; not official Accepted."}

def main():
    global TOKEN
    TOKEN=getpass.getpass("Private judge key: ").strip()
    if not re.fullmatch(r"[0-9a-f]{64}",TOKEN):raise SystemExit("Invalid judge key format")
    subprocess.run(["docker","info"],stdout=subprocess.DEVNULL,check=True,timeout=15)
    for img in IMAGES.values():subprocess.run(["docker","image","inspect",img],stdout=subprocess.DEVNULL,check=True,timeout=15)
    print("Judge online. Ctrl+C stops.")
    while True:
        try:
            job=request("/judge/claim",{}).get("job")
            if not job:time.sleep(8);continue
            try:result=evaluate(job)
            except Exception as e:
                result={"status":"ERROR","passed":0,"total":1,"message":type(e).__name__}
            result.update(id=job["id"],lease=job["lease"])
            print(job["id"],result["status"])
            request("/judge/result",result)
        except urllib.error.HTTPError as e:
            if e.code in (401,403):raise SystemExit("Judge key rejected")
            print("HTTP",e.code);time.sleep(15)
        except (OSError,ValueError,subprocess.SubprocessError) as e:
            print(type(e).__name__);time.sleep(15)

if __name__=="__main__":
    main()
