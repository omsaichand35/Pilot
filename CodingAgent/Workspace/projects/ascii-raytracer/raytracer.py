import sys
import math
import random

ASCII_RAMP = " .,-~:;=!*#$@"

class Vec3:
    __slots__ = ('x', 'y', 'z')
    
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)
    
    def __add__(self, other):
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)
    
    def __sub__(self, other):
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)
    
    def __mul__(self, other):
        if isinstance(other, Vec3):
            return Vec3(self.x * other.x, self.y * other.y, self.z * other.z)
        return Vec3(self.x * other, self.y * other, self.z * other)
    
    def __rmul__(self, other):
        return self * other
    
    def __truediv__(self, scalar):
        return Vec3(self.x / scalar, self.y / scalar, self.z / scalar)
    
    def __neg__(self):
        return Vec3(-self.x, -self.y, -self.z)
    
    def dot(self, other):
        return self.x * other.x + self.y * other.y + self.z * other.z
    
    def cross(self, other):
        return Vec3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )
    
    def length_squared(self):
        return self.dot(self)
    
    def length(self):
        return math.sqrt(self.length_squared())
    
    def normalize(self):
        l = self.length()
        if l > 0:
            return self / l
        return Vec3(0, 0, 0)
    
    def reflect(self, normal):
        return self - normal * 2 * self.dot(normal)
    
    def clamp(self, min_val=0.0, max_val=1.0):
        return Vec3(
            max(min_val, min(max_val, self.x)),
            max(min_val, min(max_val, self.y)),
            max(min_val, min(max_val, self.z))
        )
    
    def to_tuple(self):
        return (int(self.x * 255), int(self.y * 255), int(self.z * 255))
    
    def __repr__(self):
        return f"Vec3({self.x:.3f}, {self.y:.3f}, {self.z:.3f})"


class Ray:
    __slots__ = ('origin', 'direction')
    
    def __init__(self, origin, direction):
        self.origin = origin
        self.direction = direction.normalize()
    
    def at(self, t):
        return self.origin + self.direction * t


class Material:
    __slots__ = ('color', 'ambient', 'diffuse', 'specular', 'shininess')
    
    def __init__(self, color, ambient=0.1, diffuse=0.9, specular=0.0, shininess=0):
        self.color = color
        self.ambient = ambient
        self.diffuse = diffuse
        self.specular = specular
        self.shininess = shininess


class Sphere:
    __slots__ = ('center', 'radius', 'material')
    
    def __init__(self, center, radius, material):
        self.center = center
        self.radius = float(radius)
        self.material = material
    
    def intersect(self, ray):
        oc = ray.origin - self.center
        a = ray.direction.dot(ray.direction)
        b = 2.0 * oc.dot(ray.direction)
        c = oc.dot(oc) - self.radius * self.radius
        discriminant = b * b - 4 * a * c
        
        if discriminant < 0:
            return None
        
        sqrt_d = math.sqrt(discriminant)
        t1 = (-b - sqrt_d) / (2 * a)
        t2 = (-b + sqrt_d) / (2 * a)
        
        if t1 > 1e-4:
            return t1
        if t2 > 1e-4:
            return t2
        return None
    
    def normal_at(self, point):
        return (point - self.center).normalize()


class Plane:
    __slots__ = ('point', 'normal', 'material')
    
    def __init__(self, point, normal, material):
        self.point = point
        self.normal = normal.normalize()
        self.material = material
    
    def intersect(self, ray):
        denom = ray.direction.dot(self.normal)
        if abs(denom) < 1e-6:
            return None
        
        t = (self.point - ray.origin).dot(self.normal) / denom
        if t > 1e-4:
            return t
        return None
    
    def normal_at(self, point):
        return self.normal


class Light:
    __slots__ = ('position', 'intensity', 'color')
    
    def __init__(self, position, intensity=1.0, color=None):
        self.position = position
        self.intensity = intensity
        self.color = color if color else Vec3(1, 1, 1)


