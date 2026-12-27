"""Make mod/women.csv: 18 clubs of the women's Série A1 2026.
Minutes, starts and goals: github.com/1921riuler/brasileirao-feminino (dados.json). Positions, ages: github.com/Jefferson227/match-simulator (teams-womens.json).
mkwomen.py dados.json teams-womens.json out-dir"""
import json,csv,sys,re,unicodedata,collections
D,T,OUT=sys.argv[1:4]
A=lambda s:unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode()
# team order on the menu = final table of the league phase; (name, source 1, source 2, points)
CL=[('Sao Paulo','São Paulo','São Paulo',41),('Corinthians','Corinthians','Corinthians',38),('Palmeiras','Palmeiras','Palmeiras',36),('Ferroviaria','Ferroviária','Ferroviária',31),('Flamengo','Flamengo','Flamengo',30),('Bahia','Bahia','Bahia',29),
('Cruzeiro','Cruzeiro','Cruzeiro',28),('Gremio','Grêmio','Grêmio',27),('Internacional','Internacional','Internacional',27),('Bragantino','Bragantino','Red Bull Bragantino',26),('Fluminense','Fluminense','Fluminense',26),('Santos','Santos','Santos',23),
('Atletico-MG','Atlético-MG','Atlético Mineiro',16),('Mixto','Mixto','Mixto',12),('Juventude','Juventude','Juventude',11),('America-MG','América-MG','América Mineiro',7),('Vitoria','Vitória','Vitória',7),('Botafogo','Botafogo','Botafogo',5)]
RB='Gi Fernandes|Bruna Calderan|Fe Palermo|Monalisa|Katrine|Leticia Santos|Paulinha|Gisseli|Kati|Fabi Simoes|Maiza Piovesan'.split('|')
LB='Tamires|Juliete|Bia Menezes|Jucinara|Fatima Dutra|Raissa Bahia|Barraca|Dani Barao|Leticia Alves|A. Guzman|Yasmin'.split('|')
# names the two sources spell too differently: (club, source 1) -> source 2, or a bare position
SAME={('Ferroviaria','Andressa Pereira'):'Andressa Rosa',('Ferroviaria','Duda Freitas'):'Dudinha Freitas',('Bragantino','Je Soares'):'Jéssica Soares',('Botafogo','Rita Bova'):'Rita Bove',('Botafogo','Julia Moreira'):'Júllia Moreira',('Atletico-MG','Ju Pacheco'):'Juliana Pacheco',('Sao Paulo','Vi Amaral'):'Vitória Amaral',('America-MG','P. Cristina'):'Pâmella',('Flamengo','Kaylane'):'Kaylane Melo',('Vitoria','Sassa'):'Sassá Martins',('Corinthians','D. Rodriguez'):'Dayana Rodríguez',('Corinthians','Vic Albuquerque'):'Victória Albuquerque',('Palmeiras','G. Landazury'):'Greicy Landazury',('Palmeiras','Brena Carolina'):'Brena',('Palmeiras','Pati Maldaner'):'Patrícia Maldaner',('Palmeiras','Fe Palermo'):'Fernanda Palermo',('Palmeiras','Rhayanna'):'Rhay Coutinho',('Palmeiras','Duda'):'Duda Santos',('Cruzeiro','Marilia'):'Marília Furiel',('Internacional','Lele'):'Lelê',('Internacional','Pati Llanos'):'Paty Llanos',('Internacional','Catyellen'):'Caty',('Internacional','S. Jaimes'):'Sole Jaimes',
('Flamengo','Leticia'):'Leticia Oliveira',('Flamengo','Mariana'):'Mariana Fernandes',('Bahia','Dani'):'Dany Silva',('Bahia','Sena Taty'):'Taty Sena',('Sao Paulo','Isa'):'Isabelle Guimarães',('Sao Paulo','Clara'):'Ana Clara',('Bragantino','Leticia'):'Letícia Rodrigues',('Mixto','Joyce'):'Joycinha',('Botafogo','J. R. Tailane d.'):'Tailane',('Botafogo','Thaynara'):'Thaynara Cristina',('Fluminense','Debora Sorriso'):'Sorriso',('Santos','E. Bonifacio'):'Evelin Bonifácio',('Santos','Isabela'):'Isa Cardoso',('Vitoria','V. Moura'):'Vick Moura',('Vitoria','Mari Pires'):'Mariana Pires',('Vitoria','Lana'):'Laninha Alves',('Vitoria','Katyelle'):'Katy',('Mixto','Debora'):'Débinha',('Ferroviaria','Camila'):'Camila Soares',('Ferroviaria','Vendito'):'Natalia Vendito',('Gremio','Gisele'):'Gisele Silva',('Gremio','Pini'):'Camila Pini'}
SHOW={'M. Del Trecco':'DelTrecc','D. E. Benitez Cabrera':'D.Benit.','Milena Bispo':'M.Bispo','Laura Maria':'Laura M.','Carol Baiana':'Baiana','Dos Santos':'D.Santos','Je Soares':'J.Soares','Taysa Félix':'T.Felix','Vanessinha':'Vaness.','Roqueline':'Roquel.','Vic Albuquerque':'V.Albuq.','Gabi Zanotti':'Zanotti','Duda Sampaio':'D.Sampai','Bia Zaneratto':'Zanerat.','Taina Maranhao':'T.Maran.','Jaqueline Ribeiro':'Jaque','Andressinha':'Andress.','Brena Carolina':'Brena','Byanca Brasil':'Byanca','J. R. Tailane d.':'Tailane','Cristiane':'Cristia.','Andressa Alves':'And.Alve','Andressa Pereira':'Andressa','Thais Ferreira':'T.Ferre.','Thais Regina':'T.Regina','Gi Fernandes':'G.Fernan','Crivelari':'Crivela.','Bruna Calderan':'Calderan','Vivi Holzel':'V.Holzel','Mariana Santos':'M.Santos','Valeria Cantuario':'Cantuar.','Pati Llanos':'P.Llanos','Vitoria Calhau':'Calhau','Vanessa Pipoca':'Pipoca','Debora Bebe':'D.Bebe','S. Jaimes':'S.Jaimes','D. Rodriguez':'D.Rodri.','V. Preininger':'Preinin.','Fatima Dutra':'F.Dutra','Bell Silva':'B.Silva','Iasmin Paixao':'Iasmin','Fe Palermo':'Palermo','Sena Taty':'T.Sena','A. Caroline Atta Tomm':'A.Tomm'}
short_last='silva santos souza sousa lima alves martins ferreira oliveira ribeiro rodrigues soares costa pereira cristina caroline cruz lopes'.split()
def short(n):
    if n in SHOW: return SHOW[n]
    a=re.sub(r"[^A-Za-z .'-]",'',A(n)).strip()
    if len(a)<=8: return a
    w=[x for x in a.split() if x.lower() not in('de','da','do','dos')]
    if len(w)==1: return a[:7]+'.'
    if len(w[0])<=2 and w[0].endswith('.'): c=w[0]+w[1]
    elif w[-1].lower() in short_last or len(w[0])<=5: c=w[0][0]+'.'+w[-1]
    else: c=w[0] if len(w[0])<=8 else w[0][:7]+'.'
    return c if len(c)<=8 else c[:7]+'.'
