# -*- coding: utf-8 -*-
"""青青草原 • 早期动画体素版，Blender 5.0 测试。
在文本编辑器运行时仅创建新场景。后台构建用 --factory-startup --python 本脚本 -- --build-v3 输出目录。
坐标为本沙盘的设计格，米制比例、房屋朝向、地貌和尺寸均非官方测绘值。
"""
import bpy, math, csv, json, sys, random
from pathlib import Path
from math import sin, cos, pi, sqrt, radians, ceil
from mathutils import Vector
import numpy as np
from collections import defaultdict

R=random.Random(2005)
rand=R.uniform
pick=R.choice
G=-33
SCENE='青青草原 · 初代电视版印象'
groups=['01 地形与河道','02 铁门与图腾','03 围墙与岗楼','04 吊桥','05 大肥羊学校','06 实验室 · 入口与地盖','07 实验室 · 地下','08 运动场','09 住宅','10 狼堡','11 魔鬼森林','12 草原林木','13 花草与河岸','14 镜头与日光','15 背景']
palette=dict(
    meadow='93d854',fern='7acc4d',lime='a7de55',sunleaf='b6e960',juniper='3e913f',bush='63b93f',leaf='85ce35',crown='96cf38',
    moss='547e30',olive='829831',palm='69b335',palmdeep='417e29',bark='90603e',palmtrunk='daca83',coco='b48241',
    oak='b87847',honey='e7aa69',birch='ffcf83',wood='965532',heart='6e4536',umber='51322a',rope='7a4e2f',
    sand='ffd784',clay='edb870',ochre='f4c575',dry='c8a165',loam='b57c4b',soil='895039',darksoil='603942',cut='e8a25b',
    water='4abdd9',cyan='5fd7e7',shallows='80e3e7',surf='cdf9f3',blue='518dde',lagoon='3c9eb9',aqua='8fdfef',
    plaster='fff3d8',white='fffdfa',cream='ffebba',shade='ebd6bb',sky='b1e7fa',glass='8ad1eb',pane='3a5064',ink='342537',
    steel='69788a',tin='adbdcc',slate='8895a5',rock='bec5cb',light='d7e1df',iron='25303b',night='1d202a',
    red='cc3528',crimson='982136',indigo='334b9b',cypress='224338',terracotta='c97a54',tile='e69365',terraedge='a95341',
    straw='edaa34',hay='ffca4e',amber='d98625',gold='ffd742',citrus='ffef85',green='6d9c35',apricot='ffcb7b',
    blush='ffe5ed',pink='ff9cac',rasp='d35576',berry='bd377e',mauve='8f305e',petal='ed659b',peach='ffb4b0',
    ocean='2f557e',navy='243350',marine='476997',lavender='7b7daa',lilac='b2bdec',lab='92aad9',metal='687fb1',frost='d7e0ff',
    glow='9bf770',signal='26c6ac',lumen='f9d978',deep='38304f',mortar='59496c',violet='695878',amethyst='826a8c',hole='221d38',
    wine='802f54',plum='a04767',wineedge='532446',ruby='bd5370',gloom='405d45',pine='274b42',fir='1d3939',darkleaf='345845',
    thicket='547139',swamp='647e3f',mold='526b34',lichen='889347',trunk='5e673d',hollow='27302e',path='bc9866',path2='c9a974',
    warm='fbdeac',ice='daeff9',back='c0e8f6',salmon='f88956'
)
K={c:i+1 for i,c in enumerate(palette)}
rev={v:k for k,v in K.items()}
mat={}
objs=defaultdict(list)
details={}
def rgba(h):
    rgb=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb)+(1.,)

def new_scene():
    global sc,cols,root
    sc=bpy.data.scenes.new(SCENE)
    bpy.context.window.scene=sc
    cols=[None]
    for n in groups:
        col=bpy.data.collections.new(n)
        sc.collection.children.link(col)
        cols.append(col)
    root=bpy.data.objects.new('青青草原 | 沙盘原点',None)
    sc.collection.objects.link(root)
    root.empty_display_size=1.5
    for c,h in palette.items():
        m=bpy.data.materials.new('QQ · '+c)
        if not m.use_nodes: m.use_nodes=True
        m.diffuse_color=rgba(h)
        bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=rgba(h)
        bs.inputs['Roughness'].default_value=.92
        bs.inputs['Specular IOR Level'].default_value=.11
        bs.inputs['Emission Color'].default_value=rgba(h)
        bs.inputs['Emission Strength'].default_value=.48 if c in ['glow','lumen','surf','signal'] else .095
        mat[c]=m
    sc['说明']='外观参考经典动画，多集场景组合。坐标、比例和道路为沙盘设计。'
    sc['实验室']='隐藏 06 实验室 · 入口与地盖，切换实验室镜头。'
    sc.unit_settings.system='NONE'
    sc.tool_settings.use_snap=False

def mark(ob,g,xyz,key=None):
    ob.location=xyz
    ob.parent=root
    cols[g].objects.link(ob)
    if key:
        ob['分区']=key
        objs[key].append(ob)
    return ob

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.mi=[]
    def cube(self,c,x,y,z,w,d,h,rot=0):
        self.beam(c,(x,y,z),(x,y,z+h),w,d,rot)
    def beam(self,c,a,b,w,d=None,rot=0):
        a,b=Vector(a),Vector(b)
        u=(b-a).normalized()
        if not u.length: return
        l=Vector((0,0,1)) if abs(u.z)<.9999 else Vector((0,1,0))
        e=l.cross(u).normalized();f=u.cross(e)
        o=(e*cos(rot)+f*sin(rot))*w*.5
        p=(f*cos(rot)-e*sin(rot))*(d or w)*.5
        i=len(self.v)
        self.v.extend([tuple(m+k) for m in (a,b) for k in (-o-p,o-p,o+p,-o+p)])
        for row in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.f.append(tuple(i+j for j in row))
        self.mi.extend([c]*6)
    def strand(self,c,points,w):
        for a,b in zip(points,points[1:]):
            self.beam(c,a,b,w)
    def emit(self,name,g,xyz=(0,0,0),key=None):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        used={c:i for i,c in enumerate(dict.fromkeys(self.mi))}
        for c in used: me.materials.append(mat[c])
        me.polygons.foreach_set('material_index',np.fromiter((used[c] for c in self.mi),dtype=np.int32))
        me.update()
        ob=bpy.data.objects.new(name,me)
        return mark(ob,g,xyz,key)

# V 表示局部实心体素。相同色相邻外表面合并为矩形，不保留内部面。
class V:
    def __init__(self,w,d,h,n=4):
        self.n=n
        self.base=np.array([-w/2,-d/2,0.])
        self.ar=np.zeros(tuple(round(i*n) for i in (w,d,h)),dtype='uint8')
    def slab(self,x,y,z,w,d,h):
        b=self.base;n=self.n;s=self.ar.shape
        return tuple(slice(max(0,math.floor((p-u/2-b[k])*n+.50001)),max(0,min(s[k],math.floor((p+u/2-b[k])*n+.50001)))) for k,(p,u) in enumerate(((x,w),(y,d),(z+h/2,h))))
    def box(self,c,x,y,z,w,d,h):
        if min(w,d,h)<=0: return
        unit=1/self.n
        self.ar[self.slab(x,y,z,max(w,unit),max(d,unit),max(h,unit))]=K[c] if c else 0
    def ell(self,c,x,y,z,a,b,h,how=2,keep=False):
        key=self.slab(x,y,z-h,2*a,2*b,2*h)
        patch=self.ar[key]
        if not patch.size: return
        ax=[np.abs(((np.arange(k.start,k.stop)+.5)/self.n+self.base[j]-p)/r)**how for j,(p,r,k) in enumerate(zip((x,y,z),(a,b,h),key))]
        test=(ax[0][:,None,None]+ax[1][None,:,None]+ax[2][None,None,:])<=1.
        if keep: test &= patch==0
        patch[test]=K[c] if c else 0
    def line(self,c,a,b,w=0,d=None,h=None):
        step=1/self.n;w=max(step,w)
        sizes=(w,d or w,h or w)
        n=max(1,ceil(max(abs(j-i) for i,j in zip(a,b))*self.n*1.5))
        for k in range(n+1):
            x,y,z=[i+(j-i)*k/n for i,j in zip(a,b)]
            self.box(c,x,y,z-sizes[2]/2,*sizes)
    def tube(self,c,pts,w,d=None,h=None):
        for a,b in zip(pts,pts[1:]): self.line(c,a,b,w,d,h)
    def emit(self,name,g,xyz=(0,0,0),key=None):
        m=Mesh()
        shared={}
        for normal in range(3):
            i,j=(normal+1)%3,(normal+2)%3
            vol=self.ar.transpose(normal,i,j)
            v=np.pad(vol,((1,1),(0,0),(0,0)))
            for sign in [1,-1]:
                a,b=(v[:-1],v[1:]) if sign==1 else (v[1:],v[:-1])
                surf=np.where(b==0,a,0)
                for t in np.flatnonzero(surf.any(axis=(1,2))):
                    st=surf[t]
                    X,Y=st.shape
                    for u,y in zip(*st.nonzero()):
                        k=st[u,y]
                        if not k: continue
                        end=y+1
                        while end<Y and st[u,end]==k: end+=1
                        last=u+1
                        while last<X and (st[last,y:end]==k).all(): last+=1
                        st[u:last,y:end]=0
                        ids=[]
                        for r,s in [(u,y),(last,y),(last,end),(u,end)]:
                            loc=(t,r,s) if normal==0 else ((s,t,r) if normal==1 else (r,s,t))
                            if loc not in shared:
                                shared[loc]=len(m.v)
                                m.v.append(tuple(float(self.base[axis]+loc[axis]/self.n) for axis in range(3)))
                            ids.append(shared[loc])
                        m.f.append(ids if sign==1 else ids[::-1])
                        m.mi.append(rev[k])
        assert len(m.f),name
        return m.emit(name,g,xyz,key)

def note(key,desc):
    details[key]=desc

# 村口负 Y 朝外，水平河段转向地块东缘。两岸、水体、道路共用一份格点地形。
def river(x,y):
    if x<=0: return abs(y+36)
    if y<=-6:return abs(math.hypot(x,y+6)-30)
    return abs(x-(30+4*(1-cos((y+6)/10))))
def inside(x,y):
    return math.hypot(max(abs(x-G)-26,0),max(abs(y-15)-11,0))<=24
def isdark(x,y):
    if x<=0: return y < -36
    if y<=-6: return math.hypot(x,y+6)>30
    return x>30+4*(1-cos((y+6)/10))