class Scene:
    def __init__(self):
        self.objects = []
        self.lights = []
        self.background = Vec3(0, 0, 0)
    
    def add_object(self, obj):
        self.objects.append(obj)
    
    def add_light(self, light):
        self.lights.append(light)
    
    def intersect(self, ray):
        closest_t = float('inf')
        closest_obj = None
        
        for obj in self.objects:
            t = obj.intersect(ray)
            if t and t < closest_t:
                closest_t = t
                closest_obj = obj
        
        return closest_obj, closest_t
    
    def is_shadowed(self, point, light):
        light_dir = (light.position - point).normalize()
        shadow_ray = Ray(point + light_dir * 1e-4, light_dir)
        light_dist = (light.position - point).length()
        
        for obj in self.objects:
            t = obj.intersect(shadow_ray)
            if t and t < light_dist:
                return True
        return False


def create_scene():
    scene = Scene()
    
    red_mat = Material(Vec3(0.8, 0.1, 0.1), ambient=0.1, diffuse=0.8, specular=0.5, shininess=30)
    blue_mat = Material(Vec3(0.1, 0.3, 0.8), ambient=0.1, diffuse=0.8, specular=0.5, shininess=30)
    green_mat = Material(Vec3(0.1, 0.6, 0.2), ambient=0.1, diffuse=0.7, specular=0.5, shininess=30)
    ground_mat = Material(Vec3(0.5, 0.5, 0.5), ambient=0.1, diffuse=0.6)
    
    scene.add_object(Sphere(Vec3(-1.5, 0.5, -5), 0.8, red_mat))
    scene.add_object(Sphere(Vec3(1.2, 0.8, -6), 1.0, blue_mat))
    scene.add_object(Sphere(Vec3(0, -0.3, -4), 0.5, green_mat))
    scene.add_object(Plane(Vec3(0, -1, 0), Vec3(0, 1, 0), ground_mat))
    
    scene.add_light(Light(Vec3(3, 5, -2), intensity=1.0, color=Vec3(1, 1, 0.95)))
    scene.add_light(Light(Vec3(-3, 3, -1), intensity=0.3, color=Vec3(0.5, 0.7, 1)))
    
    return scene


def shade(ray, scene, obj, t, depth=0):
    if depth > 3:
        return scene.background
    
    hit_point = ray.at(t)
    normal = obj.normal_at(hit_point)
    
    if ray.direction.dot(normal) > 0:
        normal = -normal
        
    obj_color = obj.material.color
    if isinstance(obj, Plane):
        ix = int(math.floor(hit_point.x))
        iz = int(math.floor(hit_point.z))
        if (ix + iz) % 2 == 0:
            obj_color = Vec3(0.2, 0.2, 0.2)
        else:
            obj_color = Vec3(0.8, 0.8, 0.8)
    
    color = obj_color * obj.material.ambient
    
    for light in scene.lights:
        if scene.is_shadowed(hit_point, light):
            continue
        
        light_dir = (light.position - hit_point).normalize()
        diff = max(0, normal.dot(light_dir))
        
        diffuse = obj_color * obj.material.diffuse * diff * light.intensity
        color = color + diffuse * light.color
        
        if obj.material.specular > 0 and obj.material.shininess > 0:
            reflect_dir = (-light_dir).reflect(normal)
            view_dir = (-ray.direction).normalize()
            spec = max(0, view_dir.dot(reflect_dir)) ** obj.material.shininess
            specular = Vec3(1, 1, 1) * obj.material.specular * spec * light.intensity
            color = color + specular * light.color
    
    return color.clamp()


def trace(ray, scene, depth=0):
    obj, t = scene.intersect(ray)
    if obj is None:
        return scene.background
    return shade(ray, scene, obj, t, depth)


