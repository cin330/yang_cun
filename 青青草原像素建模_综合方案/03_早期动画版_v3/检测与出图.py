# -*- coding:utf-8 -*-
"""Blender 5.0 后台检查与静帧输出。运行示例见同目录说明。不会回写 blend。"""
import bpy, json, sys, math, itertools, csv
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

dest=Path(bpy.data.filepath).parent
scene=next(x for x in bpy.data.scenes if x.name.startswith('青青草原'))
gallery=next(x for x in bpy.data.scenes if x.name.startswith('住宅图鉴'))
bpy.context.window.scene=scene
bpy.context.view_layer.update()
def mesh(s):return [o for o in s.objects if o.type=='MESH']
def cams(s):return sorted([o for o in s.objects if o.type=='CAMERA'],key=lambda o:o.name)
def pts(o):return [o.matrix_world @ Vector(c) for c in o.bound_box]
def lohi(a):
    return [[f(p[i] for p in a) for i in range(3)] for f in (min,max)]
def geo(k):return [o for o in mesh(scene) if o.get('分区','')==k]
def bvh(o):return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
def report():
    ms=mesh(scene)
    assert len(cams(scene))==9 and len(cams(gallery))==5
    assert scene.camera==cams(scene)[0]
    assert not any(o.hide_render for o in ms)
    assert not any(o.name in ('Cube','Camera','Light') for o in scene.objects)
    assert all(o.data and len(o.data.polygons)>0 and len(o.data.materials)>0 for o in ms+mesh(gallery))
    assert not any(o.data.library or o.library for o in ms+mesh(gallery))
    valid={o.data for o in ms+mesh(gallery)}
    damaged=[]
    for data in valid:
        cl=data.copy()
        if cl.validate():damaged.append(data.name)
        bpy.data.meshes.remove(cl)
    assert not damaged,damaged
    houses=['喜羊羊家','沸羊羊家','懒羊羊家','美羊羊家','暖羊羊家']
    for k in houses:
        assert all(o.data in {h.data for h in mesh(gallery)} for o in geo(k))
    groups=houses+['羊村大门','左岗楼','右岗楼','狼堡','学校运动场','大肥羊学校','校内喷泉','慢羊羊实验室 · 地面']
    shapes={o:bvh(o) for k in groups for o in geo(k)}
    conflicts=[]
    for a,b in itertools.combinations(groups,2):
        for i,j in itertools.product(geo(a),geo(b)):
            if shapes[i].overlap(shapes[j]):conflicts.append((i.name,j.name))
    # 记录枝叶与建筑外壳是否相交，便于调整装饰
    trees=[o for o in ms if o.users_collection[0].name.startswith(('11 ','12 '))]
    hits=[]
    for tree in trees:
        bv=bvh(tree)
        for k in houses+['狼堡','左岗楼','右岗楼','大肥羊学校','慢羊羊实验室 · 地面']:
            for obj in geo(k):
                if k=='大肥羊学校' and obj.name.startswith('校门'):continue
                if k=='慢羊羊实验室 · 地面' and '地盖' in obj.name:continue
                if bv.overlap(shapes[obj]):hits.append((tree.name,list(round(v,2) for v in tree.location),obj.name))
    def envelope(objects):return lohi([c for o in objects for c in pts(o)])
    housez={k:round(envelope(geo(k))[0][2],4) for k in houses+['狼堡','大肥羊学校','羊村大门']}
    assert max(abs(v) for v in housez.values())<.001
    a=geo('地形')[0]
    def ground(x,y):
        hit,q,_,_=a.ray_cast((x,y,22),(0,0,-1))
        assert hit
        return round(q[2]+a.location.z,3)
    lev=[ground(-33.1,y) for y in [-46.1,-36.1,-26.1,-20.1]]
    assert lev==[0,-3.5,0,0],lev
    gate,bridge=(envelope(geo(k)) for k in ('羊村大门','青青河吊桥'))
    assert abs(sum(a[0] for a in gate)-sum(a[0] for a in bridge))<.01
    assert bridge[0][2]>-3.5
    assert ground(-17.1,34.1)==-7.5
    # 用实际网格顶点检查主相机和顶视相机
    corners={}
    for i in [0,5]:
        cam=cams(scene)[i]
        M=cam.matrix_world.inverted()
        W=cam.data.ortho_scale;H=W*scene.render.resolution_y/scene.render.resolution_x
        extremes=lohi([M @ o.matrix_world @ v.co for o in ms for v in o.data.vertices])
        window=[.5+extremes[0][0]/W,.5+extremes[0][1]/H,.5+extremes[1][0]/W,.5+extremes[1][1]/H]
        assert min(window)>0 and max(window)<1,(cam.name,window)
        corners[cam.name]=[round(z,4) for z in window]
    print('Bvh',conflicts,'Trees',hits,'bounds',corners,flush=True)
    with (dest/'地标实测坐标.csv').open('r',encoding='utf-8-sig') as f:
        rows=list(csv.reader(f))[1:]
        for row in rows:
            kk=row[0];low,high=envelope(geo(kk))
            check=[(low[j]+high[j])*.5 for j in (0,1)]+[low[2]]+[high[j]-low[j] for j in range(3)]
            assert max(abs(float(e)-v) for e,v in zip(row[2:8],check))<.0011,kk
    res={'软件':bpy.app.version_string,'主场景网格对象数':len(ms),'主场景相机数':len(cams(scene)),'图鉴相机数':len(cams(gallery)),
      '五栋住宅与图鉴共享网格':True,'检查过的独立网格数':len(valid),'Blender网格基础数据检查异常':damaged,'地标表与工程一致的行数':len(rows),
      '分组相交测试的范围':groups,'不同分组数对':len(list(itertools.combinations(groups,2))),'发现相交的对象对':conflicts,
      '树木和建筑主体表面相交':hits,'主建筑Z下界':housez,'主视图与俯视图归一化投影边界':corners,'桥南端、河面、桥北端、门下地形高程':lev,
      '地下室地形挖空深度':7.5,'门桥中心X':-33,'说明':'基础数据检查和指定分组表面相交测试，不包括每根草叶、同一组件的相互嵌接和制造用封闭性检查。'}
    (dest/'工程检查.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
    return res

def render():
    gpu=False
    try:
        pref=bpy.context.preferences.addons['cycles'].preferences
        if [x for x in pref.get_devices_for_type('OPTIX') if x.type=='OPTIX']:
            pref.compute_device_type='OPTIX'
            for x in pref.devices:x.use=x.type=='OPTIX'
            gpu=True
    except Exception as e:print(e)
    out=dest/'预览'
    out.mkdir(exist_ok=True)
    lid=next(c for c in scene.collection.children if c.name.startswith('06 '))
    for j,s in enumerate([scene,gallery]):
        bpy.context.window.scene=s
        labels=[['全景','羊村大门','大肥羊学校','狼堡','青青河吊桥','全域俯视','羊村俯视','地下实验室','实验室入口'],['喜羊羊家','沸羊羊家','懒羊羊家','美羊羊家','暖羊羊家']][j]
        for i,cam in enumerate(cams(s)):
            num=i+1+9*j
            if '--only' in sys.argv and str(num) not in sys.argv[sys.argv.index('--only')+1:]:continue
            if '--quick' in sys.argv and num not in [3,5,8,9,10,11,13,14]:continue
            s.camera=cam
            lid.hide_render=(num==8)
            s.cycles.device='GPU' if gpu else 'CPU'
            s.cycles.samples=6 if '--quick' in sys.argv else (16 if num in [1,2,3] else 12)
            w=800 if '--quick' in sys.argv else 2560 if num==1 else 1600 if j==0 else 1120
            s.render.resolution_x=w;s.render.resolution_y=w*5//8
            s.render.filepath=str(out/('%02d_%s.png'%(num,labels[i])))
            bpy.ops.render.render(write_still=True,scene=s.name)
    lid.hide_render=False
if __name__=='__main__':
    results=report()
    if '--render-stills' in sys.argv:render()
