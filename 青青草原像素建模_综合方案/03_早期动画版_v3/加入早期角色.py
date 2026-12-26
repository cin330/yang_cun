# -*- coding: utf-8 -*-
"""以本包的无角色工程为底稿添加九个可单独选中的静态体素模型。仅用于 Blender 后台构建。"""
import bpy, math, sys, csv, json, importlib.util
from pathlib import Path
import numpy as np
from math import sin,cos,pi,sqrt,radians
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
src=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('meadow',src/'生成早期版.py')
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
V=g.V
if not bpy.app.background or not bpy.data.filepath or not Path(bpy.data.filepath).name=='青青草原_早期动画版.blend':
    raise RuntimeError('请使用无角色 .blend 在后台构建。')
sc=next(s for s in bpy.data.scenes if s.name.startswith('青青草原'))
bpy.context.window.scene=sc
g.root=next(o for o in sc.objects if o.name.startswith('青青草原 |'))
g.sc=sc
g.cols=[None]*18
for j,name in [(16,'16 角色 · 六羊三狼'),(17,'17 角色近景')]:
    c=bpy.data.collections.new(name);sc.collection.children.link(c);g.cols[j]=c
for name,h in dict(face='ffca93',pretty='ffc5ac',tan='b6794a',skinshade='e69169',blusher='f88f85',fur='faf9f3',
     fleece='e2e8e6',fleece2='f4f4ed',horn='80492b',hornhi='a46a39',pupil='211b26',nose='201522',mouth='732b30',
     coral='fc6968',ruby2='ee356a',lip='e42445',polka='f56392',cobalt='2362bb',wolves='686573',darkwolf='4d4c5b',
     brow='211e29',wolflight='868593',pup='7e7c89',patch='ffcc59',robec='c9293d',cap='e67230',iris='583e72',
     under='532334',woolblack='362b3a',indigoshadow='353143',glint='fffef8',deepblue='3655a5').items():
    g.palette[name]=h; idx=len(g.K)+1;g.K[name]=idx;g.rev[idx]=name
for c,h in g.palette.items():
    m=bpy.data.materials.get('QQ · '+c)
    if not m:
        m=bpy.data.materials.new('QQ · '+c)
        if not m.use_nodes:m.use_nodes=True
        m.diffuse_color=g.rgba(h)
        bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=g.rgba(h)
        bs.inputs['Roughness'].default_value=.88
        bs.inputs['Specular IOR Level'].default_value=.1
        bs.inputs['Emission Color'].default_value=g.rgba(h)
        bs.inputs['Emission Strength'].default_value=.19 if c not in ('glint','lumen') else .55
    g.mat[c]=m

# 将眼睛、眉、疤痕、微笑按头部曲面逐格嵌色。无平面贴图。
class Face:
    def __init__(self,v):
        self.v=v
        self.x,self.z=np.meshgrid(np.arange(v.ar.shape[0])+.5+v.base[0],np.arange(v.ar.shape[2])+.5,indexing='ij')
        self.front=np.argmax(v.ar!=0,axis=1)
    def paint(self,c,test,thick=1):
        x,z=np.nonzero(test & (self.front>0))
        y=self.front[x,z]
        for d in range(-thick,2):self.v.ar[x,y+d,z]=g.K[c]
    def oval(self,c,x,z,w,h,thick=1):
        self.paint(c,((self.x-x)/w)**2+((self.z-z)/h)**2<=1,thick)
    def pen(self,c,points,r=1,thick=1):
        for (x,z),(b,d) in zip(points,points[1:]):
            u,v=b-x,d-z
            t=np.clip(((self.x-x)*u+(self.z-z)*v)/max(.01,u*u+v*v),0,1)
            self.paint(c,(self.x-x-u*t)**2+(self.z-z-v*t)**2<=r*r,thick)
    def eye(self,x,z,r=5,s=0,female=False):
        self.oval('heart',x,z,r+.27,r+.39)
        self.oval('glint',x,z,r,r,2)
        p=x-s*.66
        self.oval('pupil',p,z-.28,r*.62,r*.68,3)
        self.oval('glint',p-.84,z+.93,1,1,4)
        if female:
            for k in range(3):
                u=.53+k*.31
                self.pen('pupil',[(x+s*r*cos(u),z+r*sin(u)),(x+s*(r+2)*cos(u),z+(r+2)*sin(u))],.67,2)
    def smile(self,x,z,w,op=True):
        self.pen('mouth',[(x-w,z+.87),(x-w*.6,z-.1),(x,z-.57),(x+w*.48,z-.17),(x+w,z+1.09)],.73)
        if op:
            self.paint('mouth',(((self.x-x)/w)**2+((self.z-z)/4.55)**2<1)&(self.z<z))
            self.oval('coral',x,z-2.83,w*.57,1.42,2)
            self.pen('glint',[(x-w*.65,z-.85),(x+w*.65,z-.85)],.71,2)