def road(x,y,line):
    best=1e6
    for (a,b),(c,d) in zip(line,line[1:]):
        p,q=c-a,d-b
        u=min(1,max(0,((x-a)*p+(y-b)*q)/(p*p+q*q)))
        best=min(best,(x-a-p*u)**2+(y-b-q*u)**2)
    return sqrt(best)
wolves=[(-33,-43),(-33,-48),(-29,-51),(-20,-52),(-3,-49),(12,-41),(31,-37),(46,-29),(53,-19),(59,-11),(61,-4),(61,11)]
lanes=[(3.4,[(-33,-29),(-33,-16),(-34,-10),(-32,1),(-33,10),(-33,28)]),
       (1.65,[(-33,-12),(-47,-10),(-54,-8),(-64,-7),(-69,-5),(-69,3)]),
       (1.7,[(-49,-11),(-49,-2)]),
       (1.6,[(-61,-7),(-57,-3),(-57,10),(-63,14),(-72,14),(-72,21)]),
       (1.6,[(-33,-10),(-25,-9),(-15,-10),(-3,-8),(5,-6),(7,0),(7,9),(2,12)]),
       (1.4,[(-20,-9),(-20,2)]),(1.3,[(0,-8),(-1,0)]),
       (1.7,[(-56,8),(-42,6),(-33,6),(-21,7),(-7,6),(6,8)]),
       (1.55,[(-50,17),(-33,18),(-16,17)]),
       (1.4,[(-33,23),(-22,24),(-17,26),(-13.5,27.33),(-13.5,30)])]
def terrain():
    note('地形','180 × 120 设计格。Z=0 草地，水面 Z=-3.5。地盖与实验室主体分开。')
    v=V(180,120,10,2)
    A=v.ar
    A[:,:,:4]=K['darksoil'];A[:,:,4:12]=K['soil'];A[:,:,12:18]=K['loam']
    for i in range(360):
        x=i*.5-89.75
        for j in range(240):
            y=j*.5-59.75
            a=A[i,j]
            if math.hypot(max(0,abs(x)-83),max(0,abs(y)-53))>7:
                a[:]=0;continue
            if min(90-abs(x),60-abs(y))<9:
                u=round(sin(x*.24)+cos(y*.32))
                a[10+u:13+u]=K['cut']
                if R.random()<.15:a[5:7]=K['loam']
            r=river(x,y)
            if r<8:
                a[8:10]=K['dry']
                a[10:13]=K['shallows' if r>6.7 else 'cyan' if r>5.6 else 'water']
                a[13:]=0;continue
            if r<9.5:
                a[11:17]=K['cut'];a[17:19]=K['dry']
            dark=isdark(x,y)
            z=sin(x*.23)+sin(y*.37)+sin(x*.29+y*.52)+cos(x*.62-y*.13)
            if dark:
                c='gloom' if z<-.85 else 'thicket' if z<1.6 else 'swamp'
                if road(x,y,wolves)<2.8+z*.25+rand(-.24,.24):
                    c='path' if z<1 else 'path2'
                if math.hypot((x-61)*.8,y-9)<10:c='path'
            else:
                c='fern' if z<-1.25 else 'lime' if z>1.9 else 'meadow'
                if any(road(x,y,L)<w+.14*z+rand(-.2,.2) for w,L in lanes):
                    c='sand' if z>0 else 'ochre'
                if -44<x<-22 and 12<y<29 and math.hypot((x+33)*.86,y-21)<9:
                    c='sand' if z>0 else 'ochre'
                if -5<x<9 and 12<y<35:
                    c='fern' if z<=.6 else 'meadow'
                    if (x-1)**2/12+(y-23.5)**2/8<1 or (abs(x-2)<2 and min(y-12,35-y)<2.2):c='dry'
            a[18]=K['gloom' if dark else 'bush'];a[19]=K[c]
    # 给地下实验室挖出真实空腔；舱顶和地表覆盖可一起隐藏
    v.box(None,-16.5,35,2.5,11,14,7.5)
    v.emit('草原剖面 · 青青河与道路',1,(0,0,-10),'地形')
    m=Mesh()
    for _ in range(330):
        x=rand(-87,87);y=rand(-54,58)
        if river(x,y)>6.2:continue
        angle=0 if x<0 else (math.atan2(x,-y-6) if y<-6 else pi/2)
        m.cube(pick(['surf','cyan','aqua']),x,y,-3.498,rand(.65,3.4),pick([.12,.25]),.025,angle)
    m.emit('河面 · 高光与涟漪',1)
    # 起伏的草地笔触
    m=Mesh()
    for _ in range(4000):
        x,y=R.randrange(-88,89),R.randrange(-58,59)
        if river(x,y)<9 or math.hypot(max(0,abs(x)-83),max(0,abs(y)-53))>5.6:continue
        c=rev.get(A[2*x+180,2*y+120,19])
        if c not in ['meadow','fern','lime','gloom','thicket','swamp','sand','path','ochre']: continue
        if c in ['sand','path','ochre']:
            if R.random()<.52:continue
            m.cube('clay' if c!='path' else 'dry',x,y,.003,rand(.25,1.2),.22,.018)
        elif R.random()<.53:
            b=pick(['bush','sunleaf','lime']) if not isdark(x,y) else pick(['gloom','mold','olive'])
            m.cube(b,x,y,.004,rand(.25,1),.25,.036)
            if R.random()<.38:
                m.cube(b,x+.38,y+.32,0,.2,.18,.32)
                m.cube(b,x+.05,y+.23,0,.18,.18,.18)
    m.emit('草叶与路面碎石',13)

def gate():
    note('羊村大门','2005 版木纹羊脸、小弯角、左红黑红右绿红蓝图腾，黑色双扇栏门。')
    v=V(20,5,19,8)
    for s in [-1,1]:
        x=s*6.5
        for k,c in enumerate(('red','cypress','red') if s<0 else ('cypress','red','indigo')):
            z=k*2.85
            v.box(c,x,0,z,2.9,2.65,2.875)
            v.box('heart',x,0,z,3,2.75,.2)
            fg='white' if c in ['red','indigo'] else 'night'
            for side in [-1,1]:
                xx=x+.68*side
                v.box(fg,xx,-1.38,z+1.83,.96,.18,.26)
                v.ell('white' if k!=1 else fg,xx,-1.42,z+1.24,.245,.125,.29)
                if k!=1:
                    v.box('birch' if c=='red' else fg,x,-1.46,z+.65,.27,.16,1.38)
                if k==1:
                    v.line(fg,(x+.25*side,-1.45,z+1.55),(x+1.12*side,-1.45,z+2.12),.21)
            if k==1:
                v.box('white' if s<0 else 'crimson',x,-1.46,z+.32,1.85,.16,.38)
            if c=='indigo':
                for j in range(-2,3):
                    v.line('white',(x+j*.55-.25,-1.48,z+.3),(x+j*.55,-1.48,z+.7),.14)
                    v.line('white',(x+j*.55+.25,-1.48,z+.3),(x+j*.55,-1.48,z+.7),.14)
        v.box('honey',x,0,8.5,3.7,3,.3)
        v.box('birch',x,-1.5,8.58,3.85,.27,.18)
        for t in [-1,1]:
            v.box('oak',x+t*1.63,0,8.2,.46,.6,.4)
        v.line('oak',(x,.28,8.5),(s*3.35,.25,11.6),.68,.75,.7)
        for t in range(-2,3):
            tar=x+t*1.42
            ht=12.25-abs(t)*.88
            for a in range(24):
                f=a/24;w=1.05*(1-f)+.18
                v.box('palmdeep' if t%2 else 'green',x+(tar-x)*f,-.76+.12*t,8.75+(ht-8.75)*f,w,.46,.22)
        v.box('slate',x,1.05,8.8,.41,.38,5.6)
        for k in range(3):
            v.line('steel',(x,1,15-k*.48),(x+s*.43,1,14.3-k*.45),.19)
            v.line('steel',(x,1,15-k*.48),(x-s*.43,1,14.3-k*.45),.19)
    v.emit('01 彩绘木柱 · 棕榈叶与防护桩',2,(G,-20,0),'羊村大门')
    # 木匾弯角、短垂耳、板缝与细眼，参考 2005 正面
    v=V(14,4,9,10)
    for i in range(73):
        x=(i-36)/10;u=abs(x)/3.6
        top=7.65-1.16*u**2.8
        bot=.57+.91*u**1.8
        if .16<u<.7:bot+=.14*sin(u*5)
        v.box('oak',x,0,bot,.11,1.25,top-bot)
        v.box('honey',x,-.67,bot+.19,.11,.21,top-bot-.3)
    for s in [-1,1]:
        v.ell('honey',s*3.66,-.2,5.25,.68,.57,.83)
        v.line('honey',(s*3.64,-.25,5.65),(s*4.38,-.24,4.58),.63,.7,.63)
        for i in range(27):
            f=i/26;w=1.36*(1-f)**.8+.15
            x=s*(3.23+2.15*f); z=6.35+1.37*(1-(1-f)**2)
            v.box('umber' if i in (5,14,22) else 'heart',x,-.25,z-w/2,.15,w,w)
            v.box('wood' if i not in (5,14,22) else 'heart',x,-.45,z+.03,.14,w*.72,w*.4)
        v.tube('oak',[(s*x,-.8,z) for x,z in [(2.99,6.89),(2.64,5.34),(2.56,4.28),(2.76,2.45),(3.44,1.79)]],.105)
        v.tube('oak',[(s*x,-.8,z) for x,z in [(1.6,7.32),(1.83,6.46),(1.81,5.25),(1.37,2.64),(.95,1.48),(.14,.77)]],.11)
        v.line('umber',(s*1.22,-.93,3.85),(s*2.82,-.92,4),.15,.16,.16)
        v.ell('night',s*1.51,-1.04,3.72,.19,.14,.21)
    v.tube('oak',[(-.84,-.8,7.49),(-.6,-.8,5.4),(-.85,-.8,3.8),(-.35,-.8,1.5),(.36,-.8,.75)],.105)
    v.ell('oak',0,0,.6,.35,.6,.37)
    v.emit('02 木羊头 · 木纹小眼与短角',2,(G,-20,9.35),'羊村大门')
    for s in (-1,1):
        m=Mesh()
        for i in range(6):
            xp=i*.99
            m.cube('iron',s*(xp-5),0,0,.32 if i in [0,5] else .235,.34,8.15-xp**2*.034)
        m.strand('night',[(s*(i/2-5),0,8.14-(i/2)**2*.034) for i in range(11)],.39)
        m.cube('night',-s*2.5,0,.12,5,.36,.26)
        m.emit('03 左扇 · 门轴原点' if s<0 else '04 右扇 · 门轴原点',2,(G+s*5,-20,0),'羊村大门')
    m=Mesh()
    m.cube('steel',0,-.29,3.47,.81,.37,.8)
    m.cube('night',0,-.49,3.69,.14,.05,.34)
    m.strand('tin',[(-.26,-.31,4.2),(-.26,-.31,4.62),(0,-.31,4.77),(.26,-.31,4.62),(.26,-.31,4.2)],.14)
    m.emit('05 中缝挂锁',2,(G,-20,0),'羊村大门')

