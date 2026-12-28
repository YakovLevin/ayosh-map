import json,re,math,collections,difflib,warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape,mapping,box,Point,LineString
from shapely.ops import unary_union,transform,linemerge
from shapely.validation import make_valid
from shapely.strtree import STRtree
_lm=linemerge
linemerge=lambda u:_lm(u) if u.geom_type=='MultiLineString' else u
import pyproj,mapbox_vector_tile,gzip
from pmtiles.reader import Reader,MmapSource
F=pyproj.Transformer.from_crs(4326,2039,always_xy=True).transform; I=pyproj.Transformer.from_crs(2039,4326,always_xy=True).transform
P=lambda f:json.load(open('sources/main-map-geojson/'+f))['features']
R='sources/Palestine-Land-Loss/web/public/data/'
m=lambda g:transform(F,g)
def he(s):
    try: return (s or '').encode('latin1').decode('cp1255').strip()
    except Exception: return (s or '').strip()
def poly(g):
    g=make_valid(g)
    if g.geom_type=='GeometryCollection': g=unary_union([x for x in g.geoms if 'Polygon' in x.geom_type])
    return g
def rnd(c): return [rnd(x) for x in c] if isinstance(c[0],(list,tuple)) else [round(c[0],5),round(c[1],5)]
def out(name,feats,tol=4):
    L=[]
    for g,p in feats:   # g metric
        if tol: g=g.simplify(tol)
        if g.is_empty: continue
        w=transform(I,g); q=mapping(w)
        L.append(json.dumps({'type':'Feature','properties':{k:v for k,v in p.items() if v not in(None,'')},'geometry':{'type':q['type'],'coordinates':rnd(q['coordinates'])}},ensure_ascii=False,separators=(',',':')))
    open(f'docs/data/{name}.json','w').write('[\n'+',\n'.join(L)+'\n]'); print(name,len(L),sum(map(len,L))//1000,'KB')
# Oslo
names={'A':'A','H1':'A','B':'B','Nature Reserve':'BR','C':'C','H2':'H2','Israeli Declared East Jerusalem':'EJ',"No Man's Land":'NML'}
G=collections.defaultdict(list)
raw=[]
for x in json.load(open(R+'oslo_areas.geojson'))['features']:
    g=m(poly(shape(x['geometry']))); k=x['properties']['oslo_class']; G[names[k]].append(g); raw.append((k,g))
O={k:unary_union(v) for k,v in G.items()}
tot=sum(g.area for g in O.values()); print({k:(round(g.area/1e6,1),round(100*g.area/tot,1)) for k,g in O.items()},tot/1e6)
WB=unary_union([g.buffer(8) for g in O.values()]).buffer(-8)
bt=unary_union([m(poly(shape(x['geometry']))) for x in P('area-a.geojson')]); print('A symdiff vs btselem km2',O['A'].symmetric_difference(bt).area/1e6)
out('oslo',[(g,{'c':names[k],'h':1 if k=='H1' else None}) for k,g in raw],3)
out('wb',[(WB,{})],3)
wb5=WB.buffer(1500)
clip=lambda g:poly(g.intersection(WB))
# barrier
st={'Constructed':'built','Under Construction':'under','Projected':'planned'}
bar=collections.defaultdict(list)
for x in P('barrier-2016.geojson'):
    s=st.get(x['properties']['Status'])
    if s: bar[(s,'wall' if x['properties']['Type']=='Concrete' else 'fence' if x['properties']['Type'] else '')].append(m(shape(x['geometry'])))
fe=[]
for (s,t),v in bar.items():
    u=unary_union(v); u=linemerge(u) if u.geom_type=='MultiLineString' else u; print('barrier',s,t,round(u.length/1000)); fe.append((u,{'s':s,'t':t}))
out('barrier',fe,4)
out('firing',[(clip(m(poly(shape(x['geometry'])))),{'n':x['properties'].get('FIRE_NAME'),'d':x['properties'].get('SIGN_DATE')}) for x in P('firing_zones.geojson')],6)
out('reserves',[(clip(m(poly(shape(x['geometry'])))),{'n':he(x['properties'].get('Full_Heb_N') or x['properties'].get('HEB_NAME')),'t':he(x['properties'].get('Type')),'s':he(x['properties'].get('Status'))}) for x in P('res_and_parks.geojson')],8)
print(collections.Counter((he(x['properties'].get('Type')),he(x['properties'].get('Status'))) for x in P('res_and_parks.geojson')))
out('juris',[(unary_union([poly(m(poly(shape(x['geometry'])))) for x in P('settlements-muni-border.geojson')]),{})],12)
# names scrub (private individuals)
FX={'אברי רן גבעות עולם':'גבעות עולם','חוות ארץ הצבי (צבי לקס)':'חוות ארץ הצבי','מרום שמואל - החווה של קוקו':'מרום שמואל','חוות שומרי העמק - חוות עמיחי':'חוות שומרי העמק'}
PRIV=['של שבתאי','ניסים','איתמר כהן','יששכר מן','זהר סבאח','צבי בר יוסף','אופנהיימר','שמחוביץ','אליאב ליבי','של בודי','סקאלי','בן גיגי','אוחנה','חנינא','מתניה קיציס','של נריה','לוציפר','מגנזי']
def nm(h):
    h=re.sub(r'\s+',' ',(h or '').strip()); h=FX.get(h,h)
    return ('חווה (שם פרטי הושמט)' ,1) if any(p in h for p in PRIV) else (h,0)
# settlements
lab=[(m(shape(x['geometry'])),x['properties']) for x in P('labels-israeli.geojson')]
TY={'Settlement':'set','התנחלות':'heb','Outpost':'out','Ouptost':'out','Industrial Area':'ind','Tourism':'tour','Touristic Site':'tour','Other':'tour','Planned':'plan'}
S=[]
src=P('settlements-border.geojson')
for x in src:
    p=x['properties']; g=poly(m(poly(shape(x['geometry']))))
    if not p.get('Name'):
        print('unnamed',transform(I,g.centroid).coords[0],g.area); 
        c=transform(I,g.centroid); 
        p={'Name':'שא-נור','NameEng':'Sa-Nur','Type':'Settlement'} if abs(c.x-35.21)<.03 and abs(c.y-32.36)<.03 else None
        if not p: continue
    n,pr=nm(p['Name']); 
    ar=next((l['arabic'] for q,l in lab if l['type'].startswith('Settlement') and (l['hebrew'].strip()==p['Name'].strip()) and q.distance(g)<1500),'')
    S.append((g,{'n':n,'e':'' if pr else (p.get('NameEng') or '').strip(),'a':'' if pr else ar,'t':TY[p.get('Type')],'y':p.get('Time') or None,'k':round(g.area/1e6,2)}))
if not any(p['n']=='שא-נור' for _,p in S):
    for x in P('settlements.geojson'):
        if x['properties'].get('name')=='sa-nur': S.append((m(poly(shape(x['geometry']))),{'n':'שא-נור','e':'Sa-Nur','t':'set'}))
NOTE={'כדים':'פונה ב-2005; הקבינט אישר הקמה מחדש בדצמבר 2025','גנים':'פונה ב-2005; הקבינט אישר הקמה מחדש בדצמבר 2025','שא-נור':'פונה ב-2005; הקבינט אישר הקמה מחדש במאי 2025'}
for g,p in S:
    if p['n'] in NOTE: p['x']=NOTE[p['n']]
for x in P('ej-settlements.geojson'):
    p=x['properties']; g=m(poly(shape(x['geometry'])))
    n=he(p.get('Hebrew') or p.get('Name_heb')); 
    if not n or g.area<1: continue
    if any(q['n']==n and h.distance(g)<3000 for h,q in S): n='' 
    if not n: continue
    if 'משטרת' in n or 'Government' in str(p.get('Name')): continue
    S.append((g,{'n':n,'e':p.get('English') or p.get('Name') or '','t':'ej','k':round(g.area/1e6,2)}))
print(collections.Counter(p['t'] for _,p in S)); out('settlements',S,3)
# outposts points
ST=[(g,p) for g,p in S]
pts=[]
def add(g,n,y,s,e='',a=''):
    if not wb5.contains(g): return
    n,pr=nm(n)
    if any(q.distance(g)<300 for q,_ in pts): return
    if any(pg.distance(g)<120 for pg,p in ST if p['t'] in('out','heb') or p['n']==n or p['n'].replace('-',' ')==n): return
    pts.append((g,{'n':n,'e':'' if pr else e,'a':'' if pr else a,'t':'out','y':y or None,'x':s if s and 'הוכשר' in s else None,'x2':None}))
for x in P('outposts.geojson'):
    p=x['properties']; add(m(shape(x['geometry'])),p['hebrew'],p['year'],re.sub('ב202$|202$','',p['status']).strip(' ב') if 'הוכשר' in p['status'] else '',p['english'],p['arabic'])
for x in P('outposts-he.geojson'):
    add(m(shape(x['geometry'])),x['properties']['name'],None,'')
for g,p in pts:
    if p['n']=='חומש': p['x']='פונה ב-2005; הקבינט אישר הקמה מחדש במאי 2025'
for g,l in lab:
    if l['type']=='Settlement Enclave in Hebron': pts.append((g,{'n':l['hebrew'],'e':l['english'],'a':l['arabic'],'t':'heb'}))
out('outposts',pts,0)
# palestinian
norm=lambda s:re.sub(r'^ال|(?<=\s)ال|[\s\W\u064b-\u0652]','',re.sub('[أإآ]','ا',s or '').replace('ة','ه').replace('ى','ي').replace('ال',' ال').strip()) 
L=[(m(shape(x['geometry'])),x['properties']) for x in json.load(open(R+'localities.geojson'))['features']]
L=[(g,norm(p['names'].get('arabic')),p,next((y['value'] for y in p['population'] if y['year']==2017),None)) for g,p in L if p.get('population')]
L=[l for l in L if l[3]]
pal=[];used={}
cand=[]
A=[(m(shape(x['geometry'])),x['properties']) for x in P('labels-palestinian.geojson')]
A=[(g,p) for g,p in A if WB.buffer(300).contains(g) and (p.get('hebrew') or '').strip()]
for i,(g,p) in enumerate(A):
    for j,(q,na,lp,v) in enumerate(L):
        d=q.distance(g)
        if d<3000:
            r=difflib.SequenceMatcher(None,norm(p.get('arabic')),na).ratio()
            if r>.72: cand.append((d-3000*r,i,j))
gi={};uj=set()
for c,i,j in sorted(cand):
    if i in gi or j in uj: continue
    gi[i]=j;uj.add(j)
for i,(g,p) in enumerate(A):
    j=gi.get(i); pal.append((g,{'n':p['hebrew'].strip(),'e':(p.get('english') or '').strip(),'a':(p.get('arabic') or '').strip(),'p':L[j][3] if j is not None else None,'j':1 if O['EJ'].contains(g) else None}))
print('pal',len(pal),'pop matched',len(gi),sum(L[j][3] for j in gi.values()),'of',sum(l[3] for l in L if WB.contains(l[0])))
print('unmatched big',[(L[j][2]['name'],L[j][3]) for j in range(len(L)) if j not in uj and WB.contains(L[j][0]) and L[j][3]>4000])
print(sorted([(p['p'],p['n']) for _,p in pal if p['p']],reverse=True)[:30])
out('pal',pal,0)
bu=[clip(m(poly(shape(x['geometry'])))) for x in P('built-up-area-palestinian.geojson')]
out('palbuilt',[(g,{}) for g in bu if g.area>500],5)
# checkpoints
import html
C=[]
def ck(f,kind):
    for x in P('expanded/'+f):
        g=m(shape(x['geometry'])); p=x['properties']
        if not wb5.contains(g): continue
        t=kind
        ft=p.get('field_checkpoint_type')
        if ft: t='int' if 'Internal' in ft else 'dirt' if 'Dirt' in ft and 'gate' not in ft else 'gateo' if 'Open' in ft else 'gatec'
        C.append((g,{'n':html.unescape(p['name']).strip(),'t':t,'o':1 if ft else None}))
ck('checkpoints-last.json','cross');ck('checkpoints-internal-perm.json','perm');ck('checkpoints-internal-int.json','part');ck('checkpoints-2024-map-geojson.json','')
print(collections.Counter(p['t'] for _,p in C)); out('checkpoints',C,0)
# context
BB=box(34.55,31.1,35.95,32.8); r=Reader(MmapSource(open('sources/main-map-geojson/basemap.pmtiles','rb')))
def tiles(z,W0=34.55,E0=35.95,N0=32.8,S0=31.1):
    n=2**z; X=lambda l:int((l+180)/360*n); Y=lambda a:int((1-math.asinh(math.tan(math.radians(a)))/math.pi)/2*n)
    for tx in range(X(W0),X(E0)+1):
        for ty in range(Y(N0),Y(S0)+1):
            d=r.get(z,tx,ty)
            if d: 
                if d[:2]==b'\x1f\x8b': d=gzip.decompress(d)
                yield tx,ty,n,mapbox_vector_tile.decode(d,default_options={'y_coord_down':True})
def geo(g,e,tx,ty,n): 
    return transform(lambda x,y,z=None:(tuple((tx+a/e)/n*360-180 for a in x),tuple(math.degrees(math.atan(math.sinh(math.pi*(1-2*(ty+b/e)/n)))) for b in y)),g)
RD=collections.defaultdict(list);RF=collections.defaultdict(list);WA=[];WW=[]
for tx,ty,n,t in tiles(12,34.3,36.35,33.0,30.8):
    for ln in('transportation','transportation_name'):
        if ln not in t: continue
        e=t[ln]['extent']; bx=box(0,0,e,e)
        for f in t[ln]['features']:
            c=f['properties'].get('class')
            if c not in('motorway','trunk','primary','secondary') or f['properties'].get('ramp'): continue
            g=shape(f['geometry']).intersection(bx)
            if g.is_empty or 'Line' not in g.geom_type: continue
            g=m(geo(g,e,tx,ty,n))
            if ln=='transportation': RD[c].append(g)
            elif f['properties'].get('ref'): RF[f['properties']['ref']].append(g)
for tx,ty,n,t in tiles(11,33.82,36.38,33.3,30.6):
    if 'water' in t:
        e=t['water']['extent']
        for f in t['water']['features']:
            g=poly(shape(f['geometry'])).intersection(box(0,0,e,e))
            if not g.is_empty and 'Poly' in g.geom_type: WA.append(m(geo(g,e,tx,ty,n)))
    if 'waterway' in t:
        e=t['waterway']['extent']
        for f in t['waterway']['features']:
            if f['properties'].get('class')=='river':
                g=shape(f['geometry']).intersection(box(0,0,e,e))
                if not g.is_empty and 'Line' in g.geom_type: WW.append((f['properties'].get('name:he') or f['properties'].get('name') or '',m(geo(g,e,tx,ty,n))))
flat=lambda v:[y for x in v for y in getattr(x,'geoms',[x]) if y.geom_type=='LineString']
fe=[]
for c,v in RD.items():
    u=linemerge(unary_union(flat(v))); fe.append((u,{'c':c}))
out('roads',fe,26)
lb=[]
for ref,v in RF.items():
    if not re.fullmatch(r'\d{1,4}',ref): continue
    u=linemerge(unary_union(flat(v)))
    for l in getattr(u,'geoms',[u]):
        if l.length<1200: continue
        k=max(1,int(l.length/14000))
        for i in range(k): lb.append((l.interpolate((i+.5)/k,normalized=True),{'r':ref}))
kept=[]
lb.sort(key=lambda t:not WB.contains(t[0]))
for g,p in lb:
    if all(q['r']!=p['r'] or h.distance(g)>4000 for h,q in kept): kept.append((g,p))
out('roadrefs',kept,0)
w=unary_union([g.buffer(2) for g in WA]); w=[g for g in getattr(w,'geoms',[w]) if g.area>150000]
out('water',[(unary_union(w),{})],12)
print(collections.Counter(n for n,_ in WW).most_common(12))
jr=[g for n,g in WW if 'ירדן' in n]
out('river',[(linemerge(unary_union(flat(jr))),{})],8)
ctx=[]
for g,l in lab:
    if l['type']=='Israeli City' and not WB.contains(g): ctx.append((g,{'n':l['hebrew'].strip(),'e':l['english']}))
print([p['n'] for _,p in ctx])
out('context',ctx,0)
