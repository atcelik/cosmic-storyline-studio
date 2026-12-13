"""3D shots filmed in Gaia Sky (free, MPL-2.0, Apple Silicon build): real planets and moons, the real Gaia star sky,
real Sun lighting, driven entirely from Python.

How a shot is made:
  1. connect to Gaia Sky's scripting gateway (Py4J). If Gaia Sky is not running, start it and wait until it answers;
  2. stop the clock, hide labels/orbits/grids, set the field of view;
  3. park a "camera runnable": Gaia Sky calls it once per frame, before drawing; it puts the camera at the next point
     of the shot's path (same presets as the Blender shots, in planet radii, turned so the planned sun side faces the
     real Sun). Frame output (advanced mode, no UI, at the video size) saves exactly the frames drawn while it runs;
  4. the saved frames are joined into an mp4.
Anything that goes wrong raises GaiaSkyError, and studio.py films the shot with Blender instead.
API: Gaia Sky scripting APIv2 (apiv2.camera / scene / output / base / time), Gaia Sky 3.6.x-4.x."""
import math, os, shutil, socket, subprocess, threading, time
from pathlib import Path

from camera_path import frames as path_frames

# body -> Gaia Sky object name. Bodies not listed (e.g. "exoplanet") are filmed by Blender; a body that the installed
# datasets do not contain is detected at run time (radius < 0) and also goes to Blender.
NAMES = {
    "sun": "Sun", "mercury": "Mercury", "venus": "Venus", "earth": "Earth", "moon": "Moon", "mars": "Mars",
    "jupiter": "Jupiter", "io": "Io", "europa": "Europa", "saturn": "Saturn", "enceladus": "Enceladus",
    "titan": "Titan", "uranus": "Uranus", "neptune": "Neptune", "pluto": "Pluto",
}
MAC_APPS = ["/Applications/Gaia Sky.app", str(Path.home() / "Applications" / "Gaia Sky.app")]
HIDE = ["element.labels", "element.orbits", "element.equatorial", "element.ecliptic", "element.galactic",
        "element.recursivegrid", "element.constellations", "element.boundaries", "element.ruler", "element.titles",
        "element.meshes", "element.velocityvectors", "element.clusters", "element.others", "element.locations",
        "element.countries", "element.keyframes"]
CREDIT = "Rendered in Gaia Sky (gaiasky.space, MPL-2.0); star positions from ESA Gaia data"
PORT = 25333


class GaiaSkyError(RuntimeError):
    pass


class MissingBody(GaiaSkyError):
    """Gaia Sky works but does not have this body loaded: only this clip goes elsewhere."""


def supported(body):
    return body in NAMES


SEARCH_DIRS = ["/Applications", str(Path.home() / "Applications"), "/Volumes/*"]   # /Volumes: run from the open dmg


def _find_bundle():
    """Any .app whose name contains 'gaia' (any case) in the usual places, then Spotlight."""
    import glob
    for d in SEARCH_DIRS:
        for base in sorted(glob.glob(d)):
            try:
                names = sorted(os.listdir(base))
            except OSError:
                continue
            for n in names:
                if n.lower().endswith(".app") and "gaia" in n.lower():
                    return str(Path(base) / n)
    if shutil.which("mdfind"):
        try:
            r = subprocess.run(["mdfind", "kMDItemContentType == 'com.apple.application-bundle' && kMDItemFSName == '*aia*'c"],
                               capture_output=True, text=True, timeout=10)
            for line in r.stdout.splitlines():
                if "gaia" in Path(line).name.lower() and line.endswith(".app"):
                    return line
        except Exception:
            pass
    return None


def find_app(cfg=None):
    """Where Gaia Sky is, or 'running' when it already answers on its scripting port. None = not found."""
    cfg = cfg or {}
    if cfg.get("launch"):
        return "custom"
    if cfg.get("app") and Path(cfg["app"]).expanduser().exists():
        return str(Path(cfg["app"]).expanduser())
    if _running():
        return "running"
    for a in MAC_APPS:
        if Path(a).exists():
            return a
    for c in ("gaiasky", "/opt/homebrew/bin/gaiasky", "/usr/local/bin/gaiasky"):
        p = shutil.which(c) or (c if Path(c).exists() else None)
        if p:
            return p
    return _find_bundle()