def fence():
    # 圆角边界真实断开，空出 10 格门洞与两根图腾柱。
    p=[(8,-20),(17,-20),(26,-20)]
    for cx,cy,t0 in [(26,-11,-90),(26,11,0),(-26,11,90),(-26,-11,180)]:
        for k in range(6):
            t=radians(t0+k*18)
            q=(cx+24*cos(t),15+cy+24*sin(t))
            if math.dist(p[-1],q)<.01:continue
            a,b=p[-1]; n=ceil(math.dist(p[-1],q)/9.5)
            p.extend([(a+(q[0]-a)*i/n,b+(q[1]-b)*i/n) for i in range(1,n+1)])
    p+=[(-17,-20),(-8,-20)]
    base=Mesh();net=Mesh()
    for k,(x,y) in enumerate(p):
        low=abs(x)>25 or y>0
        h=5.55 if low else 10.5
        base.cube('slate',x,y,0,.91,.91,1.92 if low else 3.08)
        base.cube('steel',x,y,1.75,.36,.36,h-1.36)
        base.cube('tin',x,y,h+.32,.53,.53,.38)
        if k==0:continue
        a,b=p[k-1]; angle=math.atan2(y-b,x-a);L=math.dist((x,y),(a,b))
        prev=5.55 if abs(a)>25 or b>0 else 10.5
        for z,dh,c,w in [(0,1.48,'slate',.72),(1.48,.22,'tin',.78)]:
            base.cube(c,(x+a)/2,(y+b)/2,z,L,w,dh,angle)
        if max(h,prev)>6:
            base.cube('slate',(x+a)/2,(y+b)/2,1.7,L,.7,.72,angle)
            base.cube('tin',(x+a)/2,(y+b)/2,2.42,L,.8,.24,angle)
        for t in range(6):
            f=t/5
            z1=prev*(.4+.6*f);z2=h*(.4+.6*f)
            net.beam('iron',(a,b,z1),(x,y,z2),.14 if low else .18)
            if not low or t%2:
                ax=(x-a)/L;ay=(y-b)/L
                j=rand(.26,.8);cx=a+(x-a)*j;cy=b+(y-b)*j;cz=z1+(z2-z1)*j
                for s in [-1,1]:
                    net.beam('iron',(cx-ax*.29,cy-ay*.29,cz-s*.4),(cx+ax*.29,cy+ay*.29,cz+s*.4),.1)
        if y==-20 and b==-20:
            net.strand('rope',[(a+(x-a)*j/12,y-.54,5.9+1.4*cos(j*pi/6)) for j in range(13)],.128)
    base.emit('围墙 · 灰石基座与支柱',3,(G,0,0),'围栏')
    net.emit('围墙 · 六道横线与刺结',3,(G,0,0),'围栏')
    note('围栏','入口留空，侧后段降低以便看清住宅。')
    for s in (-1,1):
        key='左岗楼' if s<0 else '右岗楼'
        note(key,'围墙内侧。交叉木支架、橄榄绿台斗、草顶。')
        x=G+s*12.6
        m=Mesh()
        for i in (-1,1):
            for j in (-1,1):
                m.beam('heart',(i*2.65,j*2.35,0),(-i*2.52,j*2.28,9.74),.44)
                m.beam('wood',(i*2.46,j*2.25,9.4),(i*2.61,j*2.3,14.64),.37)
                m.beam('wood',(i*2.64,j*2.35,0),(i*2.42,-j*2.28,9.74),.34)
                m.cube('oak',i*2.65,j*2.35,0,.68,.68,.56)
        for j in range(10):m.cube('honey',0,-2.37,j*.94+.54,1.68,.32,.18)
        for i in (-1,1):m.beam('heart',(i*.79,-2.36,.1),(i*.79,-2.36,9.6),.17)
        m.cube('heart',0,0,9.42,6.5,5.7,.4)
        for i in (-1,1):
            for j in range(4):
                m.cube('moss' if j%2==0 else 'olive',0,i*(2.55+.08*j),9.82+j*.58,6.4,.32,.56)
                m.cube('moss',i*3.04,0,9.82+j*.58,.34,5.3,.56)
            m.cube('heart',0,i*2.81,12.11,6.68,.44,.21)
            m.cube('heart',i*3.16,0,12.11,.44,5.6,.21)
        m.emit(key+' · 交叉支架与木梯',3,(x,-14.5,0),key)
        v=V(10,10,6,4)
        for k in range(20):
            a=4.48*(1-k/20)+.18
            for j in np.arange(-a,a,.25):
                w=2*a*max(.02,1-(abs(j)/a)**3)**(1/3)
                v.box(pick(['straw','straw','hay','straw']) if k>1 else 'amber',j,0,k*.25,.25,w,.25)
        for i in range(22):
            t=rand(0,2*pi);v.line('hay',(0,0,4.25),(.65*cos(t),.65*sin(t),rand(4.8,5.5)),.24)
        v.emit(key+' · 茅草顶',3,(x,-14.5,14.35),key)

def bridge():
    note('青青河吊桥','画面版。两岸各 2 根木桩、旧木板和下垂绳索，桥头与村门共轴。')
    m=Mesh()
    def bed(y):return .24-1.54*max(0,1-(y/8.25)**2)
    for y in [-10,10]:
        for s in [-1,1]:
            x=3.66*s
            m.beam('oak',(x,y,0),(x+.22*s,y,2.95),.58)
            for z in [1.85,2.03,2.21]:m.cube('heart',x+.16*s,y,z,.71,.71,.128)
            m.cube('birch',x+.22*s,y,2.95,.57,.57,.13)
    for j in range(19):
        y=(j-9)*1.05
        z=bed(y)
        c=pick(['oak','honey','oak','wood'])
        w=rand(6.54,7.32)
        x=rand(-.21,.21)
        if j in [3,12]:w-=1.18;x+=.6*(1 if j==3 else -1)
        ang=rand(-.017,.017)
        m.cube(c,x,y,z-.31,w,.935,.31,ang)
        m.cube('heart',x+rand(-.77,.77),y-.21,z,rand(1,3.1),.055,.018,ang)
        for s in [-1,1]:m.cube('iron',x+s*w*.385,y,z,.11,.14,.035)
    for s in [-1,1]:
        for x,off,col,w in [(2.46,-.38,'heart',.29),(3.76,1.89,'rope',.146)]:
            m.strand(col,[(s*x,y,bed(y)+off) for y in range(-10,11)],w)
        for y in (-7,-4,0,4,7):
            m.beam('rope',(s*3.25,y,bed(y)-.2),(s*3.76,y,bed(y)+1.9),.104)
            if (s,y) in [(1,-7),(-1,4),(1,0)]:
                for i in range(4):
                    dy=y+i*.25
                    m.cube('mold',s*3.78,dy,bed(dy)+.86+abs(i-1)*.22,.16,.27,1.07-abs(i-1)*.22)
    m.emit('河上吊桥 · 旧板、木桩与麻绳',4,(G,-36,0),'青青河吊桥')

def roof(v,x,y,z,w,d,h,color,edge,fill='plaster',along=False,curved=False,stripe=None):
    # 屋脊默认沿 Y 轴；along=True 时屋脊沿 X 轴。
    width,depth=(d,w) if along else (w,d)
    step=1/v.n
    for i in range(round(width*v.n)):
        u=-width/2+(i+.5)*step
        f=abs(2*u/width)
        a=h*(sqrt(max(0,1-f*f)) if curved else 1-f)
        cx,cy=(x,y+u) if along else (x+u,y)
        def row(c,b,L,H):
            v.box(c,cx,cy,b,L if along else step,step if along else L,H)
        if fill and abs(u)<width/2-.64:row(fill,z,depth-1.2,a+.1)
        row(edge,z+a-.22,depth,.52)
        row(stripe if stripe and i%max(1,round(v.n*1.25))==0 else color,z+a+.12,depth-.44,.4)

def win(v,x,y,z,w,h,frame='heart',lite='sky',arc=False,sill=True):
    # 窗口平面朝向 -Y。
    v.box(frame,x,y-.08,z,w,.36,h)
    if arc:v.ell(frame,x,y-.1,z+h,w*.51,.23,w*.31)
    v.box(lite,x,y-.265,z+.26,w-.48,.24,h-.43)
    if arc:v.ell(lite,x,y-.25,z+h-.14,w*.39,.18,w*.245)
    v.box(frame,x,y-.405,z+.12,.22,.18,h+(w*.2 if arc else -.24))
    v.box(frame,x,y-.4,z+h*.54,w,.18,.2)
    if sill:v.box(frame,x,y-.24,z-.16,w+.37,.59,.23)
    v.box('white',x-w*.22,y-.43,z+h*.78,w*.21,.15,.16)
def door(v,x,y,z,w,h,col='honey',arch=False):
    v.box('heart',x,y-.12,z,w,.43,h)
    if arch:v.ell('heart',x,y-.15,z+h,w/2,.25,w*.36)
    v.box(col,x,y-.36,z,w-.42,.28,h-.2)
    if arch:v.ell(col,x,y-.33,z+h-.18,w*.39,.24,w*.32)
    v.box('wood',x,y-.54,z,.14,.125,h-.24)
    for s in (-1,1): v.box('gold',x+s*.37,y-.62,z+h*.51,.2,.2,.32)
def pickets(m,x,y,w,along=False):
    count=round(w/.94)
    m.cube('white',x,y,.75,.17 if along else w,w if along else .17,.4)
    for i in range(count+1):
        u=(i/count-.5)*w
        a,b=(x,y+u) if along else (x+u,y)
        m.cube('white',a,b,0,.28,.28,1.6)
        m.cube('white',a,b,1.6,.15,.15,.16)
def blossom(m,x,y,z=0,pot=True):
    if pot:
        m.cube('terracotta',x,y,z,1.23,1,.75)
        m.cube('terraedge',x,y,z+.64,1.39,1.13,.19)
        z+=.81
    for i in range(6):
        xx,yy=x+rand(-.51,.51),y+rand(-.31,.31)
        h=rand(.32,.73)
        m.cube(pick(['palm','juniper','green']),xx,yy,z,.45,.42,h)
        if i<5:
            m.cube(pick(['pink','white','petal','salmon']),xx,yy,z+h,.34,.36,.3)
            m.cube('gold',xx,yy-.2,z+h+.1,.15,.14,.12)
