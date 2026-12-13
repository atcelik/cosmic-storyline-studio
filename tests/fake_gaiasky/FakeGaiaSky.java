// A stand-in for Gaia Sky's scripting gateway, used only by tests/test_local.py.
// It offers the APIv2 calls local/gaiasky_shot.py makes (same names and Java types), runs a render loop
// (parked camera runnables, then "draw", then save the frame if frame output is on) and logs every saved frame's
// camera position, so the test can check that each saved frame shows the right pose.
// Args: <port> <log file> [lag|wipe]   lag = frame output starts one frame after it is switched on;
// wipe = once, forget every object handed to Python so far; drop = the first frame output setup fails the way calls failed on the Mac.
import java.awt.image.BufferedImage;
import java.io.File;
import java.io.FileWriter;
import java.util.LinkedHashMap;
import java.util.Map;
import javax.imageio.ImageIO;
import py4j.ClientServer;

public class FakeGaiaSky {
    static double[] pos = {0, 0, 0}, dir = {0, 0, -1}, up = {0, 1, 0};
    static final Map<String, Runnable> runnables = new LinkedHashMap<>();
    static volatile boolean output = false, pending = false;
    static int w = 64, h = 36, seq = 0;
    static String path = ".", prefix = "frame";
    static boolean lag = false, wipe = false, wiped = false, drop = false, dropped = false;
    static ClientServer cs;
    static FileWriter log;

    public static class Base {
        public String get_version_number() { return "4.0.1-fake"; }
        public void sleep(double s) {
            try { Thread.sleep((long) (s * 100)); } catch (InterruptedException e) { } }
        public void park_camera_runnable(String id, Runnable r) { synchronized (runnables) { runnables.put(id, r); } }
        public void remove_runnable(String id) { synchronized (runnables) { runnables.remove(id); } }
    }

    public static class Scene {
        public double get_object_radius(String name) {
            return name.equals("Saturn") ? 58232.0 : name.equals("Enceladus") ? 252.1 : -1.0;
        }
        public double[] get_object_position(String name, String units) {
            if (name.equals("Sun")) return new double[] {0, 0, 0};
            return new double[] {1.0e9, 2.0e7, 9.0e8};
        }
        public boolean get_component_type_visibility(String key) {
            if (key.equals("element.boundaries")) throw new IllegalArgumentException("unknown key");
            return true;
        }
        public void set_component_type_visibility(String key, boolean v) { }
    }

    public static class Time { public void stop_clock() { } }

    static volatile boolean crosshair = true;

    public static class Ui {
        public void set_crosshair_visibility(boolean v) { crosshair = v; }
    }

    public static class Camera {
        public void free_mode() { }
        public void set_fov(float deg) { if (deg < 1 || deg > 170) throw new IllegalArgumentException("fov"); }
        public void set_position(double[] p, String units, boolean immediate) {
            if (!units.equals("km")) throw new IllegalArgumentException("units");
            pos = p.clone();
        }
        public void set_direction(double[] d, boolean immediate) { dir = d.clone(); }
        public void set_up(double[] u, boolean immediate) {
            up = u.clone();
            if (wipe && !wiped) {   // what the Mac run showed: objects handed out earlier stop existing
                wiped = true;
                cs.getJavaServer().getGateway().getBindings().keySet().removeIf(k -> !k.equals("t"));
            }
        }
    }

    public static class Output {
        public void configure_frame_output(int width, int height, int fps, String p, String pre) {
            if (drop && !dropped) { dropped = true; throw new RuntimeException("Target Object ID does not exist for this gateway :o74"); }
            w = width; h = height; path = p; prefix = pre;
        }
        public void configure_frame_output(int width, int height, double fps, String p, String pre) {
            configure_frame_output(width, height, (int) fps, p, pre);
        }
        public void reset_frame_output_sequence_number() { seq = 0; }
        public void frame_output(boolean on) {
            if (on && lag) pending = true; else { output = on; pending = false; }
        }
    }

    public static class ApiV2 {
        public Base base = new Base();
        public Scene scene = new Scene();
        public Time time = new Time();
        public Camera camera = new Camera();
        public Output output = new Output();
        public Ui ui = new Ui();
    }

    public static class Entry { public ApiV2 apiv2 = new ApiV2(); }

    public static void main(String[] a) throws Exception {
        int port = Integer.parseInt(a[0]);
        log = new FileWriter(a[1]);
        lag = a.length > 2 && a[2].equals("lag");
        wipe = a.length > 2 && a[2].equals("wipe");
        drop = a.length > 2 && a[2].equals("drop");
        cs = new ClientServer.ClientServerBuilder(new Entry()).javaPort(port).pythonPort(port + 1).build();
        cs.startServer(true);
        while (true) {
            Runnable[] rs;
            synchronized (runnables) { rs = runnables.values().toArray(new Runnable[0]); }
            for (Runnable r : rs) r.run();                      // camera stage
            if (output) {                                       // draw + save
                BufferedImage img = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
                String name = String.format("%s_%05d.png", prefix, ++seq);
                ImageIO.write(img, "png", new File(path, name));
                log.write(name + " " + pos[0] + " " + pos[1] + " " + pos[2] + " crosshair=" + crosshair + "\n");
                log.flush();
            }
            if (pending) { output = true; pending = false; }
            Thread.sleep(2);
        }
    }
}
