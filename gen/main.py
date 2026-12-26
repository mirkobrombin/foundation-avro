# Writes random schemas with a value each, as fastavro encodes them: the schema, the
# bytes, the value in JSON, the canonical schema and its fingerprint, a line each.
# Run it with: python main.py 1 150 > ../testdata/cases.txt
import sys,random,io,json,math,base64
import fastavro
from fastavro.schema import to_parsing_canonical_form, fingerprint
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
cnt=0
def name():
    global cnt; cnt+=1; return "N%d"%cnt
def sch(d,named,inunion=False):
    k=r.choice(["null","boolean","int","long","float","double","bytes","string","enum","fixed"]+(["array","map","record","union","record","ref"] if d>0 else []))
    if k=="union" and inunion: k="string"
    if k=="ref":
        if named: return r.choice(named)
        k="long"
    if k in("enum","fixed","record"):
        n=name(); s={"type":k,"name":n}
        ns=r.choice([None,None,"a.b","c"])
        if ns: s["namespace"]=ns
        if k=="enum": s["symbols"]=["S%d"%i for i in range(r.randint(1,5))]
        if k=="fixed": s["size"]=r.choice([0,1,4,16])
        if k=="record":
            inner=list(named) if not ns else [x for x in named if "." in x]
            s["fields"]=[{"name":"f%d"%i,"type":sch(d-1,[])} for i in range(r.randint(0,5))]
        return s
    if k=="array": return {"type":"array","items":sch(d-1,named)}
    if k=="map": return {"type":"map","values":sch(d-1,named)}
    if k=="union":
        out=[];seen=set()
        for i in range(r.randint(1,4)):
            s=sch(d-1,named,True); key=s if isinstance(s,str) else (s["type"] if s["type"] in("array","map") else s["name"])
            if key in seen: continue
            seen.add(key); out.append(s)
        return out
    return k
def val(s):
    if isinstance(s,list):
        b=r.choice(s); return val(b)
    k=s if isinstance(s,str) else s["type"]
    if k=="null": return None
    if k=="boolean": return r.random()<.5
    if k=="int": return r.choice([0,-1,1,63,64,-64,-65,2**31-1,-2**31,r.randint(-2**31,2**31-1)])
    if k=="long": return r.choice([0,-1,2**63-1,-2**63,r.randint(-2**63,2**63-1),r.randint(-300,300)])
    if k=="float": return r.choice([0.5,-1.25,1e10*1.0,float(r.randint(-2**20,2**20)),float('inf')])
    if k=="double": return r.choice([0.1,-1e300,5e-324,r.random(),float('-inf')])
    if k=="bytes": return bytes(r.randrange(256) for _ in range(r.randint(0,6)))
    if k=="string": return r.choice(["","a","è\n\"x\"","😀","x"*70])
    if k=="enum": return r.choice(s["symbols"])
    if k=="fixed": return bytes(r.randrange(256) for _ in range(s["size"]))
    if k=="array": return [val(s["items"]) for _ in range(r.choice([0,1,3]))]
    if k=="map": return {"k%d"%i:val(s["values"]) for i in range(r.choice([0,1,3]))}
    if k=="record": return {f["name"]:val(f["type"]) for f in s["fields"]}
def plain(v):
    if isinstance(v,bytes): return v.decode("latin-1")
    if isinstance(v,float):
        if v!=v: return "NaN"
        if math.isinf(v): return "Infinity" if v>0 else "-Infinity"
    if isinstance(v,list): return [plain(x) for x in v]
    if isinstance(v,dict): return {k:plain(x) for k,x in v.items()}
    return v
out=[]
while len(out)<N:
    s=sch(3,[])
    try:
        p=fastavro.parse_schema(s)
        v=val(s); b=io.BytesIO(); fastavro.schemaless_writer(b,p,v)
        b.seek(0); back=fastavro.schemaless_reader(b,p,None)
        canon=to_parsing_canonical_form(s)
        fp=fingerprint(canon,"CRC-64-AVRO")
    except Exception as e:
        continue
    out.append([json.dumps(s),b.getvalue().hex(),json.dumps(plain(back),ensure_ascii=False),canon,fp])
for o in out: print("\n".join(o))