LETTERS=[
    "003c00003c00003c00003c00003c00003c007ffffe7ffffe7ffffe007c00007c00007e00007e0000fe0000ff0001e78001e78003c3c00781e01f81f83f00fe7e007e38003c100008",
    "3fbffe3fbffe3fbffe39b9ce39b9ce3bb9ce3fb9ce3fb9ce3fb9ce39bffe39bffe3fbffe3fb8003fb8007bb80671b80f71b80f73bc0e7f9ffe7f9ffc678ff8260000",
    "0300c00781e007c3e003c7c07ffffe7ffffe7ffffe003c00003c00003c001ffff81ffff81ffff8003c00003c00003c007fffff7fffff7ffffe003c00003c00003c00003c00003c00",
    "0418201e78780f3c780f1cf07ffffe7ffffe7ffffe70000e70000e77ffee07ffe007ffe00007c0001f007ffffe7ffffe7ffffe001c00001c00003c0003fc0003fc0001f800",
    "1c01801c03c01c01c01c7ffefffffefffffeff80001c0c303e1e7c3ffc3e3ff01e7f8c047d1c30fc0e78fc0e705c07f05c07e01c07e01c0fe01c1ff81c7e7e1cfc3f1cf01e1c6004",
]
def school():
    key='大肥羊学校'
    note(key,'浅色主楼、山墙钟、屋顶望远镜、两侧校舍、白栅栏和木制校牌。')
    v=V(26,16,16,4)
    v.box('plaster',0,0,0,21,9,7)
    v.box('shade',0,0,0,21.25,9.25,.7)
    roof(v,0,0,6.8,22.5,10.5,3.4,'tile','terraedge',along=True,stripe='terracotta')
    v.box('white',0,-4.8,0,6.5,3,6.75)
    roof(v,0,-4.5,6.75,7.75,5,3.65,'terracotta','heart','white')
    for s in [-1,1]:
        for i in [5.2,8.55]:win(v,s*i,-4.5,2.35,2.32,2.7,arc=True,lite='sky')
    door(v,0,-6.32,.68,3.65,4.18,'oak')
    for i in range(3):v.box('shade',0,-7.6+i*.42,.23*i,4.75,.65,.24)
    v.ell('heart',0,-6.52,7.4,1.37,.41,1.35)
    v.ell('white',0,-6.87,7.4,1.135,.34,1.135)
    for i in range(12):
        t=pi*i/6
        v.box('heart',sin(t)*.98,-7.18,7.32+cos(t)*.98,.23,.26,.24)
    v.line('night',(0,-7.29,7.4),(0,-7.29,8.2),.23)
    v.line('night',(0,-7.29,7.4),(.61,-7.29,7.2),.22)
    v.box('plaster',-5.62,0,9.23,4.8,3,3.6)
    win(v,-5.62,-1.52,10.23,2.4,2)
    roof(v,-5.62,0,12.63,5.8,4.3,.94,'tile','terraedge',along=True)
    v.emit('钟面山墙 · 主教学楼',5,(G,33.5,0),key)
    v=V(10,9,9,6)
    v.box('steel',-1.4,0,0,2,2,1)
    v.tube('tin',[(-1.4,0,.5),(-.29,0,2.04),(-1.1,0,2.6)],.54)
    for i in range(33):
        t=i/32;w=.4+1.65*t; x=-2.05+4.15*t; y=-2*t; z=1.9+t*4.25
        v.ell('steel' if i%10<3 else 'tin',x,y,z,w/2,w/2,w/2)
    v.ell('blue',2.46,-2.35,6.57,.7,.76,.76)
    v.ell('sky',2.56,-2.79,6.93,.24,.25,.21)
    v.emit('天文望远镜 · 转轴与镜片',5,(-28.32,34,10.03),key)
    for s in [-1,1]:
        v=V(13,12,17,4)
        v.box('plaster',0,0,0,8,8,10.5)
        v.box('shade',0,0,0,8.25,8.25,1)
        v.box('shade',0,0,5.1,8.4,8.4,.34)
        for k in [1.85,6.55]:
            for a in [-1,1]:
                win(v,a*1.93,-4,k,2.21,2.8)
                x=a*4.15
                for y in [-1.87,1.87]:
                    v.box('wood',x,y,k,.4,2.38,2.78)
                    v.box('sky',x*1.05,y,k+.25,.24,1.88,2.32)
                    v.box('heart',x*1.08,y,k+1.23,.18,2,.21)
                    v.box('heart',x*1.08,y,k,.18,.23,2.52)
        if s<0:
            for i in range(15):
                w=9.5-i*.53
                v.box('terraedge' if i%4==0 else 'tile',0,0,10.46+i*.25,w,w,.26)
            v.line('steel',(0,0,13),(0,0,16.63),.26)
            for t in [15,15.8,16.3]:v.box('steel',0,0,t,2.4,.24,.22)
        else:
            v.ell('tile',0,0,10.45,4.63,4.61,3.87)
            v.box('terraedge',0,0,10.34,9.1,9.1,.43)
        v.emit('西教学楼 · 天线' if s<0 else '东教学楼 · 圆顶',5,(G+s*17.3,21.4,0),key)
    m=Mesh()
    for s in [-1,1]:
        pickets(m,s*14.95,0,15.8)
        pickets(m,s*22.85,16.5,33,True)
        pickets(m,s*11.48,33,22.91)
        for t in [8.7,11.5,14.3,17,20.6]:
            blossom(m,s*t,.77)
        for t in [4,8,11]:blossom(m,s*t,17.32)
        m.cube('oak',s*6.8,0,0,.97,1.1,6.96)
        m.cube('honey',s*6.8,-.56,.21,.58,.12,6.26)
        m.cube('heart',s*6.8,0,6.5,1.14,1.3,.34)
        # 收到两侧的铁门
        for j in range(7):
            m.cube('iron',s*(6.12-.3*j),j*.67,.14,.14,.17,5.3+.42*sin(j*pi/6))
        for z in [.43,4.9]:
            m.beam('iron',(s*6.12,0,z),(s*4.32,4.02,z),.17)
        m.strand('oak',[(s*6.8,0,6.7),(s*6.58,0,7.47),(s*5.9,0,7.76)],.5)
        m.strand('honey',[(s*4.8,0,10.12),(s*4.91,0,10.95),(s*5.28,0,11.38),(s*5.77,0,11.32)],.39)
    m.cube('heart',0,0,7.34,13.6,1,3.49)
    m.cube('honey',0,-.49,7.56,13.27,.31,3.09)
    for i,l in enumerate(LETTERS):
        h=len(l)//6
        for j in range(h):
            row=int(l[j*6:j*6+6],16)
            for k in range(24):
                if row&(1<<(23-k)):m.cube('heart',(i-2)*2.5+(k-11.5)*.097,-.696,9.03+((h-1)/2-j)*.097,.097,.13,.097)
    m.emit('校门 · 大肥羊学校木匾及白栅栏',5,(G,10,0),key)
    key='校内喷泉'
    note(key,'校门内的圆池、上盘与双弧水柱。')
    v=V(7,7,5,6)
    for r,z,h,c in [(3,0,.57,'steel'),(2.8,.53,.28,'tin'),(2.42,.71,.16,'water'),(.53,.86,1.16,'steel'),(1.94,1.87,.46,'tin'),(1.65,2.26,.16,'cyan')]:
        for i in np.arange(-r,r,1/6):
            a=sqrt(max(0,r*r-i*i))
            v.box(c,i,0,z,.17,2*a,h)
    for s in [-1,1]:
        for j in range(17):
            f=j/16;v.box('surf',s*f*1.38,0,2.39+1.31*4*f*(1-f),.23,.24,.25)
        v.line('cyan',(s*1.8,0,2.12),(s*1.88,0,.89),.17)
    v.emit('校内 · 双弧水柱喷泉',5,(G,19,0),key)

def lab():
    key='慢羊羊实验室 · 地下'
    note(key,'校园内靠近主楼，地盖可隐藏。侧边楼梯连到地下的显示屏、样品缸与操作台。')
    m=Mesh()
    m.cube('frost',.5,0,0,11,14,.5)
    for x in [-4.82,5.82]:m.cube('lab',x,0,.5,.36,14,6.5)
    for y in [-6.84,6.84]:m.cube('lilac',.5,y,.5,10.3,.32,6.5)
    for x in [-4,-2,0,2,4]:m.cube('lab',x,0,.5,.038,13.6,.012)
    for y in range(-6,7,2):m.cube('lab',.5,y,.5,10.6,.036,.012)
    m.cube('metal',-1.37,5.4,.5,6.22,1.65,1.41)
    for x,z,w,h in [(-3.69,2.45,1.76,1.12),(-3.69,3.94,1.76,1.11),(-.68,2.46,3.87,2.55)]:
        m.cube('metal',x,6.33,z,w,.5,h)
        m.cube('navy',x,6.04,z+.12,w-.23,.24,h-.22)
        for i in range(3):m.cube('signal',x-w*.18+.08*i,5.91,z+.32+i*.245,w*(.43-.06*i),.065,.073)
    for i in range(15):m.cube(pick(['red','glow','frost','blue']),-4.55+i*.39,5.12,1.91,.18,.24,.13)
    m.cube('lab',-3.67,-1.22,.5,1.84,5.94,1.41)
    m.cube('frost',-3.67,-1.22,1.91,1.98,6.1,.24)
    for i in range(6):
        y=1-i*.83
        m.cube(pick(['berry','glow','blue','lumen','signal']),-3.24,y,2.15,.49,.5,.52)
        m.cube('ice',-3.24,y,2.66,.25,.23,.49)
    for j in range(14):
        m.cube('metal',3.65,-5.78+j*.48,.5,2.8,.48,7-j*.5)
        m.cube('frost',3.65,-5.98+j*.48,7.41-j*.5,2.82,.08,.08)
    m.emit('地下 · 入口梯段、仪表盘与工作台',7,(-17,35,-7.5),key)
    v=V(6,4,7,6)
    for x in (-1.27,1.27):
        for z,r,h,c in [(0,1.21,.6,'metal'),(.6,1.08,3.9,'glow'),(4.5,1.23,.52,'metal'),(5.02,.36,1.44,'tin')]:
            for y in np.arange(-r,r,1/6):
                v.box(c,x,y,z,2*sqrt(max(0,r*r-y*y)),.17,h)
        v.box('white',x+.46,-.97,1.5,.21,.2,2.77)
        v.box('signal',x-.46,-.92,.78,.3,.16,.62)
    v.emit('地下 · 双绿色实验缸',7,(-13.97,38.96,-7),key)
    key='慢羊羊实验室 · 地面'
    note(key,'蓝灰金属斜入口，箭头指向地底，地面盖板与入口同集合。')
    m=Mesh()
    m.cube('meadow',-1.46,0,-.5,7.08,14,.5)
    m.cube('meadow',5.44,0,-.5,1.12,14,.5)
    m.cube('meadow',3.48,2.81,-.5,2.8,8.38,.5)
    m.cube('meadow',3.48,-6.59,-.5,2.8,.82,.5)
    m.emit('可隐藏地盖 · 楼梯井留空',6,(-17,35,0),key)
    v=V(7,8,7,5)
    for s in [-1,1]:
        for i in range(28):
            z=i*.2
            v.box('lab',s*(2.19-.022*i),.22,z,.85,5.78-i*.048,.21)
        v.box('metal',s*2.21,0,0,.98,5.6,.24)
        v.box('navy',s*2.33,-.35,2.45,.66,.61,1.72)
        for k in range(8):v.box('navy',s*2.41,-.35,1.02+k*.2,.67,.29+.28*k,.21)
    v.box('metal',0,2.67,0,4.2,.58,5.36)
    v.box('metal',0,0,5.21,4.66,5.67,.6)
    v.box('lilac',0,-.15,5.8,4.96,5.86,.31)
    v.emit('实验室 · 蓝灰斜入口',6,(-13.5,31.2,0),key)