def bulb(v,c,q,r):v.ell(c,*q,r,r,r)
def limb(v,c,points,r):
    for a,b in zip(points,points[1:]):
        for u in np.linspace(0,1,round(math.dist(a,b)*.64)+2):bulb(v,c,[x+(y-x)*u for x,y in zip(a,b)],r)
def bow(v,x,y,z,size=1,spot=False):
    for s in [-1,1]:
        for k in range(8):
            dx=k*size
            v.ell('polka',x+dx*s,y,z+dx*.2,1.6*size,2.15*size,(2.04+.41*k)*size,how=2.65)
        if spot:
            for u,d in [(4,-1),(6,2.9),(7,-1.73)]:v.ell('blush',x+u*size*s,y-2*size,z+d*size,.85*size,.65*size,.88*size)
    bulb(v,'ruby2',(x,y-1,z),3.08*size)
    v.ell('pink',x-.5,y-3.7*size,z+.7,size,size*.51,size)
def horn(v,s,z,kind):
    for i in range(21):
        t=i/20
        dx=(19 if kind==0 else 14)*t
        x=s*(17+dx);h=z+10*t-3.22*t*t
        r=5.17*(1-t)**.76+.48
        co='pink' if kind==1 else 'horn' if i%6 else 'heart'
        v.ell(co,x,.7+t*1.1,h,1.28,r,r)
