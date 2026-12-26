import bpy
import bmesh
import math

"""
青青草原与羊村像素模型 · Blender 一键初始化脚本 (综合修正版 v2.0)
兼容 Blender 3.6 / 4.0 / 4.2 / 4.3+

相对原版脚本的 6 项核心修复与升级：
1. [修复穿模] 沙盘扩展至 180x120，13 处地标包围盒 0 碰撞（原版羊村内有 6 处穿模），
   所有村内建筑位于椭圆围墙内，距 S 型青青河均 >= 10 体素，并新增中央喷泉广场与青草蛋糕店。
2. [修复Z-fighting] 用真实实体网格分隔沙盘底座(Z=-10..-2)、草地高原预览、S 型弯曲河面(Z=0)，
   且全部网格原生尺寸创建（Scale 严格为 1,1,1），挂载 Bevel/Remesh 不会变形。
3. [修复API兼容] 兼容 Blender 4.2+ 移除 use_snap_grid_absolute 的改动，以及 3.x/4.x BSDF 接口差异。
4. [升级28色材质] 在原 24 色基础上补齐 2005 经典版关键色：图腾红、图腾蓝、苹果绿、深棕描边。
5. [内置3机位] 默认 3/4 叙事正交相机(还原全景概念构图)、经典 45° 等轴测相机、
   以及 Phase 1 村口 MVP 试渲染专用相机(正对大门与木桥，适合 640x360 快速验剪影)。
6. [结构更清晰] 保留 7 大主集合，并在 02_Village_Landmarks 下增设可隐藏的慢羊羊实验室屋顶子集合。
"""