def field():
    key='学校运动场'
    note(key,'旧版草地与露土，简化球门和条凳。球场数量和方位为本模型取舍。')
    m=Mesh()
    for s in [-1,1]:
        y=s*9.6
        for x in [-3.29,3.29]:
            m.cube('white',x,y,0,.2,.2,3.8)
            m.beam('white',(x,y,3.8),(x,y+s*1.66,0),.14)
        m.cube('white',0,y,3.67,6.78,.25,.24)
        for i in range(13):
            x=(i-6)*.51
            m.beam('cream',(x,y,3.75),(x,y+s*1.61,0),.06)
        for j in range(8):m.cube('cream',0,y+s*(1-j/8)*1.63,.45*j,6.43,.066,.054)
        m.cube('green',s*6,0,.78,1,4,.24)
        m.cube('juniper',s*6.48,0,1,.22,4,.86)
        for yb in (-1.45,1.45):m.cube('heart',s*6,yb,0,.7,.33,.78)
    for s in [-1,1]:m.cube('plaster',s*5.5,0,0,.092,19.4,.02)
    m.cube('plaster',0,0,0,11,.106,.035)
    for j in range(16):
        t=j*pi/8
        m.cube('plaster',2.4*cos(t),2.4*sin(t),0,.11,.93,.036,t)
    m.emit('运动场 · 球门与长椅',8,(2,23.5,0),key)
    v=V(2,2,2,7)
    v.ell('white',0,0,.58,.6,.6,.6)
    for i in range(6):
        v.ell('iron',.5*cos(i*pi/3),.5*sin(i*pi/3),.54,.21,.21,.26)
    v.ell('iron',0,0,1.1,.26,.26,.13)
    v.emit('足球',8,(2,23.5,.04),key)

def homes():
    key='喜羊羊家'
    note(key,'白墙黄顶两层，青绿百叶、蓝角绵羊门框、侧面阳台和条纹老虎窗。')
    v=V(16,17,19,4)
    v.box('plaster',0,0,0,9.25,10.5,10.5)
    v.box('shade',0,0,0,9.5,10.75,.65)
    roof(v,0,0,10.25,11,12,5.5,'gold','amber')
    win(v,0,-5.25,8.7,3.53,2.72,lite='green')
    for z in np.arange(9,11.17,.4):v.box('palmdeep',0,-5.8,z,3.1,.16,.135)
    v.box('honey',0,-5.56,11.95,3.75,.42,.45)
    v.box('plaster',0,-6.1,0,5.14,2.29,4.63)
    roof(v,0,-6.1,4.46,6,3.8,1.93,'gold','amber')
    door(v,0,-7.16,.45,3.18,3.44,'birch',True)
    for i in range(12):
        t=i*pi/11
        v.ell('white',1.75*cos(t),-7.8,3.72+sin(t),.59,.44,.61)
    for s in [-1,1]:
        for z in np.arange(1,4,.78):v.ell('white',s*1.75,-7.71,z,.61,.47,.63)
        v.line('blue',(s*1.6,-7.98,4.19),(s*2.31,-7.98,4.79),.61)
        for y in [-2.7,2.64]:
            v.box('heart',4.67*s,y,1.65,.37,2.42,2.81)
            v.box('sky',4.87*s,y,1.87,.27,1.97,2.34)
            v.box('wood',5.03*s,y,1.89,.2,.2,2.34)
            v.box('wood',5.03*s,y,2.95,.2,2.12,.24)
    v.box('wood',0,-7.75,0,4,1.47,.43)
    v.box('honey',-5.84,0,5.2,3.23,10.61,.51)
    for j in range(8):
        y=(j-3.5)*1.45
        v.box('oak',-7.21,y,5.59,.27,.27,1.64)
        if j%2:v.line('wood',(-7.17,y,5.17),(-4.5,y,4.06),.31)
    for y in [-5.04,5.04]:
        v.box('birch',-5.98,y,7.04,2.87,.3,.27)
    v.box('birch',-7.21,0,7.04,.35,10.63,.31)
    v.box('wood',-4.72,1.45,5.67,.34,2.45,3.44)
    v.box('birch',-4.93,1.45,5.85,.2,2.04,3.01)
    for y in [-3,-2.2]:v.ell('pane',-4.74,y,7.71,.39,.86,.98)
    v.line('green',(-4.86,-2.66,8.59),(-4.88,-2.19,9.29),.27)
    v.box('apricot',-3.6,1,11.41,3.65,4.53,2.88)
    v.box('pane',-5.45,1,11.86,.28,3.95,1.96)
    v.box('wood',-5.61,1,11.68,.24,.27,2.34)
    for j in range(7):
        v.box('pink' if j%2 else 'lilac',-4.04,1+(j-3)*.72,14.02,3.94,.73,.41)
        v.box('pink' if j%2 else 'lilac',-5.84,1+(j-3)*.72,13.57,.48,.73,.81)
    v.emit('喜羊羊家 · 黄顶与侧阳台',9,(-48,0,0),key)

    key='懒羊羊家'
    note(key,'与沸羊羊家相邻。突出的大雨棚、黄白条纹窗、枕头形顶楼及烟囱。')
    v=V(20,16,17,4)
    v.box('cream',-3,0,0,10.53,10,5)
    v.box('warm',5.41,.48,0,7.04,8.7,4.5)
    v.box('apricot',-3,0,4.81,10.44,9.99,3.52)
    for z in [5.46,7.02]:v.box('cream',-3,-5.01,z,10.4,.13,.19)
    v.box('oak',-3,.1,8.29,10.88,10.55,.42)
    v.ell('ice',-3,0,10.45,5.14,4.77,2.67,how=4)
    v.ell('white',-3,-.11,10.66,5.09,4.71,2.5,how=4)
    for s in [-1,1]:
        for j in [-1,1]:v.ell('white',-3+4.03*s,3.69*j,12.46,.64,.67,.57)
    win(v,-3,-4.74,9.51,4.72,2.42,arc=False,lite='pane')
    for i in range(7):
        x=-3+(i-3)*.85;z=12.34-.083*(i-3)**2
        v.box('hay' if i%2 else 'cream',x,-5.03,z,.87,1.98,.61)
    v.ell('white',-3,-5.59,9.51,2.33,.45,.79)
    for s in [-1,1]:
        v.box('shade',-3+s*.62,-5.98,9.01,.24,.24,.98)
        v.box('wood',-3+s*2.36,-5.24,5.85,.87,.39,1.76)
    win(v,-3,-5,5.6,4.07,2.05,lite='pane')
    roof(v,5.25,.5,4.19,8.48,10.45,2.7,'terracotta','wood',fill='warm',along=True,curved=True,stripe='oak')
    v.box('rock',6.73,.55,6.02,1.45,1.42,2.83)
    v.box('steel',6.73,.55,8.62,1.94,1.95,.66)
    v.line('steel',(3.5,0,6.6),(3.25,0,9.53),.25)
    for z in [8.35,8.86,9.32]:v.box('steel',3.32,0,z,1.65,.25,.25)
    win(v,5.5,-3.89,1.67,5.41,1.56,lite='pane')
    v.box('wood',5.5,-4.44,3.03,5.78,1,.66)
    door(v,-6.55,-5,0,2.38,3.42,'honey')
    win(v,-1.59,-5,1.33,4.97,2.05,lite='pane')
    for x in [-7.96,1.99]:v.box('oak',x,-6.69,0,.3,.4,3.78)
    v.box('birch',-3,-6.41,0,10.55,2.8,.35)
    for x in [.9,-.5,-1.9,-3.3,-4.68]:v.box('honey',x,-7.34,.24,.22,.24,1.25)
    v.box('honey',-1.32,-7.34,1.37,6.8,.28,.22)
    for j in range(45):
        x=(j-22)*.25
        v.box('terracotta',-3+x,-5.76,3.72,.25,3.65,.52+.93*sqrt(1-(x/5.58)**2))
    v.emit('懒羊羊家 · 枕头顶楼与外挑雨棚',9,(-68,23,0),key)

    key='沸羊羊家'
    note(key,'紧邻懒羊羊家，白墙、蓝黑屋檐、石砌墙脚、外挑木栏及右侧平房。')
    v=V(20,16,16,4)
    v.box('white',-2.4,0,0,9.8,10,9.39)
    v.box('plaster',5.64,.5,0,6.4,8.35,4.34)
    roof(v,-2.4,0,9.25,11.41,11.4,4.22,'ocean','navy','white')
    roof(v,5.71,.45,4.08,7.54,9.9,1.54,'marine','navy',along=True,curved=True)
    for y in [-5.07,5.07]:
        for k in range(8):
            v.ell(pick(['slate','tin','steel']),-6.64+k*1.23,y,.33,.84,.33,rand(.42,.72),how=3)
    for i in range(5):
        v.ell(pick(['slate','tin','steel']),3.22+i*1.19,-3.69,.42,.81,.31,.49,how=3)
    for x,y,z,w in [(-5.91,-5,1.3,1.8),(-2.31,-5,6.21,6.74),(5.55,-3.61,1.59,3.4)]:
        win(v,x,y,z,w,2.37,'heart','pane',arc=x>0)
    door(v,-2.42,-5,0,2.66,3.58,'oak')
    v.box('heart',-2.36,-5.64,3.69,3.42,1.5,.33)
    v.box('wood',-2.43,-5.65,5.57,7.33,1.73,.39)
    for i in range(6):v.box('wood',-5.71+1.3*i,-6.48,5.77,.32,.27,1.43)
    v.box('heart',-2.43,-6.48,7.09,7.32,.29,.32)
    v.ell('navy',-2.4,-5.17,10.99,1.17,.25,1.1)
    for x in [-1,0,1]:v.line('tin',(-2.4,-5.5,10.41),(-2.4+.63*x,-5.5,11.31),.22)
    v.box('oak',.27,-5.21,2.14,1.43,.5,.81)
    v.box('heart',.27,-5.54,2.47,.96,.22,.16)
    v.box('pane',2.66,-.18,6.38,.36,4.37,2.28)
    v.box('oak',2.83,-.18,6.37,.32,.33,2.33)
    v.box('heart',2.83,-.18,6.08,.34,4.72,.32)
    v.emit('沸羊羊家 · 蓝檐石基与挑台',9,(-67,1,0),key)

    key='美羊羊家'
    note(key,'粉白双弧顶、天窗、侧面露台、白篱与花丛。')
    v=V(19,17,15,4)
    v.box('blush',-.99,1.44,0,12.86,7.57,8.6)
    roof(v,-.99,1.44,8.46,14.31,9.2,3.2,'pink','rasp','blush',True,True)
    v.box('blush',4.66,-2.13,0,6.67,8.26,5.86)
    roof(v,4.67,-2.14,5.7,7.84,9.29,2.71,'pink','rasp','blush',curved=True)
    v.box('blush',-3.73,-.9,9.04,3.25,4,1.69)
    roof(v,-3.73,-.88,10.34,4.48,4.98,1.77,'pink','rasp','blush',curved=True)
    win(v,-3.73,-2.96,9.43,2.25,1.55,'rasp','sky',True)
    win(v,-4.99,-2.4,4.91,3.26,2.84,'rasp','sky')
    win(v,-5.14,-2.4,1.04,2.75,2.36,'rasp','sky',True)
    win(v,4.8,-6.24,1.02,4.15,3.87,'rasp','sky')
    v.box('rasp',7.91,-2.8,1, .37,4.32,3.44)
    v.box('sky',8.11,-2.8,1.3,.31,3.85,2.76)
    for x in [-4.99,-5.14]:
        z=4.86 if x>-5 else .9
        v.box('terracotta',x,-2.81,z,3.1,.84,.42)
        for i in range(7):v.box(pick(['red','petal','leaf']),x+(i-3)*.41,-2.96,z+.41,.4,.42,.43)
    door(v,-1.13,-2.36,0,3.44,3.18,'pink',True)
    for i in range(7):
        v.box('peach' if i%2 else 'blush',4.8+(i-3)*.71,-6.59,4.77,.71,1.63,1.44-(i-3)**2*.116)
    v.box('berry',.7,2,10,1.52,1.53,3.04)
    v.box('pink',.7,2,13.02,1.9,1.8,.5)
    v.box('rasp',-7.44,1.6,5.85,.46,2.69,2.48)
    v.box('pink',-7.73,1.6,5.96,.31,2.21,2.13)
    v.ell('pink',-7.73,1.6,8.02,.25,1.1,.86)
    v.box('rasp',-7.38,1.3,1.1,.4,4.82,2.85)
    v.box('sky',-7.57,1.3,1.36,.38,4.28,2.34)
    for y in [.42,2.22]:v.box('rasp',-7.84,y,1.25,.25,.25,2.52)
    v.box('rasp',-8.15,1.54,5.51,1.93,5,.38)
    v.box('rasp',-9.01,1.54,6.95,.25,5,.24)
    for k in range(6):v.box('rasp',-9.01,-.84+k*.95,5.75,.22,.23,1.27)
    v.emit('美羊羊家 · 弧顶、玻璃与花窗',9,(-17.5,-.68,0),key)
    m=Mesh()
    pickets(m,-6,-5.91,5.7)
    pickets(m,-8.86,-4.97,1.88,True)
    pickets(m,8.9,.54,12.41,True)
    for x in [-7.7,-6.38,-5.08,-3.95]:blossom(m,x,-5.23,0,False)
    m.emit('美羊羊家 · 白栅栏与花丛',9,(-17.5,-.68,0),key)

    key='暖羊羊家'
    note(key,'采用经典版另一常用外景，品红色卷边发型屋顶、圆门、烟囱与侧屋。')
    v=V(18,16,14,5)
    v.box('cream',-3.14,1.91,0,8.72,7.2,5.02)
    roof(v,-3.14,1.94,4.83,9.8,8.43,3.39,'petal','berry','cream')
    v.box('terracotta',-3.14,1.88,0,8.82,7.28,1.48)
    v.box('cream',1.11,-.5,0,10.28,9.4,5.53)
    v.ell('cream',1.11,-.51,5.41,5.16,4.69,4.19,how=2.8)
    for i in range(61):
        x=(i-30)*.2
        f=abs(x/6)
        top=4.18+6.35*sqrt(max(0,1-f*f))
        bot=4.06+4.42*(1-f**.71)+.41*cos(f*pi*5)
        v.box('mauve',1.11+x,-.5,bot,.2,10.64,top-bot+.32)
        v.box('berry',1.11+x,-.65,bot+.29,.2,10.65,top-bot+.17)
        v.box('petal',1.11+x,-.61,top-.39,.2,10.52,.89)
    for x in [-4.2,-2.63,-.96,.96,2.63,4.2]:
        z=4.8+4.74*(1-abs(x/6)**.79)+.35*cos(x*1.87)
        v.ell('mauve',1.11+x,-5.98,z,.95,.32,.57)
        v.ell('berry',1.11+x,-6.13,z+.32,1,.31,.72)
    v.box('berry',4.66,1.66,7.14,1.92,2.13,3.88)
    v.box('apricot',4.66,1.66,10.87,2.28,2.5,.73)
    v.ell('heart',-.98,-5.2,2.19,1.93,.62,2.88)
    v.ell('wood',-.89,-5.6,2.17,1.65,.37,2.61)
    v.box('gold',-1.98,-6,1.97,.34,.26,.31)
    win(v,3.57,-5.23,1.71,3.2,1.52,'heart','sky',True)
    v.emit('暖羊羊家 · 品红色卷边顶',9,(1,1.7,0),key)