S1=[p for p in json.load(open(D))['jogadoras'] if p['ano']==2026]; S2={t['shortName']:t['players'] for t in json.load(open(T))[:18]}
def words(n): return set(re.sub(r'[.]','',A(n)).lower().split())
def same(a,b):
    if a==b: return 3
    wa,wb=words(a),words(b); x=wa&wb; full=[w for w in x if len(w)>2]
    if not full: return 0
    rest=(wa-x,wb-x)
    if not rest[0] or not rest[1]: return 2
    i={w[0] for w in rest[0] if len(w)==1}; return 2 if i & {w[0] for w in rest[1]} else 0
MEAN={'GK':[6,6,5,3,6,4,4.5,6,6],'DF':[6.4,5.6,6.4,4.4,6.6,5,5,6.6,6.4],'MF':[6.4,6.3,5.6,6.3,6.2,6.6,6.4,5.8,6.8],'FW':[7,6.8,6,6.6,6.2,6,6.7,6,6.4]}
LAY={'4-4-2':('RB CB CB LB','DM CM CM AM','CF CF'),'4-3-3':('RB CB CB LB','CM DM CM','RW CF LW'),'4-5-1':('RB CB CB LB','DM CM AM CM CM','CF')}
STD={'4-4-2':[1,2,3,4,6,5,8,7,10,9,11],'4-3-3':[1,2,3,4,6,8,5,10,7,9,11],'4-5-1':[1,2,3,4,6,5,8,10,7,11,9]}
club1=lambda p:'Bragantino' if p['id']==77258 else p['time'].split(' / ')[0]    # after a move the current club comes first
rows=[];form={}
for ti,(nm,s1,s2,pts) in enumerate(CL):
    sq=[];used=set()
    for p in sorted((p for p in S1 if club1(p)==s1),key=lambda p:-p['minutos']):
        n=p['jogadora'];want=SAME.get((nm,n));c=[(3 if q['name']==want else 0) if want else same(n,q['name']) for q in S2[s2]];b=max(c)
        hit=[q for q,x in zip(S2[s2],c) if x==b] if b else []
        hit=[q for q in hit if q['name'] not in used] or hit
        if len(hit)!=1: print('??',nm,n,p['minutos'],[q['name']+'/'+q['position'] for q in hit])
        if not hit: continue
        q=hit[0];used.add(q['name']);sq.append(dict(n=n,g=q['position'],age=q['age'] or 25,m=p['minutos'],s=p['titular'],gl=p['gols'],full=A(q['name'])))
    for q in S2[s2]:                                  # squad members without a league game
        if q['name'] not in used: sq.append(dict(n=q['name'],g=q['position'],age=q['age'] or 25,m=0,s=0,gl=0,full=A(q['name'])))
    G={g:[p for p in sq if p['g']==g] for g in MEAN}
    top=[p for p in sq if p['g']!='GK'][:10];nf=sum(p['g']=='FW' for p in top);f='4-3-3' if nf>=3 else '4-4-2' if nf==2 else '4-5-1'
    form[nm]=f;d,mi,fw=(x.split() for x in LAY[f]);xi=[(G['GK'][0],'GK')]
    dd=G['DF'];ok=[p for p in dd if p['m']>=.45*dd[0]['m']];r=[p for p in ok if p['n'] in RB][:1];l=[p for p in ok if p['n'] in LB and p not in r][:1];c=[p for p in dd if p not in r+l][:4-len(r+l)]
    if not r: r=[c.pop()]
    if not l: l=[c.pop()]
    xi+=[(r[0],'RB'),(c[0],'CB'),(c[1],'CB'),(l[0],'LB')]
    ms=G['MF'][:len(mi)];o=sorted(ms,key=lambda p:p['gl']/max(p['m'],1));am=o.pop() if 'AM' in mi else None;dm=o.pop(0);o=iter(o)
    xi+=[(dm if x=='DM' else am if x=='AM' else next(o),x) for x in mi]
    fs=G['FW'][:len(fw)];o=sorted(fs,key=lambda p:-p['gl']);cf=[o.pop(0) for x in fw if x=='CF'];o=iter(o);cf=iter(cf);xi+=[(next(cf) if x=='CF' else next(o),x) for x in fw]
    inn=[p for p,_ in xi];rest=[p for p in sq if p not in inn];gk2=[p for p in rest if p['g']=='GK'][0];rest=[p for p in rest if p['g']!='GK'];b=[]
    for g,k in(('DF',2),('MF',2),('FW',2)): b+=[p for p in rest if p['g']==g][:k]
    b+=[p for p in rest if p not in b][:8-len(b)];b.sort(key=lambda p:['DF','MF','FW'].index(p['g']))
    L=xi+[(gk2,'GK')]+[(p,{'DF':'CB','MF':'CM','FW':'CF'}[p['g']]) for p in b]
    base=58+pts*.42;seen=set();num=STD[f]+[12]+list(range(13,21))
    maxm=max(p['m'] for p in sq)
    for i,(p,pos) in enumerate(L):
        g90=p['gl']*90/max(p['m'],450);o=base+5*(p['m']/maxm-.55)+(min(g90,.8)*11 if g in('MF','FW') or p['g']!='DF' else min(g90,.3)*6)+(1 if p['gl']>=7 else 0)
        dev=[0]*9;a=p['age'];sp=(27-a)*.09;dev[0]+=max(-1.6,min(.8,sp));dev[1]+=max(-1.4,min(.7,sp));dev[8]+=max(-1,min(.4,(29-a)*.08))
        if pos in('RB','LB','RW','LW'): dev[0]+=.7;dev[1]+=.6;dev[4]-=.3
        if pos=='CB' and p['g']=='DF': dev[7]+=.4;dev[4]+=.3
        if p['g']!='GK': dev[3]+=min(1.4,g90*2.2);dev[2]+=min(.7,g90)
        if pos=='AM': dev[5]+=.6;dev[6]+=.6
        st=[int(max(2,min(9,round(MEAN[p['g']][k]+(o-68)/8+dev[k])))) for k in range(9)]
        s=short(p['n'])
        if s in seen: s=(s.replace('.','')[:6]+' 2')
        seen.add(s);assert len(s)<=8 and re.fullmatch(r"[A-Za-z0-9 .'-]+",s),s
        rows.append([ti+1,nm,i+1,pos,s,num[i]]+st+[[4,8,12,3][(ti+[2,5,9,14,17].index(i))%4] if i in(2,5,9,14,17) else 0,int((i*7+ti*3)%10<4),p['full'],p['m'],p['gl']])
with open(OUT+'/women.csv','w',newline='') as h:
    w=csv.writer(h,lineterminator='\n');w.writerow('order club slot pos name number speed accel power accuracy strength stat6 dribble jump stamina hair skin full_name minutes goals'.split());w.writerows(rows)
json.dump(form,open(OUT+'/women_formations.json','w'),indent=1)
for t in range(18):
    q=rows[t*20:t*20+20];print(t+1,q[0][1],form[q[0][1]],'avg %.2f'%(sum(sum(r[6:15]) for r in q[:11])/99),' '.join(f"{r[4]}/{r[3]}" for r in q))
