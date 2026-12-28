"""Builds uor.js (Universal Studios, Islands of Adventure, CityWalk) from OpenStreetMap.
pip install shapely numpy pillow
curl -o osm.json 'https://api.openstreetmap.org/api/0.6/map.json?bbox=-81.4745,28.4655,-81.4598,28.4832'
python3 tools/build_uor.py osm.json
Edit PL for places, BOOTH for gates that are open, `extra` and the box() cuts for closed paths.
OpenStreetMap still lists closed places, so check news before adding any."""
import json,os,sys
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'uor.js')
from shapely.geometry import *
from shapely.ops import unary_union,polygonize,linemerge
E=json.load(open(sys.argv[1]))['elements']
LO0,LA0=-81.4748,28.4815; KX,KY=148208,168608   # map origin: north-west corner
m=lambda lo,la:((lo-LO0)*KX,(LA0-la)*KY)
N={e['id']:m(e['lon'],e['lat']) for e in E if e['type']=='node'}
W={e['id']:e for e in E if e['type']=='way'}; R={e['id']:e for e in E if e['type']=='relation'}
def wl(w): return [N[n] for n in W[w]['nodes'] if n in N]
def rel(r):
    o=[];i=[]
    for q in r['members']:
        if q['type']=='way' and q['ref'] in W and len(wl(q['ref']))>1: (i if q['role']=='inner' else o).append(LineString(wl(q['ref'])))
    f=lambda L:unary_union([p.buffer(0) for p in polygonize(unary_union(L))]) if L else Polygon()
    return f(o).difference(f(i))
def poly(e):
    if e['type']=='relation': return rel(e)
    p=wl(e['id']); return Polygon(p).buffer(0) if len(p)>3 and e['nodes'][0]==e['nodes'][-1] else Polygon()
T=lambda e:e.get('tags') or {}
def named(n): return next(e for e in E if T(e).get('name')==n and e['type']!='node' and (T(e).get('place') or T(e).get('tourism')))
LANDS={T(e)['name']:poly(e) for e in E if T(e).get('place')=='locality' and e['type']!='node'}
USF=poly(W[449808332]);IOA=rel(R[1124085]);CW=poly(W[449651135])
import numpy as np
from PIL import Image,ImageDraw
from collections import deque
W0,H0=2160,2160; gw,gh=W0//2,H0//2
del LANDS['Skull Island']
usl=['New York','World Expo','Springfield','Hollywood','Minion Land on Illumination Avenue','San Francisco','Wizarding World - Diagon Alley','DreamWorks Land']
ioal=[n for n in LANDS if n not in usl and n!='Universal Orlando']
# paths to the hotels you can walk from
HOT=unary_union([box(1240,840,1740,1110),box(1640,40,2150,560),box(1640,400,1840,900),box(1080,1500,1270,2110)])
reg=unary_union([HOT,unary_union([LANDS[n] for n in usl]).buffer(60).buffer(-48),unary_union([LANDS[n] for n in ioal]).buffer(60).buffer(-48),CW.buffer(6),box(1120,1020,1260,1200),box(1000,1440,1130,1700)])
walk=[];priv=[]
for e in list(W.values())+list(R.values()):
    t=T(e)
    if t.get('highway') not in('footway','pedestrian','path','steps') or t.get('indoor')=='yes': continue
    if t.get('access') in('private','no'): continue
    if e['type']=='relation' or t.get('area')=='yes': g=poly(e)
    else:
        l=wl(e['id'])
        if len(l)<2: continue
        g=LineString(l).buffer({'pedestrian':4.5}.get(t['highway'],3.2),cap_style=2)
    if not g.is_empty: walk.append(g)