def castle():
    key='狼堡'
    note(key,'参考日夜远景，紫灰方堡，错高双尖塔、双侧小塔、垛口、足印和拱窗。')
    v=V(32,26,47,3)
    v.box('deep',0,0,0,17.6,15.7,2.2)
    v.box('mortar',0,0,2,16.67,15,27.5)
    v.box('deep',0,0,28.22,17.22,15.65,.57)
    v.box('violet',0,0,28.79,17.47,15.67,.68)
    v.box('deep',0,0,29.38,16.13,14.4,.33)
    for s in (-1,1):
        for i in range(5):
            v.box('mortar',i*3.86-7.72,s*7.21,29.39,2,1.36,1.83)
            v.box('violet',i*3.86-7.72,s*7.21,31.21,2.19,1.63,.43)
        for j in [-1,0,1]:
            v.box('mortar',s*7.89,j*3.51,29.4,1.3,1.96,1.82)
            v.box('violet',s*7.89,j*3.51,31.19,1.55,2.17,.43)
    for _ in range(67):
        x=rand(-7.2,7.2);z=R.randrange(2,27)
        c=pick(['deep','violet','amethyst','violet'])
        if (z>9 or abs(x)>2.83) and z%3==0:
            v.box(c,x,-7.55,z,rand(1,2.4),.33,.82)
        v.box(c,pick([-8.32,8.32]),rand(-6.32,6.34),z,.34,rand(1,2.31),.77)
    def arched(x,y,z,w,h,coat='deep'):
        for i,c in [(0,coat),(1,'hole')]:
            r=w/2+.33*(1-i)
            v.box(c,x,y-.21*i,z,2*r,.68,h)
            v.ell(c,x,y-.23*i,z+h,r,.44,r*.91)
        for s in [-1,1]:
            v.box('mortar',x+s*w*.3,y-.71,z-.09,w*.2,.32,.43)
    for x,z,w in [(-5,23.3,1.7),(3.4,20.7,1.6),(-3.82,17.62,1.58),(2,13,3.45),(-4.15,9,1.83),(5.46,8.23,1.43)]:
        arched(x,-7.62,z,w,w*.64)
    def cone(x,y,z,r,h):
        for j in range(int(h*3)):
            f=j/(h*3);w=2*(r*(1-f)**1.3+.14)
            c='wineedge' if j<=1 else 'wine' if j%6==0 else 'plum'
            v.box(c,x,y,z+j/3,w,w,.34)
            if j%4==1 and f<.8:
                v.box(pick(['ruby','wine','wineedge']),x+rand(-.22,.22)*w,y-w*.5,z+j/3,1,.33,.42)
    for s in [-1,1]:
        base=29.48;high=9 if s<0 else 6.98
        x=s*3.77
        v.box('violet',x,.21,base,3.5,3.5,high)
        v.box('deep',x,.21,base+high-3.9,4.19,4.15,.67)
        v.box('mortar',x,.21,base+high-3.24,4.53,4.51,3.5)
        arched(x,-2.07,base+high-2.65,1.42,1.28)
        cone(x,.21,base+high,3.55,7.85 if s<0 else 7.46)
        x=s*9.58
        v.box('deep',x,-5,.0,4.28,5.22,1.33)
        v.box('mortar',x,-5,1.28,3.74,4.67,13.91)
        v.box('deep',x,-5,13.36,4.16,4.66,.76)
        v.box('violet',x,-5,14.06,4.62,5.06,4.84)
        arched(x,-7.64,15.89,1.6,1.06)
        arched(x,-7.53,5.46,1.31,1.11)
        cone(x,-5,18.73,3.4,6.17)
        for j in range(3):
            v.box('mortar',s*11.39,-7+j*1.92,10.31,1.42,1.13,1.41)
        v.box('deep',s*10.48,-4.64,9.69,4.29,6.23,.81)
        v.box('violet',s*9.56,.25,0,3.06,6.33,9.68)
        for j in range(3):
            v.box('mortar',s*8.28,2.48,6+j*6,.54,2.42,3.5)
            v.box('hole',s*8.55,2.48,6.23+j*6,.54,1.59,2.51)
            v.ell('hole',s*8.55,2.48,8.64+j*6,.42,.76,.86)
    # 正门上方的黑色爪印
    v.ell('hole',0,-7.68,7.6,1.15,.44,.72)
    for x in [-1.36,-.47,.47,1.36]:
        v.ell('hole',x,-7.68,9.14-abs(x)*.41,.39,.41,.55)
    for x in np.arange(-2.54,2.6,.33333):
        h=5.67-abs(x)*.71
        v.box('deep',x,-7.86,0,.36,.92,h)
        if abs(x)<2.18:
            v.box('steel' if abs(x)>.23 else 'iron',x,-8.38,0,.36,.34,h-.49)
    for s in [-1,1]:
        v.ell('iron',s*1.08,-8.63,2.85,.42,.19,.5)
        v.ell('tin',s*1.08,-8.83,2.74,.17,.24,.23)
    v.emit('狼堡 · 主堡与四座塔楼',10,(61,18,0),key)