def sheep(k):
    # 喜、美、懒、沸、暖、慢
    v=V(104,94,108,1)
    skin=['face','pretty','face','tan','pretty','face'][k]
    fs=['cobalt','polka','face','horn','ruby2','wood'][k]
    fat=k==4
    r=19 if fat else (15 if k in (2,5) else 14)
    h=58
    for s in [-1,1]:
        x=s*(8 if fat else 6.5)
        limb(v,skin,[(x,0,4),(x*.83,0,18)],2.5 if fat else 2.07)
        if k==2:
            v.ell('face',x,-2,2.69,4.22,5.61,2.78)
            for a in range(3):bulb(v,'face',(x-2.49+2.38*a,-6,2.03),1.86)
        else:
            v.ell(fs,x,-2,3.34,5.04,7.83,3.36,how=2.51)
            v.ell('glint' if k in [0,1] else 'heart' if k==3 else fs,x,-2,1.14,5.01,7.72,1.19,how=2.73)
            if k==0:v.ell('glint',x,-7.32,3.03,4.1,2.62,2.36)
            elif k==1:bow(v,x,-4.96,5.76,.43)
            elif k==3:
                v.ell('tan',x,-5.81,3.62,4.25,3.3,2.57)
                v.box('heart',x,-3.44,5.05,8.22,1.41,1.83)
            elif k==4:v.ell(skin,x,-2.21,5.66,3.23,4,1.22)
    v.ell('fur',0,0,23.65,r,12.5,14.68,how=2.3)
    for i in range(13):
        t=i*2*pi/13
        v.ell('fleece2',(r-3.4)*cos(t),8.24*sin(t),16,4.53,4.1,4.3)
    v.ell('fur',0,11,19,5.2,5.71,4.11)
    for s in [-1,1]:
        start=(s*(r-1),-.3,30.1)
        elbow=(s*(r+5),-2.45,23.27)
        hand=(s*(r+1),-7,18.2)
        if k==0 and s<0:elbow=(-20,-6,26);hand=(-29,-16.23,35)
        if k==1:elbow=(s*15,-8,23);hand=(s*2.66,-15,23.46)
        if k==2:elbow=(s*16.77,-7,23.65);hand=(s*8,-15,21.43)
        if k==3:elbow=(s*20.72,-2.83,24.32);hand=(s*14.23,-9,20.74)
        if k==4:elbow=(s*21.22,-3.16,23);hand=(s*21,-5,15.32)
        if k==5:elbow=(s*19,-3.5,23);hand=(-20,-13,24) if s<0 else (17,-6,18)
        limb(v,'fleece2' if fat else skin,[start,elbow,hand],4.13 if fat else 2.28)
        if k==3:
            a=[u*.54+w*.46 for u,w in zip(start,elbow)]
            bulb(v,'cobalt',a,3.49)
            v.line('cobalt',a,(a[0]+4*s,a[1],a[2]+2),2.3)
        bulb(v,skin,hand,3.04 if not fat else 3.43)
        if fat:bulb(v,skin,(hand[0],hand[1]-.91,hand[2]-2.62),3.46)
        if k==0 and s<0:
            for i in [-1,0,1]:limb(v,skin,[hand,(hand[0]+i*2.93,-16.64,38.83-abs(i))],1.21)
    if k==0:
        v.ell('cobalt',0,0,32,14.22,13.82,3.3)
        v.ell('amber',0,-14.73,29,5.32,4.31,5.62)
        v.ell('gold',0,-15.33,29.68,5.08,4.34,5.08)
        v.ell('nose',0,-19.34,29.18,1.67,1.18,1.78)
        v.box('heart',0,-19.02,25.5,1,1.02,3.3)
        v.ell('citrus',-2.3,-19.02,31.66,1,1,1)
    if k in [1,4]:
        v.ell('polka',0,-1,31.48,r+1,13.39,3.01)
        if k==1:
            v.line('polka',(10,-10,31.6),(14,-12,13),3.7,3.42,4.1)
            v.box('pink',13,-14,16,4.67,1.63,1.45)
        else:
            bow(v,0,-14.06,29,.81)
            v.line('polka',(14,-10,32),(-13,-13.68,15),1.73)
            for a in [-1,1]:v.ell('polka',-13+2*a,-13.3,16,3.27,2.76,3.5)
            for j in range(6):v.box('polka',-13,-13.22,10+j,1+j*1.78,4,1)
    if k==2:
        v.ell('gold',0,-7.89,27,11.69,6.8,8.73,how=3)
        v.box('cream',0,-14.25,21.47,15.9,1.4,1.8)
        for j,c in enumerate(['green','cream','leaf','cream','green']):v.box(c,0,-17,18+j*1.53,13,8,1.6)
        v.ell('glint',0,-17,26.1,3.93,3,1.9);bulb(v,'red',(0,-17,28.01),1.71)
    if k==3:
        for a in [-1,0,1]:v.line('fleece',(-7+a*3,-11,31),(a*3,-13,26+abs(a)*2),2.4)
    if k==5:
        v.line('wood',(-20,-12,0),(-20,-12,23),2.39)
        bulb(v,'oak',(-20,-12,25.62),3.64)
    # 额毛与耳角
    hx=28.9 if fat else 26.37
    v.ell('fur',0,0,h+1,hx,21.7,23.87,how=2.27)
    for i in range(14):
        t=2*pi*i/14
        v.ell('fur',(hx-3.1)*cos(t),-1,h+1+20.55*sin(t),5.62,17.05,5.3)
    for s in [-1,1]:
        horn(v,s,72.7 if not fat else 74.1,k)
        v.ell(skin,s*(hx+.56),-2,h+1,5.92,3.31,3.19)
        v.ell('skinshade',s*(hx+1),-4.31,h+1,3.1,1.48,1.4)
        for q in range(4):v.ell(skin,s*(hx+3.6+q),-2,h+1.4+.65*q,1.2,1.91,2.01-.45*q)
    fw=23.68 if k in [4,5] else 21.73
    v.ell(skin,0,-8.2,h-4.2,fw,17.65,19.55,how=2.56)
    if not fat:
        for side in (-1,1):
            for i in range(6):
                x=side*(fw+.4-3.76*((i-2.5)/2.5)**2)
                z=39.63+5.56*i
                v.ell('fur',x,-13.8,z,4.76,5.48,4.57)
    if k==5:
        for side in [-1,1]:v.ell('fur',side*24.36,.83,54.32,8.36,14.63,13.3)
    for i in range(-3,4):
        x=i*5.31;z=72.35-abs(i)**2*.52
        v.ell('fur',x,-15.94,z,5.68,6.41,4.85)
    if k==0:
        v.ell('white',0,-20,70.95,7.17,5.12,6.28)
        v.tube('shade',[(2,-25.12,74),(4,-25,71),(2,-25,68),(-1,-25,68),(-1.55,-25,70.32),(0,-25,70.32)],1)
    if k==1:
        for i in range(18):
            v.ell('fur',i-8,-20.87,70-i*.17,1.73,3.86,2.34)
        for s in [-1,1]:bow(v,17.5*s,-16,77.55,1.18,True)
    if k==2:
        for j,(dx,z,w,dz) in enumerate([(0,80.17,12.5,4.22),(1,84.3,9.03,4),(-.7,88.1,6.38,3.8),(1.43,91.1,3.63,3.29)]):
            v.ell('cream',dx,-3,z-.79,w,8-j*1.53,dz)
            v.ell('fur',dx,-3,z,w,8.17-j*1.53,dz)
        v.line('fur',(2,-3,92),(0,-2.75,96),2.22)
    if k==3:
        for dx in [-6,0,6]:
            for j in range(10):
                v.box('white',dx+j*.35,-21,72-j*.85+abs(dx)*.35,9-j*.85,5.95,1.63)
    if fat:
        for x in [-13,-6,6,13]:
            v.line('fur',(x*.62,-18.77,74),(x*1.4,-18.77,67),4.53,6.2,3.8)
    if k==5:
        for s in [-1,1]:
            v.ell('white',9*s,-23,65.31,6.6,2.81,2.13)
        for j in range(15):
            v.box('fleece',0,-17,22+j,1+j*1.31,6.04,1.8)
        for i in [-2,-1,0,1,2]:
            v.tube('juniper',[(i*.61,0,81),(i*2.17,-1,89-abs(i)),(i*4.56,-1,90-abs(i)*2.5)],1.77)
            v.ell('leaf',i*4.77,-1,91-abs(i)*2.58,2.96,2.62,1.83)
    f=Face(v)
    for s in [-1,1]:
        x=s*(9.82 if k in [4,5] else 8.97)
        z=55
        if k==2:
            f.oval('pupil',x,z,1.95,2.45,2)
            f.pen('heart',[(x-s*2.8,63.42),(x,62.02),(x+s*3,61.86)],.68)
        elif k==5:
            f.oval('nose',x,z,7.7,7.65)
            f.oval('aqua',x,z,6.3,6.23,2)
            f.pen('glint',[(x-3,59),(x+3,52)],1.76,3)
            f.pen('nose',[(s*16.3,56),(s*20.3,59.83)],.81)
        else:
            f.eye(x,z,4.2 if fat else 5.28,s,k in (1,4))
            if k==3:f.pen('pupil',[(s*4,61.78),(s*10,64),(s*14,63.7)],1.66)
            else:f.pen('heart',[(x-s*3.74,63),(x,64.36),(x+3.65*s,63.26)],.74)
        if k in [1,2,4]:f.oval('blusher',s*14.64,49.76,3.26,1.51,2)
    if k==5:
        v.ell('fleece',0,-19.1,36,9.01,3.67,4.28)
        f.pen('nose',[(-3.1,55),(0,56.31),(3.1,55)],1.04)
        for s in [-1,1]:
            v.ell('white',s*5.21,-24.64,45,6.52,3.72,4.1)
            limb(v,'white',[(s*6.72,-25.43,44),(s*11.4,-23.45,40.65)],2.34)
    else:
        f.smile(.4,42.92,6.37 if k!=2 else 3.9,k in (0,1))
    v.ell('nose',0,-25.42,48.13,3.68,2.48,2.28)
    v.ell('glint',-1.2,-27.53,48.94,.89,.73,.74)
    return v

