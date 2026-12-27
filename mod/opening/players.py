"""The five players of the team picture: pose, look and colours."""
from figures import *
Y=[(150,98,0),(222,166,8),(255,218,32),(255,246,130)];BL=[(14,28,96),(30,66,176),(74,120,232)];WH=[(134,142,168),(206,212,226),(255,255,255)];GR=[(0,84,44),(0,140,70)]
def ramps(skin,hair,**k):
    r=dict(line=(20,14,22),skin=skin,hair=hair,shirt=Y,shorts=BL,sock=WH,boot=[(20,14,22),hair[0],hair[1]],glove=WH,white=WH[1:],trim=GR,eye=[WH[2]],iris=[(20,14,22)],brow=[hair[0]],lip=[k.pop('lip')],num=[GR[0]],band=[BL[0],BL[1]],ball=WH,ballk=[(20,14,22)],sole=[(20,14,22)])
    r.update(k);return r
S1=[(112,62,44),(176,108,74),(222,156,112),(250,200,156)]
S2=[(94,52,36),(150,92,60),(200,136,92),(236,180,132)]
S3=[(58,32,24),(98,58,40),(142,90,60),(188,130,90)]
S4=[(74,40,28),(120,72,46),(168,108,70),(212,152,106)]
st=lambda w=9:[((-w,7,0),(-.2,0,1),(-.45,0,1)),((w,7,0),(.2,0,1),(.45,0,1))]
C={}
C['MARTA']=(dict(num='10',band=1,hair='pony',sway=1,line=6.4,teeth=1,smile=.9,head=(-10,-6,2),torso=(8,0,-2),ptside=1,
  arms=[((-20,50,6),(-1,0,-.2),'point',(0,0,1)),((13,-27,7),(1,0,-.4),'fist',(-1,0,.3))],
  legs=[((-9,7,0),(-.2,0,1),(-.45,0,1)),((9,24,17),(.35,.1,1),(.2,-.2,1))],ball=(9.5,10.5,19)),ramps(S2,[(34,20,18),(84,52,36),(132,86,54)],lip=(176,44,72)))
C['FORMIGA']=(dict(num='8',hair='locs',line=6.6,smile=.5,head=(14,0,0),torso=(6,0,0),
  arms=[((-14,-27,6),(-1,0,-.4),'fist',(1,0,.3)),((14,-27,6),(1,0,-.4),'fist',(-1,0,.3))],legs=st(10)),ramps(S3,[(26,18,22),(66,48,46),(112,84,72)],lip=(128,52,56)))
C['CRISTIANE']=(dict(num='11',hair='bun',line=6.2,smile=.8,teeth=1,head=(-14,0,-3),torso=(-8,0,0),
  arms=[((-21,-40,2),(-1,0,-.5),'open',(-1,0,0)),((21,38,8),(1,.1,-.1),'fist',(-1,0,.4))],legs=st(9)),ramps(S1,[(38,22,20),(92,54,38),(144,92,60)],lip=(190,72,80)))
C['KEROLIN']=(dict(num='21',hair='braids',line=6.4,smile=.7,teeth=1,head=(12,0,3),torso=(10,0,0),
  arms=[((-21,-22,12),(-1,-.2,-.4),'open',(1,0,.2)),((20,-41,0),(1,0,-.6),'open',(1,0,0))],legs=st(9),ball=(-22,86,13)),ramps(S4,[(24,16,20),(62,42,40),(108,76,62)],lip=(150,58,66)))
C['LORENA']=(dict(num='1',hair='high',sway=-1,headoff=(-1,0,0),line=6.4,smile=.4,long=1,glove=1,head=(-8,0,0),torso=(-6,0,0),
  arms=[((-14,-26,8),(-1,0,-.4),'fist',(1,0,.3)),((15,44,9),(1,0,-.1),'open',(0,0,1))],legs=st(11)),
  ramps(S4,[(26,18,20),(70,46,40),(116,80,62)],lip=(156,62,70),shirt=[(74,26,96),(132,52,160),(186,96,208),(226,156,236)],shorts=[(44,18,64),(74,26,96),(132,52,160)],sock=[(74,26,96),(132,52,160),(186,96,208)],trim=[(230,230,240)],num=[(255,255,255)],glove=[(134,142,168),(206,212,226),(255,255,255)]))
def draw(name,box,scale,**kw):
    o,r=C[name];o=dict(o,**kw);F=player(o);M,L,D=render(F,box,scale)
    if kw.get('small'):
        d={};q=lambda *v:F.hd+F.R@N(*v);px=lambda v:(int((box[3]-v[1])*scale),int(np.floor((v[0]-box[0])*scale)))
        (y,a),(_,b)=px(q(-3.7,.2,7)),px(q(3.7,.2,7))
        for x in(a,b): d[y,x]='iris';d[y+1,x]='iris'
        d[y,a-1]=d[y,b+1]='eye';y2,x=px(q(0,-6,7))
        for k in(-1,0,1): d[y2,x+k]='eye' if o.get('teeth') else 'lip'
        r=dict(r,dots=d)
    return paint(M,L,D,r)
