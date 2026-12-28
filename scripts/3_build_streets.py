import json,math,gzip,collections,os,shutil,warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape,box
from shapely.ops import unary_union,transform,linemerge
from shapely.validation import make_valid
from shapely.prepared import prep
import mapbox_vector_tile
from pmtiles.reader import Reader,MmapSource
r=Reader(MmapSource(open('sources/main-map-geojson/basemap.pmtiles','rb')))
Z=11;E=16384;N=2**Z
def gl(x,y,z=None):  # lonlat -> world z11 units*E
    return tuple((a+180)/360*N*E for a in x),tuple((1-math.asinh(math.tan(math.radians(b)))/math.pi)/2*N*E for b in y)
WB=transform(gl,shape(json.loads(open('docs/data/wb.json').read())[0]['geometry']))
m=1/(40075016*math.cos(math.radians(32))/N/E) # units per metre
AREA=make_valid(WB).simplify(20*m).buffer(2500*m); PA=prep(AREA)
shutil.rmtree('docs/streets',ignore_errors=True);os.makedirs('docs/streets')
RC={'motorway':6,'trunk':6,'primary':5,'secondary':4,'tertiary':3,'minor':2,'service':1,'track':0}
LC={'wood':'w','farmland':'f','grass':'g','sand':'s','rock':'r','wetland':'g'}
cnt=collections.Counter();idx=[];tot=0
def dec(z,x,y):
    d=r.get(z,x,y)
    if not d:return {}
    if d[:2]==b'\x1f\x8b':d=gzip.decompress(d)
    return mapbox_vector_tile.decode(d,default_options={'y_coord_down':True})
def lines(g):
    return [l for l in getattr(g,'geoms',[g]) if l.geom_type=='LineString' and l.length>4]
def enc(cs,X,Y):
    o=[];px=py=0
    for i,(a,b) in enumerate(cs):
        a=round(a-X*E);b=round(b-Y*E)
        if i and a==px and b==py: continue
        o+= [a-px,b-py];px,py=a,b
    return o
b=AREA.bounds
for X in range(int(b[0]//E),int(b[2]//E)+1):
  for Y in range(int(b[1]//E),int(b[3]//E)+1):
    if not PA.intersects(box(X*E,Y*E,(X+1)*E,(Y+1)*E)): continue
    R=collections.defaultdict(list);NM=collections.defaultdict(list);L=collections.defaultdict(list);W=[]
    for i in range(8):
      for j in range(8):
        tx,ty=X*8+i,Y*8+j;B=box(tx*E/8,ty*E/8,(tx+1)*E/8,(ty+1)*E/8)
        if not PA.intersects(B): continue
        t=dec(14,tx,ty);full=PA.contains(B);clip=B if full else B.intersection(AREA)
        def G(f,e): return transform(lambda x,y,z=None:(tuple((tx+a/e)*E/8 for a in x),tuple((ty+c/e)*E/8 for c in y)),shape(f['geometry']))
        for ln in('transportation','transportation_name'):
            for f in t.get(ln,{}).get('features',[]):
                p=f['properties'];c=p.get('class');cnt[ln,c]+=1
                if f['geometry']['type'] not in('LineString','MultiLineString'):continue
                if ln=='transportation' and c in RC: R[RC[c]]+=lines(G(f,t[ln]['extent']).intersection(clip))
                if ln!='transportation':
                    n=(p.get('name:he') or p.get('name') or '').strip()
                    if n and c in('primary','secondary','tertiary','minor','service'): NM[n]+=lines(G(f,t[ln]['extent']).intersection(clip))
        for f in t.get('water',{}).get('features',[]):
            g=make_valid(G(f,t['water']['extent'])).intersection(clip)
            if g.area>300*m*m:W.append(g)
    for i in range(2):
      for j in range(2):
        tx,ty=X*2+i,Y*2+j;t=dec(12,tx,ty)
        for f in t.get('landcover',{}).get('features',[]):
            c=f['properties'].get('class');cnt['lc',c]+=1
            if c not in LC:continue
            e=t['landcover']['extent'];g=make_valid(transform(lambda x,y,z=None:(tuple((tx+a/e)*E/2 for a in x),tuple((ty+q/e)*E/2 for q in y)),shape(f['geometry']))).intersection(box(tx*E/2,ty*E/2,(tx+1)*E/2,(ty+1)*E/2)).intersection(AREA)
            if g.area>4000*m*m:L[LC[c]].append(g)
    out=[]
    def polys(k,gs,tol):
        u=unary_union(gs).simplify(tol*m)
        for q in getattr(u,'geoms',[u]):
            if q.geom_type=='Polygon' and q.area>3000*m*m: out.append([k]+[enc(x.coords,X,Y) for x in [q.exterior,*[h for h in q.interiors if box(*h.bounds).area>6000*m*m]]])
    for c in 'fgsrw':
        if L[c]:polys(c,L[c],12)
    if W:polys('W',W,4)
    for c in sorted(R):
        u=unary_union(R[c]);u=linemerge(u) if u.geom_type=='MultiLineString' else u
        for l in lines(u):
            if c<2 and l.length<25*m:continue
            out.append([c,enc(l.simplify(2.5*m).coords,X,Y)])
    for n,v in NM.items():
        u=unary_union(v);u=linemerge(u) if u.geom_type=='MultiLineString' else u
        ls=sorted(lines(u),key=lambda l:-l.length)[:4]
        for l in ls:
            if l.length<60*m:continue
            k=l.interpolate(.5,normalized=True);a=l.interpolate(max(0,l.length/2-30*m));z=l.interpolate(min(l.length,l.length/2+30*m))
            out.append(['n',n,round(k.x-X*E),round(k.y-Y*E),round(math.degrees(math.atan2(z.y-a.y,z.x-a.x))),round(l.length/m)])
    if not out:continue
    s='[\n'+',\n'.join(json.dumps(o,ensure_ascii=False,separators=(',',':')) for o in out)+'\n]';open(f'docs/streets/{X}-{Y}.json','w').write(s);idx.append(f'{X}-{Y}');tot+=len(s);0 and print(collections.Counter(str(o[0]) for o in out))
RD=[json.loads(l.rstrip(',\n')) for l in open('docs/data/roads.json') if l.startswith('{')]
def inv(x,y,z=None): return tuple(a/N/E*360-180 for a in x),tuple(math.degrees(math.atan(math.sinh(math.pi*(1-2*b/N/E)))) for b in y)
out=[]
for f in RD:
    if 'i' in f['properties']: continue
    g=transform(gl,shape(f['geometry']))
    for i,h in((1,g.intersection(AREA)),(0,g.difference(AREA))):
        ls=[[[round(a,5),round(b,5)] for a,b in transform(inv,l).coords] for l in lines(h)]
        if ls: out.append(json.dumps({'type':'Feature','properties':{**f['properties'],'i':i},'geometry':{'type':'MultiLineString','coordinates':ls}},separators=(',',':')))
if out: open('docs/data/roads.json','w').write('[\n'+',\n'.join(out)+'\n]')
import re
h=open('docs/index.html').read();h=re.sub(r'SI=new Set\(\[.*?\]\)',lambda _:'SI=new Set('+json.dumps(idx)+')',h,count=1);open('docs/index.html','w').write(h);print(len(idx),tot/1e6,cnt)