def wolf(k):
    v=V(112,100,112,1)
    red=k==7;small=k==8
    col='wolflight' if red else 'pup' if small else 'wolves'
    for s in [-1,1]:
        x=7*s
        limb(v,col,[(x,0,3.23),(s*6,0,17)],3.1)
        v.ell('robec' if red else col,x,-1.92,3.11,6,8,3.24,how=2.2)
        if not red:
            for t in [-1,0,1]:
                v.ell(col,x+t*3.13,-6.3,2.51,2.19,4.14,2.46)
    if not red:v.ell(col,0,0,23.74,13.63,11.78,15.93)
    for i in range(24):
        u=i/23
        v.ell(col,18*u,8+18*u,17-6*sin(pi*u)+5*u,2.32+3*sin(pi*u),3.43,2+4.31*sin(pi*u))
    if red:
        for z in range(4,39):
            w=11.68+.28*abs(z-21)
            v.ell('robec',0,0,z,w,w*.85,1.42,how=2.54)
            v.box('woolblack' if z<24 else 'glint',0,-w*.85,z,2.75,2.8,1.45)
        v.ell('under',0,0,22,12.41,10.53,1.62)
        v.box('gold',0,-11.02,20.3,5.6,1.53,3.44)
        v.box('under',0,-11.66,21.1,3.35,1.31,1.92)

        for i in range(17):
            x=i*1.87-14.96
            v.ell('woolblack' if i<8 else 'white',x,-7.87,31.22+abs(x)*.32,3.42,5.01,4.9)
    elif small:
        v.ell('blue',0,0,18,14,12.11,9.51)
        v.box('cyan',0,-11.22,14,15,2,7)
        for s in [-1,1]:
            v.line('blue',(s*11,-6.11,34),(s*7,-9.53,22),3.44)
            bulb(v,'red',(s*8,-10,23),2.13)
    else:
        v.ell('amber',0,0,33,14,13.36,4.16)
        for j in range(11):
            v.box('gold',.64,-12,23+j,2+j*2.12,3.12,1.58)
        v.line('brow',(-1.65,-11.91,15),(1.74,-11.89,18.2),1.03)
        v.line('brow',(1.64,-11.91,15),(-1.65,-11.89,18.2),1.03)
    for s in [-1,1]:
        a=(s*11,0,30)
        b=(s*18,-3,22);c=(s*16,-8,15)
        if s<0 and k==6:b=(-18,-6,24);c=(-4,-17,30)
        if red:
            b=(s*19,-4,24);c=(s*14,-8,20) if s<0 else (26,-8,28)
        if small:b=(s*18,-1,29);c=(s*23,-5,31)
        limb(v,'robec' if red else col,[a,b,c],3.16 if red else 2.68)
        if red:bulb(v,'white' if s>0 else 'woolblack',[(x+3*y)/4 for x,y in zip(b,c)],4)
        bulb(v,col,c,3.61)
    if red:
        v.line('iron',(22,-7.33,24),(35,-7.33,37),2.21)
        v.ell('iron',40,-7,42,9.3,2.26,9.31)
        v.ell('steel',40,-8.76,42,7.9,1.42,7.93)
        v.ell('darkwolf',40,-9.46,42,6.99,1.1,6.96)
    # 宽脸、尖耳、侧颊毛。灰太狼的左耳缺口在正面右侧。
    v.ell(col,0,0,57,26.85,22.53,23.15,how=2.36)
    v.ell(col,0,-6.25,53.3,25.41,18.14,18.23,how=2.49)
    for s in [-1,1]:
        for j in range(12):
            f=j/11
            v.ell(col,s*(21+10*f),-1.67,56-3*f,2.18,12.82-8.5*f,10.52*(1-f)+.98)
            v.ell(col,s*(20+8.7*f),-1.47,48.88-1.73*f,1.82,9.4-6.93*f,6.43*(1-f)+.87)
        if small:
            v.ell(col,s*21.85,0,76.08,6.12,6,7.67)
            limb(v,col,[(s*21.8,-2,78.92),(s*27.9,-4.2,71.47),(s*28.44,-5,67.6)],4.02)
            v.line('darkwolf',(s*21.9,-6.5,77),(s*25.21,-7.23,67),1.7)
        else:
            for j in range(21):
                t=j/20
                x=s*(18.46+9.24*t); w=10.1*(1-t)+.73
                v.box(col,x,0,66.34+j,w*2,w*1.53,1.27)
                if 2<j<19:
                    v.box('slate' if red else 'wolflight',x+s*1.64*(1-t),-w*.76,66.34+j,w*.97,1.24,1.24)
            if k==6 and s>0:
                v.box(None,28.33,-.1,71,6.73,15,3)
                v.box(None,28.8,0,74,4.68,15,1.44)
    if k==6:
        for i in range(10):
            v.ell('cap',-3+.6*i,-8,77.2+i,14.7*sqrt(1-(i/10)**2),11.16*sqrt(1-(i/10)**2),1.56)
        v.ell('salmon',-4,-9.65,77.26,15.67,11.76,1.23)
        v.ell('patch',4,-12.45,84.9,6.45,6.18,2.61,how=3)
        for j in range(5):
            v.line('heart',(-2+j*2.41,-15.24,85.1),(j*2.41-2,-17.87,83.67),1.03)
    elif red:
        v.ell('amber',0,-1.4,79.33,10.31,8.73,2.61)
        v.ell('gold',0,-1.44,81.37,10.71,9.31,2.82)
        for j in range(5):
            a=2*pi*j/5
            for i in range(13):
                f=i/12
                wid=5-3.73*f
                v.ell('gold',sin(a)*(7.64+3.71*f),-cos(a)*(7.64+3.71*f)-1.42,81+i,wid,wid,1.75)
            bulb(v,'amber',(11.35*sin(a),-1.42-11.35*cos(a),94),2.01)
        v.ell('red',0,-13.68,83,1.83,1.56,2.12)
    else:
        for i in range(16):
            t=i/15
            v.ell('wolflight',-1.32,-11.72-i*.4,82.33-i,11*(1-t)+.68,6.55*(1-t)+.55,1.79)
        for s in [-1,1]:
            v.line('wolflight',(s*4,-8.44,81.51),(s*10,-11.21,85),2.44)
    f=Face(v)
    for s in [-1,1]:
        x=10.07*s
        if small:
            f.eye(x,56.88,7.31,s)
            f.pen('brow',[(x-3.82,66.43),(x,68.24),(x+3.82,66.43)],1)
            f.oval('blusher',s*16.31,49.37,2.41,1.03,2)
        else:
            X,Z=f.x,f.z
            u=(X-x)/7.14
            lid=60.36+(.29 if red else -.19)*(X-x)*s
            if red:
                f.paint('iris',(u*u+((Z-60.2)/5.3)**2<=1)&(Z>lid-1))
                f.pen('brow',[(s*4.09,65),(s*7.03,67.63),(s*11.47,68.26),(s*15.2,66.87)],.87,2)
                f.pen('brow',[(s*16.09,62.1),(s*18.52,64.3)],.76,2)
            else:
                f.pen('brow',[(s*3.69,66.92),(s*15.87,65.6)],1.64)
            f.paint('glint',((u*u+((Z-59.45)/4.46)**2)<=1)&(Z<lid),1)
            f.paint('pupil',((((X-x+s*.94)/2.36)**2+((Z-59.28)/3.02)**2)<=1)&(Z<lid),2)
            f.paint('brow',(abs(Z-lid)<.59)&(abs(u)<1.1),2)
            f.oval('glint',x-s*1.84,59.19,.77,.78,3)
    if k==6:
        f.pen('nose',[(-19,60),(-12.1,40)],.72)
        for t in range(5):
            x=-18.2+t*1.51;z=56.4-t*3.55
            f.pen('nose',[(x-2,z-.73),(x+2,z+.78)],.58,2)
        zz=43.25+.019*f.x**2
        f.paint('brow',(f.z<zz+1.96)&(f.z>zz-2.42)&(abs(f.x)<13.8))
        f.paint('glint',(f.z<zz+1.32)&(f.z>zz-1.55)&(abs(f.x)<12.95),2)
        f.pen('nose',[(-14.7,48),(-10.61,46.55),(-3.23,45.04),(6.08,45.62),(12.7,48.21),(16.09,50.13)],.67,3)
        f.pen('brow',[(9.18,46.01),(9.18,47.25)],.72,3)
    elif red:
        f.oval('pupil',16.84,53.84,1.28,1.25,2)
        f.oval('lip',0,45.45,5.13,1.68)
        f.pen('under',[(-6.31,45.39),(1.42,45.31),(6,46.39)],.62,2)
        f.oval('glint',-2.66,46.14,1.01,.62,3)
    else:
        f.smile(0,44.51,5.81)
    v.ell('nose',0,-24.58,51.53 if small else 51.3,3.64 if red else 4.89,3.19,2.68)
    v.ell('glint',-1.53,-27.33,52.41,1.18,.68,.78)
    return v

