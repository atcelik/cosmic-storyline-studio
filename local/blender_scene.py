"""Blender 3D space shot: one textured planet or moon (optional rings and atmosphere) on a star sky,
lit by the Sun, with a moving camera. Renders PNG frames (resumable); local/blender_run.py turns them into mp4.

Runs inside Blender (4.2 LTS ... 5.x):
    blender -b -P local/blender_scene.py -- scene.json out_frames/ [--frames a:b] [--preview]
or with the `bpy` Python module (pip install bpy, Python 3.11):
    python local/blender_scene.py scene.json out_frames/

scene.json (written by local/scenes.py):
{"duration": 8.0, "fps": 30, "width": 1920, "height": 1080,
 "engine": "EEVEE" | "CYCLES", "samples": 64,
 "body": {"texture": "/abs/saturn.jpg", "radius": 1.0, "tilt_deg": 26.7, "spin_deg": 10,
          "rings": {"texture": "/abs/ring.png", "inner": 1.24, "outer": 2.27} | null,
          "atmosphere": [0.4, 0.6, 1.0] | null, "emission": 0.0},
 "stars": "/abs/stars.png", "sun": [-0.6, 0.25, 0.75], "sun_strength": 4.0,
 "camera": {"pos": [[x,y,z], ...], "target": [[x,y,z], ...], "lens": 35}}
Camera keyframes are spread evenly over the clip and joined with a Catmull-Rom spline at constant speed,
so the camera is still moving at the cut (documentary look, no ease-in/ease-out)."""
import json, math, sys
from pathlib import Path

import bpy


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    spec, out = Path(a[0]), Path(a[1])
    frames, preview = None, "--preview" in a
    if "--frames" in a:
        x, y = a[a.index("--frames") + 1].split(":")
        frames = (int(x), int(y))
    return spec, out, frames, preview


def catmull(points, u):
    """Point on a Catmull-Rom spline through `points` at u in 0..1."""
    n = len(points)
    if n == 1:
        return points[0]
    f = u * (n - 1)
    i = min(int(f), n - 2)
    t = f - i
    p0, p1, p2, p3 = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, n - 1)]
    return [0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t
                   + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in range(3)]


def arc_table(points, n=400):
    """Map normalised arc length -> spline parameter, so the camera moves at constant speed."""
    pts = [catmull(points, i / n) for i in range(n + 1)]
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    tot = acc[-1] or 1.0
    return [x / tot for x in acc]


def u_at(table, s):
    n = len(table) - 1
    for i in range(n):
        if table[i + 1] >= s:
            seg = table[i + 1] - table[i] or 1.0
            return (i + (s - table[i]) / seg) / n
    return 1.0


def yup(v):
    """Scene specs use Y-up (x right, y up, z towards the viewer); Blender is Z-up."""
    return [float(v[0]), -float(v[2]), float(v[1])]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_engine(scene, spec):
    want = spec.get("engine", "EEVEE").upper()
    if want == "CYCLES":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = int(spec.get("samples", 64))
        scene.cycles.use_denoising = True
        try:  # Apple GPU through Metal; falls back to CPU silently
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "METAL"
            prefs.get_devices()
            for d in prefs.devices:
                d.use = True
            scene.cycles.device = "GPU"
        except Exception:
            scene.cycles.device = "CPU"
        return "CYCLES"
    for name in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):   # 4.2-4.5 use _NEXT, 5.x uses BLENDER_EEVEE
        try:
            scene.render.engine = name
            break
        except TypeError:
            continue
    try:
        scene.eevee.taa_render_samples = int(spec.get("samples", 64))
    except Exception:
        pass
    return scene.render.engine


def image_node(nodes, path, non_color=False):
    n = nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        n.image.colorspace_settings.name = "Non-Color"
    n.interpolation = "Cubic"
    return n