def render_ascii(scene, width=160, height=90, fov=60, supersample=1):
    # Terminal characters are roughly twice as tall as they are wide
    aspect = (width * 0.5) / height
    fov_rad = math.radians(fov)
    half_h = math.tan(fov_rad / 2)
    half_w = half_h * aspect
    
    camera_pos = Vec3(0, 1.5, 2)
    camera_target = Vec3(0, 0, -5)
    camera_up = Vec3(0, 1, 0)
    
    forward = (camera_target - camera_pos).normalize()
    right = forward.cross(camera_up).normalize()
    up = right.cross(forward).normalize()
    
    frame = []
    
    for y in range(height):
        row = []
        for x in range(width):
            color = Vec3(0, 0, 0)
            
            for sy in range(supersample):
                for sx in range(supersample):
                    px = (x + (sx + 0.5) / supersample) / width
                    py = (y + (sy + 0.5) / supersample) / height
                    
                    ndc_x = (2 * px - 1) * half_w
                    ndc_y = (1 - 2 * py) * half_h
                    
                    ray_dir = (forward + right * ndc_x + up * ndc_y).normalize()
                    ray = Ray(camera_pos, ray_dir)
                    color = color + trace(ray, scene)
            
            color = color / (supersample * supersample)
            intensity = (color.x * 0.299 + color.y * 0.587 + color.z * 0.114)
            intensity = max(0, min(1, intensity ** 0.45))
            
            idx = int(intensity * (len(ASCII_RAMP) - 1))
            row.append(ASCII_RAMP[idx])
        frame.append(''.join(row))
    
    return '\n'.join(frame)


def render_ppm(scene, width=800, height=450, fov=60, supersample=2, filename="output.ppm"):
    aspect = width / height
    fov_rad = math.radians(fov)
    half_h = math.tan(fov_rad / 2)
    half_w = half_h * aspect
    
    camera_pos = Vec3(0, 1.5, 2)
    camera_target = Vec3(0, 0, -5)
    camera_up = Vec3(0, 1, 0)
    
    forward = (camera_target - camera_pos).normalize()
    right = forward.cross(camera_up).normalize()
    up = right.cross(forward).normalize()
    
    pixels = []
    
    print(f"Rendering PPM {width}x{height} with {supersample}x supersampling...", file=sys.stderr)
    
    for y in range(height):
        if y % 50 == 0:
            print(f"  Progress: {y}/{height}", file=sys.stderr)
        row = []
        for x in range(width):
            color = Vec3(0, 0, 0)
            
            for sy in range(supersample):
                for sx in range(supersample):
                    px = (x + (sx + 0.5) / supersample) / width
                    py = (y + (sy + 0.5) / supersample) / height
                    
                    ndc_x = (2 * px - 1) * half_w
                    ndc_y = (1 - 2 * py) * half_h
                    
                    ray_dir = (forward + right * ndc_x + up * ndc_y).normalize()
                    ray = Ray(camera_pos, ray_dir)
                    color = color + trace(ray, scene)
            
            color = color / (supersample * supersample)
            color = color.clamp()
            row.append(color.to_tuple())
        pixels.append(row)
    
    with open(filename, 'w') as f:
        f.write(f"P3\n{width} {height}\n255\n")
        for row in pixels:
            for r, g, b in row:
                f.write(f"{r} {g} {b} ")
            f.write("\n")
    
    print(f"Saved to {filename}", file=sys.stderr)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Pure Python Raytracer - ASCII/PPM output")
    parser.add_argument('--width', type=int, default=160, help='Output width (ASCII)')
    parser.add_argument('--height', type=int, default=90, help='Output height (ASCII)')
    parser.add_argument('--ppm', action='store_true', help='Render to PPM file instead of ASCII')
    parser.add_argument('--ppm-width', type=int, default=800, help='PPM output width')
    parser.add_argument('--ppm-height', type=int, default=450, help='PPM output height')
    parser.add_argument('--ppm-file', type=str, default='output.ppm', help='PPM output filename')
    parser.add_argument('--fov', type=float, default=60, help='Field of view in degrees')
    parser.add_argument('--supersample', type=int, default=1, help='Supersampling factor')
    parser.add_argument('--seed', type=int, help='Random seed for reproducibility')
    
    args = parser.parse_args()
    
    if args.seed is not None:
        random.seed(args.seed)
    
    scene = create_scene()
    
    if args.ppm:
        render_ppm(scene, args.ppm_width, args.ppm_height, args.fov, args.supersample, args.ppm_file)
    else:
        try:
            import os
            term_size = os.get_terminal_size()
            # If default args were kept, override them with terminal size minus a tiny bit for safety
            if args.width == 160 and args.height == 90:
                args.width = max(10, term_size.columns - 1)
                args.height = max(10, term_size.lines - 1)
        except OSError:
            pass
            
        ascii_art = render_ascii(scene, args.width, args.height, args.fov, args.supersample)
        print(ascii_art)

if __name__ == "__main__":
    main()