# 每个角色一份网格，直接以双脚下方为原点。
cast=[
('喜羊羊',-35.74,-23.11,4.62,14,'村口','卷毛、棕角、蓝白鞋、金铃铛'),
('美羊羊',-35.12,-5.04,4.48,23,'村内主路','双圆点蝴蝶结、粉角、围巾'),
('懒羊羊',-30.27,-4.11,4.14,-21,'村内主路','雪糕形卷毛、黄口水巾、青草蛋糕'),
('沸羊羊',3.65,20.88,4.75,-22,'运动场','棕肤、浓眉、蓝臂带、凉鞋'),
('暖羊羊',-.91,21.75,5.51,18,'运动场','宽体、毛绒手臂、心形挎包和红鞋'),
('慢羊羊',-38.38,18.15,4.73,20,'校内喷泉旁','圆镜、白眉白胡、头顶草和手杖'),
('灰太狼',-32.17,-49.41,5.04,-22,'吊桥森林端','缺耳、补丁帽、刀疤、黄巾'),
('红太狼',63.62,5.35,5.86,-14,'狼堡前','狼脸、金冠、紫眼影、红袍、痣和平底锅'),
('小灰灰',58.82,4.83,3.21,19,'狼堡前','垂耳、灰色额毛、蓝背带裤')]
origin=g.root
people=[]
for k,(name,x,y,h,ang,spot,feature) in enumerate(cast):
    v=sheep(k) if k<6 else wolf(k)
    o=v.emit(name,16,(x,y,0))
    bottom=min(z.co.z for z in o.data.vertices)
    dh=max(z.co.z for z in o.data.vertices)-bottom
    for z in o.data.vertices:
        z.co.z-=bottom
        z.co*=h/dh
    o.data.update()
    o.rotation_euler.z=radians(ang)
    o['角色']=name;o['地点']=spot;o['造型']=feature
    people.append(o)