def world(scene, stars, strength=1.0):
    w = bpy.data.worlds.new("Space")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    if stars and Path(stars).exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(stars), check_existing=True)
        env.interpolation = "Cubic"
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0, 0, 0, 1)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def planet(body):
    R = float(body.get("radius", 1.0))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=R)
    ob = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new("Surface")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.05
            break
    if body.get("texture") and Path(body["texture"]).exists():
        tex = image_node(nt.nodes, body["texture"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if body.get("emission"):     # the Sun or a lava world glows by itself
            for key in ("Emission Color", "Emission"):
                if key in bsdf.inputs:
                    nt.links.new(tex.outputs["Color"], bsdf.inputs[key]); break
            bsdf.inputs["Emission Strength"].default_value = float(body["emission"])
    ob.data.materials.append(m)
    ob.rotation_euler = (math.radians(body.get("tilt_deg", 0.0)), 0.0, 0.0)
    return ob, R


def atmosphere(R, color):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=R * 1.025)
    ob = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new("Atmosphere")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.2
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = 2.5
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    nt.links.new(pw.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try:
            setattr(m, attr, val); break
        except Exception:
            pass
    ob.data.materials.append(m)
    try:
        ob.visible_shadow = False
    except Exception:
        pass
    return ob


def rings(R, spec, tilt):
    import bmesh
    inner, outer = R * spec["inner"], R * spec["outer"]
    me = bpy.data.meshes.new("Rings")
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    n = 256
    vi = [bm.verts.new((inner * math.cos(2 * math.pi * k / n), inner * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]
    vo = [bm.verts.new((outer * math.cos(2 * math.pi * k / n), outer * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]
    for k in range(n):
        f = bm.faces.new((vi[k], vo[k], vo[(k + 1) % n], vi[(k + 1) % n]))
        for loop in f.loops:   # u runs from the inner edge (0) to the outer edge (1) of the ring strip texture
            loop[uv].uv = (0.0 if loop.vert in vi else 1.0, 0.5)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Rings", me)
    bpy.context.collection.objects.link(ob)
    m = bpy.data.materials.new("Rings")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    if spec.get("texture") and Path(spec["texture"]).exists():
        tex = image_node(nt.nodes, spec["texture"])
        tex.extension = "EXTEND"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.8, 0.72, 0.6, 1)
        bsdf.inputs["Alpha"].default_value = 0.7
    for attr, val in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED")):
        try:
            setattr(m, attr, val); break
        except Exception:
            pass
    try:
        m.use_backface_culling = False
    except Exception:
        pass
    me.materials.append(m)
    ob.rotation_euler = (math.radians(tilt), 0.0, 0.0)
    return ob


def sun(direction, strength):
    d = yup(direction)
    n = math.sqrt(sum(x * x for x in d)) or 1.0
    d = [x / n for x in d]
    data = bpy.data.lights.new("Sun", "SUN")
    data.energy = strength
    data.angle = math.radians(0.53)
    ob = bpy.data.objects.new("Sun", data)
    bpy.context.collection.objects.link(ob)
    # a sun lamp shines along its local -Z: point -Z away from the Sun direction
    from mathutils import Vector
    ob.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
    return ob


def camera(scene, cam_spec, n_frames, start_frame):
    from mathutils import Vector
    data = bpy.data.cameras.new("Cam")
    data.lens = float(cam_spec.get("lens", 35))
    data.clip_start, data.clip_end = 0.001, 10000
    ob = bpy.data.objects.new("Cam", data)
    bpy.context.collection.objects.link(ob)
    scene.camera = ob
    pos = [yup(p) for p in cam_spec["pos"]]
    tgt = [yup(p) for p in cam_spec.get("target", [[0, 0, 0]])]
    tp, tt = arc_table(pos), arc_table(tgt)
    for f in range(n_frames):
        s = f / max(n_frames - 1, 1)
        p = Vector(catmull(pos, u_at(tp, s)))
        t = Vector(catmull(tgt, u_at(tt, s)))
        ob.location = p
        ob.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
        ob.keyframe_insert("location", frame=start_frame + f)
        ob.keyframe_insert("rotation_euler", frame=start_frame + f)
    return ob


def linear_keys(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    curves = getattr(ad.action, "fcurves", None)
    if curves is None:   # Blender 5 layered actions
        curves = [c for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
    for c in curves:
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"


def main():
    spec_p, out, frames, preview = args()
    spec = json.loads(spec_p.read_text())
    out.mkdir(parents=True, exist_ok=True)
    reset()
    scene = bpy.context.scene
    fps = int(spec.get("fps", 30))
    n = max(1, int(round(float(spec["duration"]) * fps)))
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = 1, n
    scene.render.resolution_x = int(spec.get("width", 1920))
    scene.render.resolution_y = int(spec.get("height", 1080))
    scene.render.resolution_percentage = 50 if preview else 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    engine = set_engine(scene, spec)
    try:
        scene.view_settings.view_transform = spec.get("view_transform", "AgX")
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = float(spec.get("exposure", 0.0))

    world(scene, spec.get("stars"), float(spec.get("stars_strength", 1.0)))
    body = spec["body"]
    ob, R = planet(body)
    extra = []
    if body.get("atmosphere"):
        extra.append(atmosphere(R, body["atmosphere"]))
    if body.get("rings"):
        rings(R, body["rings"], body.get("tilt_deg", 0.0))
    spin = float(body.get("spin_deg", 0.0))
    base = ob.rotation_euler.copy()
    for o in [ob] + extra:
        o.rotation_euler = base
        o.keyframe_insert("rotation_euler", frame=1)
        o.rotation_euler = (base[0], base[1], base[2] + math.radians(spin))
        o.keyframe_insert("rotation_euler", frame=n)
        linear_keys(o)
    sun(spec.get("sun", [-0.6, 0.25, 0.75]), float(spec.get("sun_strength", 4.0)))
    camera(scene, spec["camera"], n, 1)

    a, b = frames or (0, n)
    todo = [f for f in range(a, min(b, n)) if not (out / f"frame_{f:05d}.png").exists()]
    if preview:
        todo = [n // 2]
    print(f"blender_scene: {engine}, {n} frames, rendering {len(todo)} -> {out}", flush=True)
    for f in todo:
        scene.frame_set(f + 1)
        scene.render.filepath = str(out / f"frame_{f:05d}.png")
        bpy.ops.render.render(write_still=True)
    print("blender_scene: done", flush=True)


if __name__ == "__main__":
    main()
