"""Run repository-authored reference solutions only (not student uploads).
Requires Python 3.10+ and g++ with C++17; uses subprocess timeouts.
Usage: python tests/check_samples.py
"""
import json, pathlib, re, subprocess, sys, tempfile
root=pathlib.Path(__file__).resolve().parents[1]
data=json.loads(re.sub(r'^window\.CURRICULUM\s*=\s*', '', (root/'curriculum.js').read_text(encoding='utf-8').strip()).rstrip(';'))
assert len(data['lessons'])==32 and len(data['modules'])==8
count=0
def validate(lid, pid, actual, expected, inp):
    if lid==12:
        n=int(inp); a=actual.split()
        if n in (2,3): return a==['NO']
        a=list(map(int,a));return sorted(a)==list(range(1,n+1)) and all(abs(x-y)!=1 for x,y in zip(a,a[1:]))
    if lid==32:
        v=list(map(int,inp.split()));n,m=v[:2];A=v[2:2+n];B=v[2+n:];a=actual.split()
        if sum(A)!=sum(B):return a==['NO']
        if not a or a[0]!='YES' or len(a)!=1+n*m:return False
        a=list(map(int,a[1:]));return min(a)>=0 and [sum(a[i*m:(i+1)*m]) for i in range(n)]==A and [sum(a[j::m]) for j in range(m)]==B
    return actual.split()==expected.split()
for l in data['lessons']:
    lid=l['id'];c=data['content'][str(lid)]
    assert l['ready'] and c['problems'] and c['quiz']
    for q in c['quiz']:assert 0<=q[2]<len(q[1])
    for p in c['problems']:
        with tempfile.TemporaryDirectory() as t:
            t=pathlib.Path(t); py=t/'main.py';cpp=t/'main.cpp';exe=t/'main'
            py.write_text(p['py'],encoding='utf-8');cpp.write_text(p['cpp'],encoding='utf-8')
            subprocess.run(['g++','-std=c++17','-O2',str(cpp),'-o',str(exe)],check=True,timeout=45)
            for cmd in ([sys.executable,str(py)],[str(exe)]):
                for inp,out in p['samples']:
                    r=subprocess.run(cmd,input=inp+'\n',text=True,capture_output=True,check=True,timeout=5)
                    assert validate(lid,p['id'],r.stdout,out,inp), (lid,p['id'],cmd,inp,out,r.stdout)
                    count+=1
print(f'{count} sample checks passed')