bpy.context.view_layer.update()
# 住民近景取自原位，不往画面内贴二维人像。
g.cols[14]=g.cols[17]
close=[
    g.perspective('10 村口 · 喜羊羊',(-32.18,-30.4,2.84),(-35.98,-23.17,2.47),27.6),
    g.perspective('11 主路 · 美羊羊与懒羊羊',(-32.93,-18.12,3.83),(-32.93,-4.72,3.62),33),
    g.perspective('12 操场 · 沸羊羊与暖羊羊',(1.49,14.96,3.83),(1.44,21.2,2.7),17.36),
    g.perspective('13 校园 · 慢羊羊',(-35.28,12.45,2.93),(-38.09,18.14,2.38),22),
    g.perspective('14 林边 · 灰太狼',(-32.64,-59.42,3.27),(-32.17,-49.41,2.44),32),
    g.perspective('15 狼堡 · 红太狼和小灰灰',(61.43,-7.47,4.1),(61.57,4.91,2.92),33.4)
]
close[3].data.clip_start=2.6
roster=bpy.data.scenes.new('角色图鉴 · 六羊三狼')
bpy.context.window.scene=roster
g.sc=roster
g.root=bpy.data.objects.new('图鉴 · 角色台',None)
roster.collection.objects.link(g.root)
for i,n in [(12,'图鉴 · 九位角色'),(13,'图鉴 · 三层草台'),(14,'图鉴 · 合影和单人镜头')]:
    c=bpy.data.collections.new(n);roster.collection.children.link(c);g.cols[i]=c