walk=unary_union(walk).intersection(reg).difference(unary_union([box(985,1128,1010,1150),box(485,1508,592,1592)]))
# walls and fences block; turnstiles stay open; exit-only lanes are closed so routes use the real entrances
wall=unary_union([LineString(wl(e['id'])).buffer(1.7) for e in W.values() if T(e).get('barrier') in('wall','fence','hedge','guard_rail') and len(wl(e['id']))>1])
BOOTH=[(1000,1565),(1149,1067),(560,1785),(555,1792)]
openings=unary_union([Point(p).buffer(7) for p in BOOTH])
extra=unary_union([LineString(l).buffer(2) for l in ([(987,1537),(984,1512)],[(1029,1611),(1040,1636)],[(1149,1127),(1155,1146)])])
walk=walk.difference(wall.difference(openings)).difference(extra)
S=4
def raster(g,scale=1):
    im=Image.new('L',(gw*S,gh*S),0);d=ImageDraw.Draw(im)
    for p in getattr(g,'geoms',[g]):
        if p.geom_type!='Polygon':continue
        f=lambda c:[(x*S/2,y*S/2) for x,y in c]
        d.polygon(f(p.exterior.coords),fill=255)
        for i in p.interiors:d.polygon(f(i.coords),fill=0)
    return np.asarray(im).reshape(gh,S,gw,S).mean((1,3))/255
# draw biggest first so islands filled inside holes survive
G=np.zeros((gh,gw))
for p in getattr(walk,'geoms',[walk]):
    if p.geom_type=='Polygon': G=np.maximum(G,raster(p)) if p.area>4 else G
G=G>.45
lab=np.zeros((gh,gw),int);sizes=[];k=0
for y,x in zip(*np.nonzero(G)):
    if lab[y,x]:continue
    k+=1;q=deque([(y,x)]);lab[y,x]=k;n=0;bb=[x,y,x,y]
    while q:
        a,b=q.popleft();n+=1;bb=[min(bb[0],b),min(bb[1],a),max(bb[2],b),max(bb[3],a)]
        for i in(-1,0,1):
            for j in(-1,0,1):
                u,v=a+i,b+j
                if 0<=u<gh and 0<=v<gw and G[u,v] and not lab[u,v]:lab[u,v]=k;q.append((u,v))
    sizes.append((n,k,[2*c for c in bb]))
sizes.sort(reverse=True)
main=lab==sizes[0][1]; print('components',[(n,b) for n,k,b in sizes[:4]])
ys,xs=np.nonzero(main); cx=xs*2+1;cy=ys*2+1
def near(x,y): 
    d=(cx-x)**2+(cy-y)**2;i=d.argmin();return float(d[i])**.5
def b36(n):
    o=''
    while True:
        n,r=divmod(n,36);o='0123456789abcdefghijklmnopqrstuvwxyz'[r]+o
        if not n:return o
runs=[];v=0;c=0
for g in main.ravel().astype(int):
    if g==v:c+=1
    else:runs.append(b36(c));v=g;c=1
runs.append(b36(c))
NM={'Wizarding World - Diagon Alley':'Diagon Alley','Wizarding World - Hogsmeade':'Hogsmeade','The Lost Continent':'Lost Continent','Minion Land on Illumination Avenue':'Minion Land'}
def land(x,y,park):
    c=[(LANDS[n].distance(Point(x,y)),n) for n in (usl if park=='USF' else ioal)];n=min(c)[1];return NM.get(n,n)