def make_tree(kind,variant):
    r=random.Random(200+variant)
    pct=r.uniform
    if kind=='palm':
        v=V(15,15,21,3)
        drift=pick([-1,1])*pct(.78,1.77)
        for i in range(39):
            w=1.53-.019*i
            v.box('coco' if i%5==0 else 'palmtrunk',drift*i/38,0,i/3,w,w,.34)
        for k in range(9):
            a=k*pi*2/9+variant*1.38
            L=pct(4,5.87)
            for j in range(24):
                u=j/24
                z=13+sin(u*pi)*2.71-3.19*u*u
                x=drift+L*cos(a)*u;y=L*sin(a)*u
                w=.54+1.49*sin(u*pi)
                c=['palm','leaf','green','palmdeep'][k%4]
                v.box(c,x,y,z,w,w,.87)
                if j<19:v.box('crown' if k%2 else 'palm',x,y,z+.76,.43,.47,.31)
        for j in [0,2,4]:
            v.ell('coco',drift+.82*cos(j),.82*sin(j),12.68,.66,.69,.77)
    else:
        dark=kind=='dark'
        v=V(16,16,19,2)
        trunk='trunk' if dark else 'bark'
        width=3.94 if dark else 1.76
        for i in range(20):
            w=width*(1-.012*i)
            v.box(trunk,.53*sin(i*.27),0,i/2,w,w,.5)
        for k in range(5):
            a=2*pi*k/5+.5
            x,y=cos(a),sin(a)
            v.line(trunk,(x*.48,y*.48,2.76),(x*width*.94,y*width*.94,.51),.86 if not dark else 1.4)
            t=3.06 if dark else 2.48
            v.tube(trunk,[(0,0,4.1),(t*x,t*y,6.74),(t*1.32*x,t*1.32*y,9.82)],.81 if not dark else 1.27)
        if dark:
            for s in [-1,1]:
                v.ell('hollow',.38+s*.81,-1.64,6.3+s*.25,.53,.33,.91)
                v.line('lichen',(.35+s*.47,-1.8,7.28),(.35+s*1.52,-1.87,7.8),.39)
            v.ell('hollow',.4,-1.81,3.89,1.12,.39,pct(.67,1.34))
        cs=(['fir','pine','darkleaf','gloom','thicket'] if variant%2==0 else ['pine','darkleaf','gloom','thicket','swamp']) if dark else (['juniper','bush','leaf','crown','sunleaf'] if variant%2 else ['palmdeep','juniper','bush','leaf','lime'])
        for i in range(3):
            for k in range(6-i):
                a=2*pi*k/(6-i)+i+variant
                rad=3.81-i*1.38
                size=pct(2.68,3.32)
                x=cos(a)*rad;y=sin(a)*rad
                z=9.63+i*2.31+pct(-.69,.57)
                v.ell(cs[i],x,y,z,size,size,size*.86,how=2.5)
                v.ell(cs[i+1],x-.25,y-.13,z+.48,size*.94,size*.92,size*.85,how=2.5)
                if k%2==0:v.ell(cs[i+2],x-.51,y-.44,z+1.71,size*.75,size*.73,size*.53,how=2.5)
    return v
templates={}
def tree(name,kind,x,y,scale,variant=0,ang=0):
    k=(kind,variant)
    g=11 if kind=='dark' else 12
    if k in templates:
        o=bpy.data.objects.new(name,templates[k]);mark(o,g,(x,y,0))
    else:
        o=make_tree(kind,variant).emit(name,g,(x,y,0));templates[k]=o.data
    o.scale=(scale,)*3
    o.rotation_euler.z=radians(ang)
    return o

def garden():
    for s in (-1,1):
        tree('门前椰树','palm',G+21.38*s,-24.32,1.23,0 if s<0 else 1)
        tree('村内椰树','palm',G+24.17*s,-14.3,.79,2,s*53)
        tree('校门大树','light',G+18.62*s,12.44,.61,1 if s<0 else 3)
    for j,(x,y,r) in enumerate([
        (-80,23,.64),(-79,12,.64),(-77.5,32.6,.52),(-71,38,.67),(-61,37,.88),(-54,45.6,.57),
        (-46,44.6,.73),(-38,45.7,.62),(-28,46,.78),(-18,45.3,.62),(-6,44,.72),(2,41,.54),
        (-51,34,.61),(-9.2,40.8,.31),(-58,32.5,.33),(-77.6,-6.4,.37),(-78.6,8.6,.38),(-60,11,.39),
        (-42,7.95,.23),(-24,8.4,.23),(12,6,.52),(13.4,16,.44),(12.52,25,.47),
        (-86,7,.55),(-84,36,.73),(-79,46,.78),(-69,51.7,.92),(-56,54.4,.65),(-31,55,.73),
        (-9,55,.8),(5,46,.79),(13,36.6,.72),(18,39,.61),(23,50,.83),(20,29,.58),
        (-84,-11,.53),(-81,-21,.69),(-74,-24,.56),(-66,-25,.67),(3,-23,.59),(13,-18,.55)]):
        tree('草原 · 果木' if j%4 else '草原 · 椰林','light' if j%4 else 'palm',x,y,r,j%4,j*33)
    # 魔鬼森林：桥南近景让出视线，主路入口两侧保留有树洞的宽冠树
    placed=[]
    for x,y,s in [(-46.5,-49,.69),(-22,-46.7,.62),(-12,-43,.58),(-57,-50,.71),
                  (75,-9,.81),(44,-9,.86),(46,7,.74),(78,11,.86),(76,30,1.01),
                  (54,38,.98),(67,40,1),(45,31,.84),(79,46,.85),(66,-27,.75)]:
        placed.append((x,y,s))
    for i in range(2500):
        x=rand(-85,85);y=rand(-56,55)
        if not isdark(x,y) or river(x,y)<12 or road(x,y,wolves)<6.64 or (abs(x-61)<16.5 and 2<y<32): continue
        if y<9 and (abs(x-61)<12 or abs(x-G)<8):continue
        sca=rand(.58,1.13) if y>-30 else rand(.44,.79)
        if any((x-u)**2+(y-v)**2<(5.9*(s+sca))**2 for u,v,s in placed):continue
        placed.append((x,y,sca))
    for i,(x,y,s) in enumerate(placed):
        if (x,y)==(78,11): x,s=80,.72
        if (x,y)==(46,7): x,y,s=44.62,5.5,.59
        tree('魔鬼森林 · 空心古木','dark',x,y,s,i%5,rand(-27,37))
    # 小型灌木与岩石为链接网格，能在 Blender 逐棵移动。
    memo={}
    def shrub(x,y,scale,kind,rot):
        g=13
        key=(kind,int((abs(x+y)*4)%3))
        name=['草甸 · 灌丛','林下 · 灌丛','溪岸 · 块石'][kind]
        if key in memo:
            o=mark(bpy.data.objects.new(name,memo[key]),g,(x,y,0))
        else:
            v=V(7,6,5,3)
            cs=[['juniper','bush','leaf','lime'],['pine','gloom','thicket','mold'],['steel','slate','tin','rock']][kind]
            for j in range(5):
                a=j*2*pi/5
                dx=cos(a)*1.49;dy=sin(a)*1.27
                z=rand(.45,.99)
                v.ell(cs[j%2],dx,dy,.54,1.33,1.17,z+.25,how=3)
                v.ell(cs[1+j%2],dx,dy,.93,1.23,1,z,how=3)
            v.ell(cs[2],0,0,1.48,1.76,1.72,1.26,how=3)
            v.ell(cs[3],-.51,-.23,2.31,1.08,1.09,.59,how=3)
            if kind==0:
                for j in range(4):
                    v.box('white',rand(-1.6,1.7),-1.74,rand(1,1.87),.39,.39,.38)
            o=v.emit(name,g,(x,y,0));memo[key]=o.data
        o.scale=(scale,scale,scale*(1.57 if kind==2 else .92))
        o.rotation_euler.z=rot
    for x,y,s,k in [(-50,-23,.9,0),(-47,-24,.64,0),(-21,-23,.84,2),(-18,-22,.52,0),
                    (-75,13,.62,0),(-57,-14,.71,0),(-4,-14,.77,0),(-38,-5,.52,0),(-25,-3,.49,0),
                    (-58,18,.52,0),(-77,-5,.72,0),(-10,8,.56,0),(10,9,.68,0),(-40,13,.54,0),
                    (-25,12,.49,0),(-42,21,.47,0),(-8.46,27,.42,0),(-42,-48,.77,2),(-23,-46,.71,1),
                    (47,6,.85,1),(74,6,.91,1),(70,3,.74,2),(50,3,.55,2),(45,-18,.63,2)]:
        shrub(x,y,s,k,0)
    for i in range(425):
        x=rand(-87,87);y=rand(-57,57)
        if river(x,y)<9.51 or inside(x,y) or math.hypot(max(0,abs(x)-82),max(0,abs(y)-51))>5:continue
        dark=isdark(x,y)
        if (not dark and y<-17 and abs(x-G)<23) or (dark and (road(x,y,wolves)<4.61 or abs(x-61)<15.5 and 3<y<33)):continue
        if (24<abs(x-G)<54) and abs(math.hypot(max(0,abs(x-G)-26),max(0,abs(y-15)-11))-24)<2.3:continue
        shrub(x,y,rand(.27,.85),2 if i%6==0 else int(dark),rand(0,pi))
    m=Mesh()
    for _ in range(2800):
        x=rand(-86,86);y=rand(-56,56)
        r=river(x,y)
        if 7.1<r<8.35 and abs(x-G)>5:
            for j in range(3):
                m.beam(pick(['olive','palmdeep','green']),(x,y,-3.51),(x+rand(-.64,.64),y+rand(-.3,.42),rand(-2.35,-.34)),.16)
        if r<6.43 and abs(x-G)>6 and R.random()<.095:
            for j in range(3):
                a=x+rand(-.51,.51);b=y+rand(-.63,.63)
                m.cube('leaf' if j==2 else 'juniper',a,b,-3.5,.74,.72,.08)
                if j==1:m.cube('pink',a,b,-3.43,.34,.34,.27)
        if r<8.9 or isdark(x,y) or (inside(x,y) and not ((abs(x-G)<7 and y<8) or (y>43 or y<-9 or x<-77))):continue
        if abs(x-G)<4 or (y<-20 and abs(x-G)<7):continue
        if R.random()<.36:
            for j in range(3):
                a=x+rand(-.88,.88);b=y+rand(-.62,.62)
                m.cube('green',a,b,0,.13,.14,.43)
                m.cube(pick(['white','gold','peach','white']),a,b,.38,.41,.41,.22)
                m.cube('amber',a,b,.57,.17,.18,.11)
    # 左岗楼附近的吊床
    for i in [-1,1]:
        m.cube('oak',G-20.6+3*i,-15.6,0,.32,.33,2.5)
    for j in range(22):
        t=j/21
        m.cube('birch' if j%3 else 'honey',G-20.6+(t-.5)*6,-15.6,1.1+4*(t-.5)**2,.29,.45+1.23*sin(t*pi),.17)
    m.emit('溪流 · 水草、睡莲与野花',13)