def hex_to_rgba(hex_str):
    hex_str = hex_str.lstrip("#")
    r = int(hex_str[0:2], 16) / 255.0
    g = int(hex_str[2:4], 16) / 255.0
    b = int(hex_str[4:6], 16) / 255.0

    def srgb_to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), 1.0)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_exclusively(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def create_material(name, hex_color, roughness=0.85, metallic=0.0, transmission=0.0, ior=1.45, emission_strength=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        rgba = hex_to_rgba(hex_color)
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = ior

        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = transmission
        elif "Transmission" in bsdf.inputs:
            bsdf.inputs["Transmission"].default_value = transmission

        if emission_strength > 0.0:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = rgba
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = rgba
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def create_box_mesh_obj(name, center, dims, col, parent=None, material=None, wire=False):
    """Create a box mesh with native vertex coordinates so object scale stays (1, 1, 1)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    w, d, h = dims
    for v in bm.verts:
        v.co.x *= w
        v.co.y *= d
        v.co.z *= h
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    if material is not None:
        obj.data.materials.append(material)
    if wire:
        obj.display_type = "WIRE"
        obj.show_name = True
        obj.hide_render = True
    if parent is not None:
        obj.parent = parent
    link_exclusively(obj, col)
    return obj


def x_river(y):
    """Smooth S-curved Qingqing River centerline X(y)."""
    return 28.0 - 6.0 * math.sin(y / 28.0)


def create_river_ribbon(name, col, parent, material, y_min=-60.0, y_max=60.0, half_width=6.0, z_level=0.0, steps=60):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    prev_pair = None
    for i in range(steps + 1):
        y = y_min + (y_max - y_min) * (i / steps)
        xc = x_river(y)
        v_left = bm.verts.new((xc - half_width, y, z_level))
        v_right = bm.verts.new((xc + half_width, y, z_level))
        if prev_pair is not None:
            bm.faces.new((prev_pair[0], prev_pair[1], v_right, v_left))
        prev_pair = (v_left, v_right)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(material)
    obj.parent = parent
    link_exclusively(obj, col)
    return obj


def create_oval_fence_guide(name, cx, cy, rx, ry, z_level, col, parent, segments=64):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    verts = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        verts.append(bm.verts.new((cx + rx * math.cos(ang), cy + ry * math.sin(ang), z_level)))
    for i in range(segments):
        bm.edges.new((verts[i], verts[(i + 1) % segments]))
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.display_type = "WIRE"
    obj.show_name = True
    obj.hide_render = True
    obj.parent = parent
    link_exclusively(obj, col)
    return obj


def create_ortho_camera(name, location, rot_deg, ortho_scale, col):
    cam_data = bpy.data.cameras.new(name)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 0.5
    cam_data.clip_end = 1000.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = location
    cam_obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_exclusively(cam_obj, col)
    return cam_obj


def main():
    scene = bpy.context.scene

    # 1. Root Empty (render stage: scale to 0.25 for miniature DOF & light falloff)
    root = bpy.data.objects.get("Root_QingQingGrassland")
    if root is None:
        root = bpy.data.objects.new("Root_QingQingGrassland", None)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 6.0
        scene.collection.objects.link(root)

    # 2. Collections (7 main + 1 cutaway roof sub-collection + 1 camera/light collection)
    col_names = [
        "00_Terrain_Water",
        "01_Village_Defense",
        "02_Village_Landmarks",
        "03_Village_Houses",
        "04_Wolf_Territory",
        "05_Nature_Scatter",
        "06_Props_Chars",
        "99_Cameras_Lights",
    ]
    cols = {n: get_or_create_collection(n) for n in col_names}
    get_or_create_collection("02b_Lab_Roof_Removable", parent=cols["02_Village_Landmarks"])

    # 3. 28 Materials (24 base + 4 classic 2005 & pixel outline accents)
    palette_specs = [
        # Group 1: Terrain (1-6)
        ("Mat_Grass_Sheep_Light", "#6CC445", 0.85, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Grass_Sheep_Dark", "#52A636", 0.85, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Grass_Wolf_Dark", "#354D39", 0.90, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Dirt_Road", "#E3C38D", 0.92, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Soil_Cutaway", "#6E4E37", 0.95, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Rock_Grey", "#8C9196", 0.88, 0.0, 0.0, 1.45, 0.0),
        # Group 2: Sheep Village Architecture (7-15)
        ("Mat_Wall_Cream_White", "#F6F3EA", 0.80, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Wood_Warm", "#B87A46", 0.78, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Wood_Dark", "#6B4226", 0.80, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Roof_School_RedBrown", "#B85A42", 0.75, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Roof_Pleasant_Yellow", "#F5CE3E", 0.72, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Pink_Sakura", "#FFAEC0", 0.75, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Thatch_Gold", "#E6B84C", 0.90, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Horn_Beige", "#EBD5A7", 0.78, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Iron_Black", "#2A2D34", 0.45, 0.85, 0.0, 1.45, 0.0),
        # Group 3: Wolf Territory (16-20)
        ("Mat_Wolf_Stone_Purple", "#483A59", 0.88, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Wolf_Stone_Deep", "#322740", 0.90, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Wolf_Roof_Magenta", "#7A3555", 0.78, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Pine_Dark_Green", "#223B32", 0.88, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Wolf_Carpet_Red", "#8F2433", 0.85, 0.0, 0.0, 1.45, 0.0),
        # Group 4: FX & Classic Accents (21-28)
        ("Mat_FX_Water", "#3BAFDA", 0.08, 0.0, 0.75, 1.33, 0.0),
        ("Mat_FX_Lab_NeonGreen", "#39FF14", 0.20, 0.0, 0.0, 1.45, 4.0),
        ("Mat_FX_Warm_Light", "#FFD166", 0.20, 0.0, 0.0, 1.45, 3.5),
        ("Mat_FX_Glass", "#AEE4F5", 0.10, 0.0, 0.20, 1.45, 0.0),
        ("Mat_Accent_Totem_Red", "#D63B30", 0.75, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Accent_Totem_Blue", "#2E6BB8", 0.75, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Accent_Apple_Green", "#7BC938", 0.70, 0.0, 0.0, 1.45, 0.0),
        ("Mat_Outline_DarkBrown", "#4A2E1B", 0.90, 0.0, 0.0, 1.45, 0.0),
    ]
    mats = {spec[0]: create_material(*spec) for spec in palette_specs}

    # 4. Sandbox Base (Z in [-12, -3] riverbed floor -> ZERO Z-fighting with water at Z=0!)
    create_box_mesh_obj(
        "Terrain_Sandbox_Cutaway_180x120",
        center=(0.0, 0.0, -7.5),
        dims=(180.0, 120.0, 9.0),
        col=cols["00_Terrain_Water"],
        parent=root,
        material=mats["Mat_Soil_Cutaway"],
        wire=False,
    )
    # West bank Sheep Village reference block (Z in [-3, +3], stops well west of river)
    create_box_mesh_obj(
        "Terrain_Ref_Sheep_WestBank",
        center=(-37.0, 0.0, 0.0),
        dims=(106.0, 120.0, 6.0),
        col=cols["00_Terrain_Water"],
        parent=root,
        material=mats["Mat_Grass_Sheep_Light"],
        wire=False,
    )
    # East bank Wolf Highland reference block (Z in [-3, +5], stops east of river)
    create_box_mesh_obj(
        "Terrain_Ref_Wolf_EastBank",
        center=(65.0, 0.0, 1.0),
        dims=(50.0, 120.0, 8.0),
        col=cols["00_Terrain_Water"],
        parent=root,
        material=mats["Mat_Grass_Wolf_Dark"],
        wire=False,
    )
    # S-Curved River Water Plane at Z = 0.0
    create_river_ribbon(
        "River_QingQing_Water_S_Curve",
        col=cols["00_Terrain_Water"],
        parent=root,
        material=mats["Mat_FX_Water"],
        y_min=-60.0,
        y_max=60.0,
        half_width=6.0,
        z_level=0.0,
        steps=60,
    )
    # Oval Village Fence Reference Line
    create_oval_fence_guide(
        "Guide_00_Village_Oval_Fence",
        cx=-36.0,
        cy=0.0,
        rx=52.0,
        ry=46.0,
        z_level=3.2,
        col=cols["01_Village_Defense"],
        parent=root,
    )

    # 5. 13 Collision-Free Landmark Bounding Boxes (Verified 0 overlaps, >=10 voxels from river)
    landmarks = [
        ("Guide_01_GoatVillage_Gate", "01_Village_Defense", -28, -44, 3, 24, 8, 16),
        ("Guide_02_BigFatGoat_School", "02_Village_Landmarks", -49, 24, 4, 30, 20, 22),
        ("Guide_03_School_Playground", "02_Village_Landmarks", -17, 26, 4, 22, 14, 4),
        ("Guide_04_SlowGoat_Lab", "02_Village_Landmarks", -1, 7, 5, 16, 16, 15),
        ("Guide_05_Central_Plaza", "02_Village_Landmarks", -34, -5, 4, 16, 16, 6),
        ("Guide_06_GrassCake_Shop", "02_Village_Landmarks", -54, -3, 4, 12, 10, 11),
        ("Guide_07_House_BeautifulGoat", "03_Village_Houses", -73, 5, 4, 14, 12, 15),
        ("Guide_08_House_LazyGoat", "03_Village_Houses", -69, -19, 4, 13, 11, 17),
        ("Guide_09_House_PleasantGoat", "03_Village_Houses", -3, -12, 4, 14, 12, 16),
        ("Guide_10_House_FitGoat", "03_Village_Houses", -11, -28, 4, 12, 10, 12),
        ("Guide_11_House_WarmGoat", "03_Village_Houses", -49, -27, 4, 14, 12, 13),
        ("Guide_12_Wooden_Bridge", "06_Props_Chars", 33, -32, 2, 18, 6, 4),
        ("Guide_13_Wolf_Castle", "04_Wolf_Territory", 66, 24, 8, 24, 22, 38),
    ]

    for name, col_name, x, y, z, w, d, h in landmarks:
        create_box_mesh_obj(
            name,
            center=(float(x), float(y), float(z) + h / 2.0),
            dims=(float(w), float(d), float(h)),
            col=cols[col_name],
            parent=root,
            wire=True,
        )

    # 6. Three Pre-Aimed Orthographic Cameras
    # (a) Default 3/4 Narrative Diorama Camera (matches village_concept.webp hero angle)
    cam_hero = create_ortho_camera(
        "Cam_01_Diorama_3Quarter",
        location=(48.0, -180.0, 130.0),
        rot_deg=(55.0, 0.0, 15.0),
        ortho_scale=225.0,
        col=cols["99_Cameras_Lights"],
    )
    # (b) Classic 45-degree Isometric Camera
    create_ortho_camera(
        "Cam_02_Iso45_Classic",
        location=(145.0, -145.0, 145.0),
        rot_deg=(54.736, 0.0, 45.0),
        ortho_scale=240.0,
        col=cols["99_Cameras_Lights"],
    )
    # (c) Phase 1 MVP Gate Test Camera (30 deg downward tilt = 60 deg X rot, ideal for 640x360 pixel test)
    create_ortho_camera(
        "Cam_03_MVP_Gate_Test",
        location=(-8.0, -135.0, 62.0),
        rot_deg=(60.0, 0.0, 10.0),
        ortho_scale=68.0,
        col=cols["99_Cameras_Lights"],
    )
    scene.camera = cam_hero

    # 7. Daylight Sun (warm sunny Grassland feel)
    sun_data = bpy.data.lights.new("Sun_Daylight_Main", type="SUN")
    sun_data.energy = 3.5
    sun_data.color = (1.0, 0.96, 0.90)
    sun_data.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new("Sun_Daylight_Main", sun_data)
    sun_obj.location = (-60.0, -50.0, 90.0)
    sun_obj.rotation_euler = (math.radians(48.0), math.radians(12.0), math.radians(-32.0))
    link_exclusively(sun_obj, cols["99_Cameras_Lights"])

    # 8. Safe Grid Snapping (Blender 3.6 - 4.3+ compatible)
    ts = scene.tool_settings
    ts.use_snap = True
    try:
        ts.snap_elements = {"GRID"}
    except TypeError:
        ts.snap_elements = {"INCREMENT"}
        if hasattr(ts, "use_snap_grid_absolute"):
            ts.use_snap_grid_absolute = True

    # 9. Render & Color Management Defaults (16:9 HD, AgX if supported)
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    print(
        "[青青草原综合方案 v2.0] 初始化完成！已创建 8 个集合、28 个材质球、"
        "180x120 无穿模沙盘与 S 型青青河、13 处地标占位框及 3 台预设正交相机。"
    )


if __name__ == "__main__":
    main()