def _running():
    """Gaia Sky's process is up. Checked by process list, never by connecting: on the Mac (4.0.1) a bare connection to
    its scripting port seems to make Gaia Sky reset the objects it had handed out (Target Object ID does not exist)."""
    try:
        r = subprocess.run(["pgrep", "-fil", "gaiasky|gaia sky"], capture_output=True, text=True, timeout=5)
        return any("pgrep" not in l and "python" not in l.lower() for l in r.stdout.splitlines())
    except Exception:
        return False


def _port_open(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def launch_command(app, cfg):
    if cfg.get("launch"):
        return [str(x) for x in cfg["launch"]]
    flags = [str(x) for x in cfg.get("flags", ["--skip-welcome"])]   # base data must already be downloaded
    if app.endswith(".app"):
        return ["open", "-a", app, "--args"] + flags
    return [app] + flags


class Session:
    """Py4J connection to Gaia Sky (started here if it is not running).

    Mac runs 2026-12-13 (Gaia Sky 4.0.1): calls failed with 'Target Object ID does not exist' although the same calls
    work in a plain script. So every call goes through do(step, fn): API objects are fetched fresh, and when Gaia Sky
    has forgotten an object or dropped the connection, the session reconnects once and repeats that step. A step that
    still fails is named in the error. Nothing here opens a bare socket to the scripting port."""

    def __init__(self, cfg, log=print):
        try:
            import py4j  # noqa: F401
        except ImportError as e:
            raise GaiaSkyError("py4j is not installed (pip install py4j)") from e
        self.cfg, self.log, self.gw = cfg, log, None
        self.port = int(cfg.get("port", PORT))
        t0, launched = time.time(), False
        while True:
            try:
                self._connect()
                self.version = str(self.api.base.get_version_number())
                break
            except Exception as e:  # not running yet, or still loading
                self.close()
                if not launched and not _running():
                    app = find_app(cfg)
                    if not app or app == "running":
                        raise GaiaSkyError("Gaia Sky is not running and was not found "
                                           "(open it, or set gaiasky.app in studio.json)")
                    log("  gaiasky: Gaia Sky başlatılıyor (ilk açılış bir-iki dakika sürebilir)")
                    subprocess.Popen(launch_command(app, cfg), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    launched = True
                if time.time() - t0 > float(cfg.get("start_timeout", 240)):
                    raise GaiaSkyError(f"Gaia Sky does not answer scripting calls ({type(e).__name__}); is it on its "
                                       "welcome screen? Start it once by hand and download the base data")
                time.sleep(2)

    def _connect(self):
        from py4j.clientserver import ClientServer, JavaParameters, PythonParameters
        self.gw = ClientServer(
            java_parameters=JavaParameters(port=self.port, auto_convert=True, auto_field=True,
                                           enable_memory_management=False),
            python_parameters=PythonParameters(port=int(self.cfg.get("python_port", self.port + 1)),
                                               daemonize=True, daemonize_connections=True))   # never block exit

    def reconnect(self):
        self.close()
        time.sleep(float(self.cfg.get("reconnect_wait", 2.0)))
        self._connect()
        self.version = str(self.api.base.get_version_number())

    def do(self, step, fn):
        """fn(api) for one named step; on a lost object or connection: reconnect once and repeat it."""
        if self.cfg.get("debug") or os.environ.get("GAIASKY_DEBUG"):
            self.log(f"  gaiasky adım: {step}")
        try:
            return fn(self.api)
        except Exception as e:
            msg = str(e)
            lost = "Target Object ID does not exist" in msg or type(e).__name__ in ("Py4JNetworkError", "ConnectionRefusedError",
                                                                                     "ConnectionResetError", "BrokenPipeError")
            if not lost:
                raise GaiaSkyError(f"step '{step}': {msg.splitlines()[0] if msg else type(e).__name__}") from e
            self.log(f"  gaiasky: '{step}' adımında bağlantı nesnesi kayboldu, yeniden bağlanılıyor")
            try:
                self.reconnect()
                return fn(self.api)
            except Exception as e2:
                m2 = str(e2).splitlines()[0] if str(e2) else type(e2).__name__
                raise GaiaSkyError(f"step '{step}' failed again after reconnecting: {m2}") from e2

    # fresh API objects on every use (see the class note)
    @property
    def api(self):
        return self.gw.entry_point.apiv2

    @property
    def camera(self):
        return self.api.camera

    @property
    def scene(self):
        return self.api.scene

    @property
    def output(self):
        return self.api.output

    @property
    def base(self):
        return self.api.base

    @property
    def time(self):
        return self.api.time

    def arr(self, xs):
        a = self.gw.new_array(self.gw.jvm.double, len(xs))
        for i, x in enumerate(xs):
            a[i] = float(x)
        return a

    def close(self):
        """Close only our side. Never gw.shutdown(): that tells Gaia Sky's own scripting server to shut down, after
        which Gaia Sky starts a new one that no longer knows the objects handed out before."""
        if self.gw is None:
            return
        gw = self.gw

        def _close():
            for fn in (gw.shutdown_callback_server, lambda: gw.close(keep_callback_server=True)):
                try:
                    fn()
                except Exception:
                    pass
        th = threading.Thread(target=_close, daemon=True)   # py4j's close can block on a socket: never wait long
        th.start()
        th.join(3.0)
        self.gw = None


class _Shot:
    """Called by Gaia Sky once per frame (camera stage). The first pose is shown twice and the last pose once more
    after the shot, so the saved sequence holds every pose whether Gaia Sky starts saving on the frame that switches
    frame output on or on the next one (trim() takes the exact n frames back out)."""

    class Java:
        implements = ["java.lang.Runnable"]

    def __init__(self, s, poses):
        self.s, self.poses = s, [poses[0]] + list(poses) + [poses[-1]]
        self.i, self.done, self.error = 0, threading.Event(), None

    def run(self):
        try:
            if self.i < len(self.poses):
                p, d, u = (self.s.arr(x) for x in self.poses[self.i])   # fresh Java arrays each frame
                cam = self.s.camera
                cam.set_position(p, "km", True)
                cam.set_direction(d, True)
                cam.set_up(u, True)
                if self.i == 0:
                    self.s.output.frame_output(True)
                self.i += 1
            elif not self.done.is_set():
                self.s.output.frame_output(False)
                self.done.set()
        except Exception as e:  # never let an exception escape into Gaia Sky's main loop
            self.error = e
            self.done.set()


def trim(files, n):
    """Saved frames -> the n frames of the shot (see _Shot)."""
    if len(files) >= n + 2:
        return files[1:n + 1]
    if len(files) == n + 1:
        return files[:n]
    raise GaiaSkyError(f"only {len(files)}/{n} frames were saved")


def _norm(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


SUN_ANGLE_DEG = 35.0   # Gaia Sky: the real Sun this far to the side of the camera's average direction


# Markers drawn into the picture (Mac run 2026-12-13: a blue X on the focused body, a yellow triangle at the edge).
# Called only when this Gaia Sky version has the method; switched back on after the shot.
OVERLAY_SETTERS = [("ui", "set_crosshair_visibility"), ("ui", "set_focus_crosshair_visibility"),
                   ("ui", "set_closest_crosshair_visibility"), ("ui", "set_home_crosshair_visibility"),
                   ("ui", "set_minimap_visibility"), ("graphics", "set_crosshair_visibility"),
                   ("camera", "set_crosshair_visibility")]


def _methods(s, module):
    try:
        return set(str(m.getName()) for m in s.do("list " + module, lambda a: getattr(a, module).getClass().getMethods()))
    except Exception:
        return set()


def hide_overlays(s):
    done = []
    names = {m: _methods(s, m) for m in {m for m, _ in OVERLAY_SETTERS}}
    if s.cfg.get("debug") or os.environ.get("GAIASKY_DEBUG"):
        s.log("  gaiasky ui metotları: " + ", ".join(sorted(n for n in names.get("ui", ()) if "cross" in n or "visib" in n)))
    for mod, meth in OVERLAY_SETTERS:
        if meth in names.get(mod, ()):
            try:
                s.do(f"hide {mod}.{meth}", lambda a: getattr(getattr(a, mod), meth)(False))
                done.append((mod, meth))
            except GaiaSkyError:
                pass
    return done


def restore_overlays(s, done):
    for mod, meth in done:
        try:
            s.do(f"show {mod}.{meth}", lambda a: getattr(getattr(a, mod), meth)(True))
        except GaiaSkyError:
            pass


def lit_sun(spec, angle_deg=SUN_ANGLE_DEG):
    """Where the Sun should be in the shot's own frame for Gaia Sky. Blender's side light (spec["sun"], up to 110
    degrees from the camera) works there because Blender adds soft fill light; space has none, so in Gaia Sky
    (Mac run 2026-12-13) Enceladus came out as a black disc. Here the Sun sits angle_deg to the side of where
    the camera looks from on average: most of the disc is lit, with a thin shadow line for shape."""
    pos = spec["camera"]["pos"]
    mx = sum(p[0] for p in pos) / len(pos)
    mz = sum(p[2] for p in pos) / len(pos)
    a = math.atan2(mx, mz) + math.radians(angle_deg)
    return [math.sin(a), 0.2, math.cos(a)]


def turn(spec, center, sun_pos, angle_deg=SUN_ANGLE_DEG):
    """cos, sin of the turn about 'up' that puts the shot's lit side (lit_sun) toward the real Sun."""
    sv = [sun_pos[k] - center[k] for k in range(3)]
    scene_sun = lit_sun(spec, angle_deg)
    rot = math.atan2(sv[0], sv[2]) - math.atan2(scene_sun[0], scene_sun[2])
    return math.cos(rot), math.sin(rot)


def poses_km(spec, center, radius_km, sun_pos, angle_deg=SUN_ANGLE_DEG):
    """Camera (position, direction, up) per frame in Gaia Sky's internal frame, km. Y is taken as 'up'."""
    n = max(2, int(round(spec["duration"] * spec["fps"])))
    c, s = turn(spec, center, sun_pos, angle_deg)

    def place(v):
        x, y, z = v
        return [center[0] + (x * c + z * s) * radius_km, center[1] + y * radius_km, center[2] + (-x * s + z * c) * radius_km]

    out = []
    for p, t in path_frames(spec["camera"], n):
        P, T = place(p), place(t)
        d = _norm([T[k] - P[k] for k in range(3)])
        up = [0.0, 1.0, 0.0]
        dot = sum(up[k] * d[k] for k in range(3))
        u = _norm([up[k] - dot * d[k] for k in range(3)])
        out.append((P, d, u))
    return out


def render(spec, body, out_mp4, cfg=None, log=print, session=None):
    """Film the shot in Gaia Sky and write out_mp4 (cfg = studio.json["gaiasky"])."""
    cfg = cfg or {}
    if not supported(body):
        raise GaiaSkyError(f"Gaia Sky has no '{body}'")
    out_mp4 = Path(out_mp4)
    work = out_mp4.parent / f"_{out_mp4.stem}_gaiasky"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    own = session is None
    s = session or Session(cfg, log)
    name = NAMES[body]
    W, H, fps = int(spec["width"]), int(spec["height"]), int(spec["fps"])
    try:
        r = float(s.do("radius", lambda a: a.scene.get_object_radius(name)))
        if r <= 0:
            raise MissingBody(f"'{name}' is not in Gaia Sky's loaded data")
        s.do("stop clock", lambda a: a.time.stop_clock())
        center = list(s.do("body position", lambda a: a.scene.get_object_position(name, "km")))
        sunp = s.do("sun position", lambda a: a.scene.get_object_position("Sun", "km"))
        sunp = list(sunp) if sunp is not None else [0.0, 0.0, 0.0]
        poses = poses_km(spec, center, r, sunp, float(cfg.get("sun_angle_deg", SUN_ANGLE_DEG)))
        shown = {}
        for k in HIDE:
            try:
                shown[k] = bool(s.do("visibility", lambda a: a.scene.get_component_type_visibility(k)))
                s.do("hide " + k, lambda a: a.scene.set_component_type_visibility(k, False))
            except GaiaSkyError:
                pass                                    # a key this version does not know
        overlays = hide_overlays(s)
        lens = float(spec["camera"].get("lens", 35))
        tl = 18.0 / lens                          # lens on the long side (as Blender), so 9:16 keeps the framing
        vfov = math.degrees(2 * math.atan(tl if H >= W else tl * H / W))
        s.do("free camera", lambda a: a.camera.free_mode())
        s.do("field of view", lambda a: a.camera.set_fov(float(vfov)))
        p0, d0, u0 = poses[0]

        def first_pose(a):
            a.camera.set_position(s.arr(p0), "km", True)
            a.camera.set_direction(s.arr(d0), True)
            a.camera.set_up(s.arr(u0), True)
        s.do("first camera pose", first_pose)
        time.sleep(float(cfg.get("warmup", 3.0)))     # textures stream in (a plain wait: no Gaia Sky call needed)
        prefix = "cs" + out_mp4.stem.replace("_", "")
        s.do("frame output setup", lambda a: a.output.configure_frame_output(W, H, fps, str(work.resolve()), prefix))
        try:
            s.do("frame numbering", lambda a: a.output.reset_frame_output_sequence_number())
        except GaiaSkyError:
            pass
        log(f"  gaiasky: {out_mp4.name} ({len(poses)} kare) Gaia Sky'da çekiliyor")
        shot = _Shot(s, poses)
        s.do("start shot", lambda a: a.base.park_camera_runnable("cosmic_storyline_shot", shot))
        limit = float(cfg.get("seconds_per_frame", 2.0)) * (len(poses) + 2) + 60
        finished = shot.done.wait(limit)
        for step, fn in (("stop shot", lambda a: a.base.remove_runnable("cosmic_storyline_shot")),
                         ("frame output off", lambda a: a.output.frame_output(False))):
            try:
                s.do(step, fn)
            except GaiaSkyError:
                pass
        for k, v in shown.items():
            try:
                s.do("show " + k, lambda a: a.scene.set_component_type_visibility(k, v))
            except GaiaSkyError:
                pass
        restore_overlays(s, overlays)
        if shot.error:
            raise GaiaSkyError(f"camera update failed: {shot.error}")
        if not finished:
            raise GaiaSkyError(f"Gaia Sky stopped after {shot.i}/{len(shot.poses)} frames")
        files = sorted((str(f) for f in work.rglob(f"{prefix}*") if f.suffix.lower() in (".png", ".jpg", ".jpeg")),
                       key=lambda f: Path(f).name)
        files = trim(files, len(poses))
        frames = work / "frames"
        frames.mkdir()
        ext = Path(files[0]).suffix
        for i, f in enumerate(files):
            os.replace(f, frames / f"frame_{i:05d}{ext}")
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", str(frames / f"frame_%05d{ext}"),
                        "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-movflags", "+faststart", str(out_mp4)], check=True)
        shutil.rmtree(work)
        log(f"  gaiasky: {out_mp4.name} hazır")
        return out_mp4
    except GaiaSkyError:
        raise
    except Exception as e:
        raise GaiaSkyError(f"{type(e).__name__}: {e}") from e
    finally:
        if own:
            s.close()