g.light()
roster.view_settings.exposure=-.39
roster.cycles.samples=14
roster.render.filepath='//角色出图/'
roster['说明']='主场景和角色图鉴共用角色网格。每个角色的原点位于脚下。'
# 宽银幕正面合影，另设每位角色独立镜头。
order=[5,3,2,0,1,4,6,8,7]
xs=[-19.6,-14.65,-9.84,-5.16,.1,5.6,11.18,15.89,20.43]
book=[]
for i,o in enumerate(people):
    j=order.index(i);x=xs[j];h=cast[i][3]
    q=o.copy();q.data=o.data;g.mark(q,12,(x,0,0))
    q.rotation_euler.z=radians([8,7,4,5,-4,-5,2,-6,-9][j])
    q.name='合影 · '+o.name
    book.append(q)
m=g.Mesh()
for x,w,c in [(-7.3,29.73,'meadow'),(16.91,17.1,'thicket')]:
    for z,h,co in [(-1.11,.53,'soil'),(-.58,.29,'loam'),(-.29,.29,c)]:
        m.cube(co,x,0,z,w,5.6,h)
        for side in [-1,1]:m.cube(co,x,side*3.0125,z,w-.8,.425,h)
for x in [-21.78,-17.4,-11.82,-7.87,-2.4,2.85,8.9,13.7,17.82,24]:
    for j in range(3):
        m.cube('bush' if x<8 else 'gloom',x+j*.143,-1.07+j*.19,0,.23,.19,.19+.19*(j%2))
        if j==1:m.cube('gold' if x<8 else 'lilac',x+j*.143,-1.07+j*.19,.39,.21,.19,.16)