US='Universal Studios';IA='Islands of Adventure'
# osm name (None = fixed point), shown name, kind, park, options
PL=[
('Despicable Me Minion Mayhem',0,'Ride','USF'),('Illumination’s Villain-Con Minion Blast','Villain-Con Minion Blast','Ride','USF'),('Race Through New York Starring Jimmy Fallon','Race Through New York','Ride','USF'),('Transformers™: The Ride-3D','Transformers: The Ride-3D','Ride','USF'),('Revenge of the Mummy',0,'Ride','USF'),('Harry Potter and the Escape from Gringotts','Escape from Gringotts','Ride','USF'),("King's Cross",'Hogwarts Express to Hogsmeade','Ride','USF',dict(at=(800,392),a=1)),('Men in Black: Alien Attack','Men in Black Alien Attack','Ride','USF'),('The Simpsons Ride',0,'Ride','USF'),('E.T. Adventure',0,'Ride','USF'),(None,'Trolls Trollercoaster','Ride','USF',dict(at=(1287,531))),
('The Bourne Stuntacular',0,'Show','USF'),("Universal's Horror Make-Up Show",'Horror Make-Up Show','Show','USF'),(None,'DreamWorks Land shows and play areas','Show','USF',dict(at=(1244,482),a=1)),("Ollivander's Wand Shop",'Ollivanders in Diagon Alley','Show','USF'),
("Finnegan's Bar & Grill",0,'Food','USF'),("Louie's Italian Restaurant",0,'Food','USF'),("Richter's Burger Co.",0,'Food','USF'),("Lombard's Seafood Grille",0,'Food','USF'),('San Francisco Pastry Company',0,'Food','USF'),('Chez Alcatraz',0,'Food','USF'),('Leaky Cauldron',0,'Food','USF'),("Florean Fortescue's Ice-Cream Parlor",0,'Food','USF'),('The Fountain of Fair Fortune',0,'Food','USF'),('The Hopping Pot',0,'Food','USF'),("Mel's Drive-In",0,'Food','USF'),('Cafe La Bamba',0,'Food','USF'),("Illumination's Minion Cafe",'Minion Cafe','Food','USF'),('TODAY Cafe',0,'Food','USF'),("Schwab's Pharmacy",0,'Food','USF'),('Simpsons Fast Food Boulevard','Fast Food Boulevard','Food','USF'),('Duff Brewery',0,'Food','USF'),('Lard Lad Donuts',0,'Food','USF'),('Bumblebee Man Taco Truck',0,'Food','USF'),("Ben & Jerry's",0,'Food','USF'),('Starbucks@USF','Starbucks in Universal Studios','Food','USF'),
('The Incredible Hulk Coaster',0,'Ride','IOA'),('Storm Force Accelatron',0,'Ride','IOA'),("Doctor Doom's Fearfall",0,'Ride','IOA'),('The Amazing Adventures of Spider-Man',0,'Ride','IOA'),("Popeye & Bluto's Bilge-Rat Barges",0,'Ride','IOA'),("Dudley Doo-Right's Ripsaw Falls","Dudley Do-Right's Ripsaw Falls",'Ride','IOA'),('Skull Island: Reign of Kong',0,'Ride','IOA',dict(at=(260,2097),w='Skull Island',a=1)),('Jurassic Park River Adventure',0,'Ride','IOA',dict(u='Reported closed until January 27, 2027',ue='2027-01-27')),('Jurassic World VelociCoaster',0,'Ride','IOA'),('Pteranodon Flyers',0,'Ride','IOA'),('Harry Potter and the Forbidden Journey',0,'Ride','IOA',dict(at=(203,1590),a=1)),('Flight of the Hippogriff',0,'Ride','IOA'),('Hagrid’s Magical Creatures Motorbike Adventure',"Hagrid's Motorbike Adventure",'Ride','IOA',dict(at=(318,1390),a=1)),('Hogsmeade Station','Hogwarts Express to Diagon Alley','Ride','IOA',dict(at=(347,1367),a=1)),('The Cat in the Hat',0,'Ride','IOA'),('One Fish, Two Fish, Red Fish, Blue Fish',0,'Ride','IOA'),('Caro-Seuss-el',0,'Ride','IOA'),('The High in the Sky Seuss Trolley Train Ride!','High in the Sky Seuss Trolley','Ride','IOA'),
('Camp Jurassic',0,'Show','IOA'),('Me Ship, The Olive',0,'Show','IOA'),('If I Ran the Zoo',0,'Show','IOA'),('Raptor Encounter',0,'Show','IOA'),('Jurassic Park Discovery Center',0,'Show','IOA'),('Ollivanders','Ollivanders in Hogsmeade','Show','IOA'),
('Confisco Grille',0,'Food','IOA'),('Crossaint Moon Bakery','Croissant Moon Bakery','Food','IOA'),('Backwater Bar',0,'Food','IOA'),('Starbucks@IOA','Starbucks in Islands of Adventure','Food','IOA'),('Cafe 4',0,'Food','IOA'),('Comic Strip Café','Comic Strip Cafe','Food','IOA'),("Dagwood's","Blondie's",'Food','IOA'),('The Burger Digs',0,'Food','IOA'),('Pizza Predattoria',0,'Food','IOA'),('The Watering Hole',0,'Food','IOA'),('Three Broomsticks',0,'Food','IOA'),("Hog's Head",0,'Food','IOA'),('Mythos',0,'Food','IOA'),("Fire Eater's Grill",0,'Food','IOA'),('Green Eggs and Ham',0,'Food','IOA'),('Circus McGurkus Cafe Stoo-Pendous','Circus McGurkus Cafe','Food','IOA'),('Moose Juice, Goose Juice',0,'Food','IOA'),
('First Aid','First Aid in Universal Studios','Help','USF')]
# shows, parades and meets with positions from ThemeParks.wiki. f=1: the app only shows them on days the feed lists them
FEED=[('Meet SpongeBob and Friends', 1105, 610, 'USF'), ('Celestina Warbeck and the Banshees', 792, 269, 'USF'), ('Illumination Theater', 957, 947, 'USF'), ("Universal's Holiday Parade", 1114, 749, 'USF'), ('The Blues Brothers Show', 836, 786, 'USF'), ("Shrek's Swamp Meet", 1171, 564, 'USF'), ('Beat Builders', 836, 667, 'USF'), ('Hollywood Character Zone', 1065, 1018, 'USF'), ('CineSational: A Symphonic Spectacular', 972, 737, 'USF'), ('Earl the Squirrel Meet & Greet', 1026, 759, 'USF'), ('Meet the Transformers', 996, 896, 'USF'), ('DreamWorks Character Zone', 1126, 561, 'USF'), ('Marilyn and the Diamond Bellas', 1047, 799, 'USF'), ('DreamWorks Imagination Celebration', 1172, 423, 'USF'), ('The Tales of Beedle the Bard', 786, 266, 'USF'), ('¡Vamos! – Báilalo', 830, 730, 'USF'), ('The Magic of Christmas at Hogwarts Castle', 193, 1535, 'IOA'), ('Who-ville Tree Lot', 846, 1394, 'IOA'), ('The Grinchmas Who-liday Spectacular', 773, 1400, 'IOA'), ('Frog Choir', 209, 1495, 'IOA'), ("Oh! The Stories You'll Hear!", 632, 1461, 'IOA'), ('Meet Spider-Man and the Marvel Super Heroes', 748, 1802, 'IOA'), ('Triwizard Spirit Rally', 199, 1501, 'IOA'), ('Classic Comic Book Characters', 557, 1958, 'IOA'), ('Seuss Character Zone', 641, 1454, 'IOA')]
# hotel doors on the park side. Inside the buildings isn't mapped, so they count as approximate
HOTELS=[('Hard Rock Hotel',1414,855),('Loews Portofino Bay Hotel',1935,125),('Loews Royal Pacific Resort',1125,1975)]
def pos(e): 
    if e['type']=='node': return N[e['id']]
    g=poly(e); return None if g.is_empty else g.representative_point().coords[0]