def camera(name,pt,azi,elev,span,ar=1.6):
    c=bpy.data.cameras.new(name)
    c.type='ORTHO'; c.ortho_scale=span;c.clip_end=700;c.clip_start=.02
    o=bpy.data.objects.new(name,c)
    cols[14].objects.link(o)
    x,z=radians(azi),radians(elev)
    delta=Vector((sin(x)*cos(z),-cos(x)*cos(z),sin(z)))
    o.location=Vector(pt)+delta*270
    o.rotation_euler=(0,0,0) if elev==90 else (-delta).to_track_quat('-Z','Y').to_euler()
    o['比例']=ar
    return o

def light():
    sc.render.engine='CYCLES'
    sc.cycles.samples=6
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=3
    sc.cycles.diffuse_bounces=2
    sc.cycles.use_adaptive_sampling=True
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.resolution_x=1920;sc.render.resolution_y=1200
    sc.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('淡青天空');
    if not w.use_nodes: w.use_nodes=True
    sc.world=w
    nodes=w.node_tree.nodes;links=w.node_tree.links
    bg=next(n for n in nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.85,.914,1,1);bg.inputs[1].default_value=.86
    path=nodes.new('ShaderNodeLightPath')
    tc=nodes.new('ShaderNodeTexCoord')
    split=nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Window'],split.inputs[0])
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=rgba('fffce2')
    ramp.color_ramp.elements[1].color=rgba('73d4ff')
    links.new(split.outputs['Y'],ramp.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB')
    links.new(path.outputs['Is Camera Ray'],mix.inputs[0])
    mix.inputs[1].default_value=(.86,.90,1.,1)
    links.new(ramp.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],bg.inputs[0])
    sun=bpy.data.lights.new('晴日 · 午后','SUN')
    sun.energy=2.04;sun.angle=.19;sun.color=(1,.939,.831)
    obj=bpy.data.objects.new('阳光 · 左前',sun)
    cols[14].objects.link(obj)
    obj.location=(-60,-55,95)
    obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
def fast_render(sc):
    try:
        pref=bpy.context.preferences.addons['cycles'].preferences
        if [x for x in pref.get_devices_for_type('OPTIX') if x.type=='OPTIX']:
            pref.compute_device_type='OPTIX'
            for x in pref.devices:x.use=x.type=='OPTIX'
            sc.cycles.device='GPU'
    except Exception as err:print(err)

def perspective(name,eye,target,lens):
    ob=camera(name,target,0,30,40)
    ob.data.type='PERSP'
    ob.data.lens=lens
    ob.location=eye
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
def setup_views():
    return [
        camera('01 全景 · 青青草原',(0,0,1),-12,36,214),
        perspective('02 桥上看村门',(G,-42,4.65),(G,-20,8.05),19.8),
        perspective('03 大肥羊学校',(G,1.9,2.54),(G,21,9.3),12.88),
        perspective('04 林中狼堡',(56,-26,6),(61,15,20.2),17.6),
        camera('05 吊桥与两岸',(G,-32,5.85),-12,36,69),
        camera('06 俯视 · 全域坐标',(0,0,0),0,90,206),
        camera('07 校园与民居',(G,16,5),-12,49,122),
        camera('08 实验室 · 先隐藏06地盖',(-16.5,35,-3.3),0,77,27.7),
        camera('09 实验室 · 入口',(-13.5,31,2.93),44,33,18.8)
    ]

def make_gallery():
    # 独立图鉴与主场景共用住宅网格。主场景中任何物体均不移动。
    global sc,cols,root
    main,old,origroot=sc,cols,root
    sc=bpy.data.scenes.new('住宅图鉴 · 五栋联动网格')
    bpy.context.window.scene=sc
    root=bpy.data.objects.new('图鉴 · 原点',None)
    sc.collection.objects.link(root)
    cols=[None]*16
    for g,n in [(9,'图鉴 · 民居'),(13,'图鉴 · 台座'),(14,'图鉴 · 镜头')]:
        cols[g]=bpy.data.collections.new(n)
        sc.collection.children.link(cols[g])
    light();sc.view_settings.exposure=-.26
    sc['说明']='每户一个镜头。房屋与主场景共享网格，编辑模式下的改动互通。'
    book=[]
    for j,(name,az,focus) in enumerate([('喜羊羊家',-31,5.97),('沸羊羊家',11,4.7),('懒羊羊家',-13,4.06),('美羊羊家',-23,4.21),('暖羊羊家',10,3.4)]):
        a=j*52
        for src in objs[name]:
            o=src.copy()
            o.data=src.data
            mark(o,9,(a,0,0))
            o.name='图鉴 · '+name+(' · 花园' if '白栅栏' in src.name else '')
        v=V(28,24,3,2)
        for k in range(56):
            x=(k-27.5)*.5
            for l in range(48):
                y=(l-23.5)*.5
                if (x/14)**2+(y/12)**2>1:continue
                v.ar[k,l,:3]=K['soil']
                v.ar[k,l,3:5]=K['loam']
                v.ar[k,l,5]=K[('sand' if abs(x-[0,-2.5,-6,-1,-.93][j])<1.59 and y<0 else 'lime' if cos(x)+sin(.5*y)>1.24 else 'meadow')]
        v.emit(name+' · 底托',13,(a,0,-3))
        m=Mesh()
        for k in range(35):
            t=rand(-pi,pi)
            x=11.56*cos(t);y=9.29*sin(t)
            if y<0 and abs(x)<7.3:continue
            if k%3==0:blossom(m,x,y,0,False)
            else:
                m.cube('bush',x,y,0,.51,.56,.42)
                m.cube('leaf',x+.12,y+.08,0,.27,.27,.71)
        m.emit(name+' · 花坛',13,(a,0,0))
        book.append(camera('图鉴 %02d · '%(j+1)+name,(a,0,focus),az,15,40.5 if j==0 else 38.6))
    sc.camera=book[0]
    gallery=sc
    sc,cols,root=main,old,origroot
    bpy.context.window.scene=sc
    return gallery,book

if __name__ == "__main__":
    new_scene()
    terrain();gate();fence();bridge();school();lab();field();homes();castle();garden()
    light()
    sc.view_settings.exposure=-.27
    views=setup_views()
    sc.camera=views[0]
    gallery,book=make_gallery()

    def bounds(items):
        pts=[ob.matrix_world @ Vector(c) for ob in items for c in ob.bound_box]
        return ([min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)])

    def export_layout(dst):
        bpy.context.view_layer.update()
        bmap={}
        with (dst/'地标实测坐标.csv').open('w',encoding='utf-8-sig',newline='') as f:
            tab=csv.writer(f)
            tab.writerow(('区域','集合','包围盒中心X','包围盒中心Y','底面Z','宽X','深Y','高Z','网格对象数','依据与取舍'))
            for k,what in details.items():
                lo,hi=bounds(objs[k]);bmap[k]=(lo,hi)
                tab.writerow([k,objs[k][0].users_collection[0].name]+[round((lo[i]+hi[i])/2,3) for i in range(2)]+[round(lo[2],3)]+[round(b-a,3) for a,b in zip(lo,hi)]+[len(objs[k]),what])
        colors={c:'#'+h.upper() for c,h in palette.items() if mat[c].users}
        (dst/'实际用色.json').write_text(json.dumps(colors,ensure_ascii=False,indent=2),encoding='utf-8')
        return bmap

    def viewport():
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type!='VIEW_3D':continue
                a=area.spaces.active
                a.clip_end=1000
                a.region_3d.view_distance=154
                a.region_3d.view_location=(0,0,3)
                a.region_3d.view_perspective='CAMERA'
                a.region_3d.view_camera_zoom=7
                a.shading.type='SOLID'
                a.shading.color_type='MATERIAL'
                a.shading.light='STUDIO'
                a.shading.show_specular_highlight=False
                a.shading.show_cavity=True
                a.shading.cavity_type='WORLD'
                a.shading.curvature_ridge_factor=.6
                a.shading.curvature_valley_factor=.74
                a.overlay.show_overlays=False
        for s in (sc,gallery):
            s.render.filepath='//渲染输出/'
            s.cycles.samples=12
            s.render.resolution_x=1920
            s.render.resolution_y=1200

    guide=bpy.data.texts.new('先读我 · 早期动画版')
    guide.write("""青青草原 | 初代动画风格的体素场景

    首屏是总览。小键盘 0 退出镜头，中键旋转。五栋民居的展示模型在右上方的「住宅图鉴」场景。
    切换镜头时，在大纲视图中选中相机并按 Ctrl + 小键盘 0。F12 出图。
    主场景有 9 台相机。08 是地下剖视，先关闭集合「06 实验室 · 入口与地盖」的视图和渲染开关。
    其他镜头保持 06 开启。图鉴有 5 台相机，住宅网格与主场景共享。
    参考图、取舍和网址见工程旁的核对说明。此场景按多集造型组合，场地和距离为设计值。
    """)
    if bpy.app.background and '--factory-startup' in sys.argv and '--build-v3' in sys.argv:
        dest=Path(sys.argv[sys.argv.index('--build-v3')+1]).resolve()
        dest.mkdir(exist_ok=True,parents=True)
        for old in list(bpy.data.scenes):
            if old not in (sc,gallery):bpy.data.scenes.remove(old)
        # 仅后台的全新文件移除默认方块等无场景数据。
        for ob in list(bpy.data.objects):
            if not ob.users_scene:bpy.data.objects.remove(ob,do_unlink=True)
        out=dest/'青青草原_早期动画版.blend'
        if out.exists():
            raise FileExistsError('请指定新的构建目录，以保留已有文件。')
        export_layout(dest)
        viewport()
        bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
        print('保存完成',out)
    else:
        print('已新增场景，原场景保留。请另存为新文件。')
