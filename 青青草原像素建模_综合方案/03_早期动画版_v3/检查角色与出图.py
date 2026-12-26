# -*- coding: utf-8 -*-
"""在 Blender 后台打开九角色版后运行。支持 --render-stills 生成预览。"""
import bpy,math,csv,sys,json,itertools
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

dest=Path(bpy.data.filepath).parent
main,stage,solo=[next(s for s in bpy.data.scenes if s.name.startswith(x)) for x in ['青青草原','角色图鉴','角色单人像']]
bpy.context.window.scene=main
bpy.context.view_layer.update()
actors=[bpy.data.objects[k] for k in '喜羊羊 美羊羊 懒羊羊 沸羊羊 暖羊羊 慢羊羊 灰太狼 红太狼 小灰灰'.split()]
def cameras(s):
    return sorted([c for c in s.objects if c.type=='CAMERA'],key=lambda x:x.name)
def limits(o):
    P=[o.matrix_world @ Vector(p) for p in o.bound_box]
    return tuple([fn(p[i] for p in P) for i in range(3)] for fn in [min,max])
def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
def verify():
    assert len(actors)==len(set(o.data for o in actors))==9
    assert len(cameras(main))==15 and len(cameras(stage))==4 and len(cameras(solo))==9
    meshes=[o for o in main.objects if o.type=='MESH']
    assert all(not ob.data.library for ob in meshes)
    geo=next(o for o in meshes if o.name.startswith('草原剖面'))
    boxes={o:limits(o) for o in meshes};cache={}
    hits=[];bottom={};n=0
    with (dest/'角色位置.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['角色','位置','X','Y','Z','高度','朝向角Z','网格面数','识别特征'])
        for o in actors:
            lo,hi=boxes[o];x,y,z=o.location
            ok,p,_,_=geo.ray_cast((x,y,26),(0,0,-1))
            assert ok
            ground=p[2]+geo.location.z
            bottom[o.name]=round(lo[2]-ground,4)
            assert abs(lo[2]-ground)<.001
            assert o in meshes and not o.hide_render and o.data.polygons
            assert any(a.data==o.data for a in solo.objects) and any(a.data==o.data for a in stage.objects)
            m=o.data.copy()
            assert not m.validate(),o.name
            bpy.data.meshes.remove(m)
            w.writerow([o.name,o['地点'],round(x,3),round(y,3),round(z,3),round(hi[2]-lo[2],3),round(math.degrees(o.rotation_euler.z)),len(o.data.polygons),o['造型']])
            cache[o]=bvh(o)
            for other in meshes:
                if other==o or other==geo:continue
                a,b=boxes[other]
                if any(a[i]>hi[i] or b[i]<lo[i] for i in range(3)):continue
                if other not in cache:cache[other]=bvh(other)
                n+=1
                overlap=cache[o].overlap(cache[other])
                if overlap:
                    high=max(max((other.matrix_world@other.data.vertices[j].co).z for j in other.data.polygons[t].vertices) for _,t in overlap)
                    if high>.06:hits.append((o.name,other.name,len(overlap),round(high,2)))
    group=['村口','村内主路','运动场','校内喷泉旁','吊桥森林端','狼堡前']
    frame=[]
    for s,cams,who in [(main,cameras(main)[9:],[[o for o in actors if o['地点']==k] for k in group]),
            (stage,cameras(stage)[:1],[[o for o in stage.objects if o.name.startswith('合影 · ') and o.get('角色')]]),
            (solo,cameras(solo),[[next(p for p in solo.objects if p.name.startswith('单人 · ') and p.data==o.data)] for o in actors])]:
        bpy.context.window.scene=s
        bpy.context.view_layer.update()
        for cam,items in zip(cams,who):
            for ob in items:
                pr=[world_to_camera_view(s,cam,ob.matrix_world@v.co) for v in ob.data.vertices]
                margin=min(min(p.x,p.y,1-p.x,1-p.y) for p in pr)
                if margin<0:frame.append((cam.name,ob.name,round(margin,4)))
    bpy.context.window.scene=main
    print('相交',hits,'镜头裁边',frame,'脚底',bottom,flush=True)
    stats={'软件':bpy.app.version_string,'角色网格':9,'穿入其他物件的面检查（超过地表 0.06 格）':hits,'包围盒筛选后测试的网格对次数':n,'九人脚底与地形高差':bottom,
        '角色相机主体越界':frame,'模型与图鉴共享网格':True,'说明':'以九个原位角色的网格对场景其他物件检验，地面薄线和整块地形另行处理。镜头范围检验覆盖六个近景、正面合照、九张单人图。未测试动画或打印。'}
    (dest/'角色检查.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
def render():
    out=dest/'角色预览'
    out.mkdir(exist_ok=True)
    gpu=False
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        if [x for x in prefs.get_devices_for_type('OPTIX') if x.type=='OPTIX']:
            prefs.compute_device_type='OPTIX'
            for x in prefs.devices:x.use=x.type=='OPTIX'
            gpu=True
    except Exception as err:print(err)
    def shot(s,cam,name,w,h):
        if '--only' in sys.argv and name[:2] not in sys.argv[sys.argv.index('--only')+1:]:return
        bpy.context.window.scene=s
        s.camera=cam
        s.cycles.samples=12
        s.cycles.device='GPU' if gpu else 'CPU'
        s.render.resolution_x=w;s.render.resolution_y=h
        s.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True,scene=s.name)
    shot(main,cameras(main)[0],'00_九人全景',2560,1600)
    shot(stage,cameras(stage)[0],'01_六羊三狼',3000,720)
    for j,key in enumerate(['喜羊羊','美羊羊与懒羊羊','沸羊羊与暖羊羊','慢羊羊','灰太狼','红太狼与小灰灰']):
        shot(main,cameras(main)[9+j],'%02d_'%(j+2)+key,1360,850)
    for j,o in enumerate(actors):shot(solo,cameras(solo)[j],'%02d_'%(j+8)+o.name,960,600)
    shot(stage,cameras(stage)[-1],'17_背面',2640,640)
verify()
if '--render-stills' in sys.argv:render()