uz=unary_union([LANDS[n] for n in usl]);iz=unary_union([LANDS[n] for n in ioal])
P=[];miss=[]
for r in PL:
    o,s,k,pk=r[:4];x=r[4] if len(r)>4 else {}
    nm=(o or s).split('@')[0]
    if 'at' in x: q=x['at']
    else:
        c=[pos(e) for e in E if T(e).get('name')==nm]; c=[q for q in c if q and (uz if pk=='USF' else iz).distance(Point(q))<60]
        if not c: miss.append(nm);continue
        q=c[0]
    d=near(*q);p=dict(n=(s or o),k=k,w=x.get('w') or land(*q,pk),x=round(q[0]),y=round(q[1]),p=pk)
    if x.get('a') or d>22:p['a']=1
    if 'u' in x:p['u']=x['u'];p['ue']=x['ue']
    P.append(p)
print('missing',miss)
# restrooms
done=[];lc=LANDS['The Lost Continent']
for e in E:
    t=T(e)
    if t.get('amenity')!='toilets':continue
    q=pos(e)
    if not q or lc.contains(Point(q)):print('skip toilets',q and [round(v) for v in q]);continue
    pt=Point(q);pk='USF' if uz.distance(pt)<15 else 'IOA' if iz.distance(pt)<15 else 'CW' if CW.contains(pt) else None
    if not pk or any(((a-q[0])**2+(b-q[1])**2)**.5<25 for a,b in done):print('drop toilets',pk,[round(v) for v in q]);continue
    done.append(q)
    near1=min((p for p in P if p['k']!='Restroom' and p['p']==pk and p['w']==land(*q,pk)),key=lambda p:(p['x']-q[0])**2+(p['y']-q[1])**2,default=None)
    dd=((near1['x']-q[0])**2+(near1['y']-q[1])**2)**.5 if near1 else 999
    w='CityWalk' if pk=='CW' else land(*q,pk)
    n='Restroom in CityWalk' if pk=='CW' else f"Restroom by {near1['n']}" if dd<90 else f"Restroom in {w}"
    n={(1013,1644):'Restroom in Port of Entry, south side',(968,1524):'Restroom in Port of Entry, north side',(892,269):'Restroom in World Expo, by Diagon Alley'}.get((round(q[0]),round(q[1])),n)
    P.append(dict(n=n,k='Restroom',w=w,x=round(q[0]),y=round(q[1]),p=pk,**({'a':1} if near(*q)>22 else {})))
