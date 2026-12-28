import openpyxl,json,re
k=lambda s:re.sub(r"[\u0591-\u05c7\u202c\s\"'׳״\-–.()]",'',s or '').replace('קרית','קריית').replace('יי','י').replace('וו','ו')
AL={'מיצד':'אספר','ביתיתיר':'מצדותיהודה','ביתרעילית':'ביתרעלית','גבעבנימין':'גבעבנימיןאדם','ביתחגי':'חגי','הרברכה':'ברכה','כפרהאורנים':'כפראורנים','נעמה':'נעמי','מעלהחבר':'פניחבר','לבנה':'שני','טנאעומרים':'טנא','שערתקוה':'שערתקוה'}
nk=lambda s:AL.get(k(s),k(s))
new={nk(a.rsplit(' ',1)[0]):int(a.rsplit(' ',1)[1]) for a in open('scripts/population_2024.txt').read().strip().split(';')}
old={nk(r[1]):(int(str(r[2]).replace(',','')) if r[2] else None,r[3],r[4]) for r in openpyxl.load_workbook('sources/israel_settlements/israeli_settlements_wikipedia.xlsx',data_only=True).active.iter_rows(values_only=True)}
RG={'Shomron':'שומרון','Mateh Binyamin':'בנימין','Binyamin':'בנימין',"Bik'at HaYarden":'בקעת הירדן','Gush Etzion':'גוש עציון','Har Hebron':'הר חברון','Megilot':'מגילות ים המלח'}
for n,(o,_,_) in old.items():
    v=new.get(n)
    if v is None: print('no 2024',n)
    elif o and not .75<v/o<1.8: print('ratio',n,o,v,round(v/o,2))
L=open('docs/data/settlements.json').read().strip()[1:-1].strip().split(',\n'); O=[];seen=set()
for l in L:
    f=json.loads(l);p=f['properties'];n=k(p['n'])
    if p['t']=='set':
        if n in new: p['p']=new[n];seen.add(n)
        if n in old:
            o,y,c=old[n]
            if o:p['o']=o
            if p['n']!='מעלה אדומים' and c in RG:p['g']=RG[c]
            if n=='טלמון':p['y']=y
            elif y!=p.get('y'):p['y2']=y
    if p['n']=='כוכב יעקב':p['x']='תל ציון נספרת כיום בנפרד, ולכן הנתון נמוך מהקודם'
    O.append(json.dumps(f,ensure_ascii=False,separators=(',',':')))
print('placed',len(seen),'missing',set(new)-seen,'sum24',sum(new.values()),sum(v[0] or 0 for v in old.values()))
open('docs/data/settlements.json','w').write('[\n'+',\n'.join(O)+'\n]')