m.emit('合影 · 草地',13)
# 另外一套独立展示台，避免拍摄单人图时切到邻居。
singles=[]
for i,o in enumerate(people):
    x=-56+i*14
    q=o.copy();q.data=o.data;g.mark(q,12,(x,40,0));q.name='单人 · '+o.name
    q.rotation_euler.z=0
    v=V(7,7,1,6)
    for ix in range(42):
        for iy in range(42):
            if math.hypot(ix-20.5,iy-20.5)>18:continue
            v.ar[ix,iy,:2]=g.K['soil'];v.ar[ix,iy,2:4]=g.K['loam']
            v.ar[ix,iy,4:]=g.K['meadow' if i<6 else 'thicket']
    v.emit('单人台 · '+o.name,13,(x,40,-1))
    h=cast[i][3]
    singles.append(g.camera('角色 %02d · '%(i+1)+o.name,(x,40,(h-.81)*.5),-10 if i!=7 else 10,9,max(7.72,(h+2.41)*1.6)))
# 另设前、后及两组全身合照
portraits=[g.camera('00 六羊三狼 · 全身合照',(1.6,0,2.54),0,5,52),
           g.camera('11 羊村六位',( -7.14,0,2.33),0,7,31.6),
           g.camera('12 狼堡一家',(16.53,0,2.5),0,7,18.27),
           g.camera('13 背面 · 尾巴与侧影',(1.6,0,2.54),180,10,52)]
for cam in portraits+singles:
    cam.data.clip_start=259
    cam.data.clip_end=282
roster.camera=portraits[0]
roster.render.resolution_x=2600;roster.render.resolution_y=620
bpy.context.view_layer.update()
bpy.context.window.scene=sc
bpy.context.view_layer.update()

# 合照和个人镜头采用不同画幅，在 Blender 里直接选场景即可。
singles_scene=bpy.data.scenes.new('角色单人像 · 选相机切换')
g.sc=singles_scene
bpy.context.window.scene=singles_scene
for j in [12,13]:
    singles_scene.collection.children.link(g.cols[j])
lightcol=bpy.data.collections.new('单人取景')
singles_scene.collection.children.link(lightcol)
for c in singles:
    g.cols[14].objects.unlink(c);lightcol.objects.link(c)
for o in list(g.cols[14].objects):
    if o.type=='LIGHT':lightcol.objects.link(o)
singles_scene.collection.objects.link(g.root)
singles_scene.world=roster.world
singles_scene.render.engine='CYCLES';singles_scene.cycles.samples=14
singles_scene.cycles.use_denoising=True
singles_scene.view_settings.view_transform='Standard'
singles_scene.view_settings.exposure=-.39
singles_scene.render.resolution_x=1600;singles_scene.render.resolution_y=1000
singles_scene.camera=singles[0];singles_scene.render.filepath='//单人像/'
roster.render.resolution_x=2640;roster.render.resolution_y=640
portraits[1].data.ortho_scale=39
portraits[2].data.ortho_scale=37
for o in portraits:o['说明']='合影按横幅取景，各角色按同一比例展示。'
bpy.context.window.scene=sc
sc['角色']='16 角色 · 六羊三狼。每个网格原点在脚下。角色单人像和合影使用链接网格。'
txt=next(t for t in bpy.data.texts if t.name.startswith('先读我'))
txt.clear()
txt.write("""青青草原 · 早期造型的九角色体素版
主场景的「16 角色 · 六羊三狼」可整体关闭。选中角色后按 G 移动，R Z 转身。
01 全景，02–09 建筑镜头，10–15 为角色近景。小键盘 0 退出相机，中键旋转。
在大纲视图选中相机后，Ctrl + 小键盘 0 切换，F12 渲染。查看地下室请先关闭 06 集合的显示和渲染。
右上角还可切换住宅图鉴、角色图鉴和角色单人像。编辑网格会同步到对应图鉴，移动对象只影响本场景。
这是一组静态模型，角色形象取自经典系列不同时期，没有制作动画绑定。以工程目录中的画面对照页查阅参考和取舍。
""")
out=Path(sys.argv[sys.argv.index('--with-cast')+1]).resolve() if '--with-cast' in sys.argv else src
out.mkdir(parents=True,exist_ok=True)
result=out/'青青草原_九角色版.blend'
if result.exists():raise FileExistsError('请指定空的构建目录，保留现有成果。')
bpy.context.view_layer.update()
sc.camera=next(o for o in sc.objects if o.type=='CAMERA' and o.name.startswith('01 '))
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(result),compress=True)
print('完成九人场景',result,flush=True)