# CityWalk, checked against 2026 guides. OpenStreetMap still lists some closed ones, so this is a fixed list
CWP=[(n,'Food',x,y) for n,x,y in [('Toothsome Chocolate Emporium',1039,1418),('Hard Rock Cafe',1073,1297),('Jimmy Buffett\'s Margaritaville',1226,1542),('Lone Palm Airport',1175,1511),('Antojitos Mexican Food',1294,1575),('Bigfire',1284,1495),("Pat O'Brien's",1404,1515),('Bob Marley: A Tribute to Freedom',1435,1456),('The Cowfish',1389,1436),('Vivo Italian Kitchen',1374,1444),('Red Oven Pizza Bakery',1393,1420),('Bubba Gump Shrimp Co.',1490,1381),('NBC Sports Grill & Brew',1334,1245),('Voodoo Doughnut',1359,1290),('Starbucks in CityWalk',1466,1386),('Cold Stone Creamery',1419,1405),('Cinnabon in CityWalk',1391,1368),("Fat One's Hot Dogs & Italian Ice",1337,1516),('Fat Tuesday',1372,1547),('Five Guys',1407,1340),('Panda Express',1396,1351),("Moe's Southwest Grill",1386,1356),('Bread Box',1413,1303),("Auntie Anne's in CityWalk",1297,1365)]]
CWP+=[(n,'Shop',x,y) for n,x,y in [('Universal Studios Store in CityWalk',1366,1366),('Universal Legacy Store',1342,1489),('Quiet Flight Surf Shop',1413,1359),('Hart & Huntington Tattoo',1384,1335),('Cinemark movie theater',1415,1279),('Hollywood Drive-In Golf',1515,1318),("Universal's Great Movie Escape",1275,1557),('Red Coconut Club',1461,1418)]]
P+= [dict(n=n,k=k,w='CityWalk',x=x,y=y,p='CW',**({'a':1} if near(x,y)>22 else {})) for n,k,x,y in CWP]
P+= [dict(n=n,k='Show',w=land(x,y,pk),x=x,y=y,p=pk,a=1,f=1) for n,x,y,pk in FEED]
P+= [dict(n=n,k='Hotel',w='Hotels',x=x,y=y,p='CW',a=1) for n,x,y in HOTELS]
P+= [dict(n='Universal Studios entrance and exit',k='Help',w='Hollywood',x=1160,y=1072,p='USF'),dict(n='Islands of Adventure entrance and exit',k='Help',w='Port of Entry',x=1010,y=1564,p='IOA')]
for p in P: print(p['k'][:4],p['p'],p['w'],'|',p['n'],p['x'],p['y'],round(near(p['x'],p['y'])),'approx' if p.get('a') else '')
assert len({p['n'] for p in P})==len(P)
def path(g,tol=.9,mn=14):
    o=[]
    g=g.simplify(tol)
    for p in getattr(g,'geoms',[g]):
        if p.geom_type!='Polygon' or p.area<mn:continue
        for r in [p.exterior,*p.interiors]: o.append('M'+'L'.join(f'{x:.0f} {y:.0f}' for x,y in list(r.coords)[:-1])+'Z')
    return ''.join(o)
fr=box(-60,-60,W0+60,H0+60);big=unary_union([uz,iz,CW,HOT]).buffer(90)
L=dict(bld=[],water=[],grass=[],tree=[])
for e in list(W.values())+list(R.values()):
    t=T(e);k='bld' if t.get('building') else 'water' if t.get('natural')=='water' or t.get('leisure')=='swimming_pool' else 'tree' if t.get('landuse')=='forest' or t.get('natural') in('wood','scrub') else 'grass' if t.get('landuse')=='grass' or t.get('leisure')=='garden' else None
    if k:
        g=poly(e)
        if not g.is_empty and g.intersects(big):L[k].append(g.intersection(big if k!='water' else fr))
layers={k:path(unary_union(v)) for k,v in L.items()}
layers['walk']=path(walk,.6,20)
COL={'New York':'#a0522d','World Expo':'#4a6fa5','Springfield':'#b58900','Hollywood':'#b03a5b','Minion Land on Illumination Avenue':'#c98a00','San Francisco':'#2f7f86','Wizarding World - Diagon Alley':'#4b3f72','DreamWorks Land':'#3f8f3a','Port of Entry':'#a0692a','Marvel Super Hero Island':'#c0282d','Toon Lagoon':'#c2458c','Jurassic Park':'#2e7d3a','Wizarding World - Hogsmeade':'#3f4a78','The Lost Continent':'#7a6a3a','Seuss Landing':'#1f8fb8'}
def mix(h): r=[int(h[i:i+2],16) for i in(1,3,5)];return '#'+''.join(f'{int(v*.55+235*.45):02x}' for v in r)
Z=[[mix(COL[n]),path(LANDS[n].buffer(3),2)] for n in COL]
WL=[[NM.get(n,n),*[round(v) for v in LANDS[n].centroid.coords[0]]] for n in COL]+[['CityWalk',1270,1380],['Skull Island',260,2070],['Hard Rock Hotel',1510,770],['Portofino Bay',1930,215],['Royal Pacific',1190,2060]]
WC={NM.get(n,n):c for n,c in COL.items()}|{'CityWalk':'#5b6472','Skull Island':'#6b4a2b','Hotels':'#8a4b08','Hard Rock Hotel':'#8a4b08','Portofino Bay':'#8a4b08','Royal Pacific':'#8a4b08'}
import math
STEPS=[]
for e in W.values():
    if T(e).get('highway')=='steps' and len(wl(e['id']))>1:
        l=LineString(wl(e['id']));c=l.interpolate(.5,normalized=True)
        if near(c.x,c.y)<4 and not (610<c.x<645 and 1915<c.y<1950): STEPS.append([round(c.x),round(c.y),round(l.length/2)+4])
out=dict(STEPS=STEPS,id='uor',key='uor1',name='Studios and Islands route finder',MAP=dict(layers=layers,grid=','.join(runs),inner=''),W=W0,H=H0,org=dict(lo=LO0,la=LA0,kx=KX,ky=KY,x0=0,y0=0),GPS=dict(lat=round(LA0-1100/KY,6),lon=round(LO0+1172/KX,6),ts=0),view=[[40,20],[1580,2120]],ok=[20,0,2150,2150],P=P,PORT=[['Universal Studios',1149,1067,'USF'],['Islands of Adventure',1000,1565,'IOA']],SIDE=[],Z=Z,WL=WL,WC=WC)
open(OUT,'w').write('// Universal Studios Florida, Islands of Adventure and CityWalk. Map data © OpenStreetMap contributors, ODbL\nself.UOR='+json.dumps(out,ensure_ascii=False,separators=(',',':'))+';\n')
import os;print(os.path.getsize(OUT),{k:len(v) for k,v in layers.items()},len(out['MAP']['grid']))
