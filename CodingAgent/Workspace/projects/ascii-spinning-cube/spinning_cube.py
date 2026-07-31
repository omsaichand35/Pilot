import sys
import time
import os
import math


class Cube3D:
    """Holds cube vertices, edges, and rotation state."""

    def __init__(self):
        # 8 vertices of a cube centered at origin with size 2
        self.vertices = [
            [-1, -1, -1],  # 0
            [1, -1, -1],   # 1
            [1, 1, -1],    # 2
            [-1, 1, -1],   # 3
            [-1, -1, 1],   # 4
            [1, -1, 1],    # 5
            [1, 1, 1],     # 6
            [-1, 1, 1],    # 7
        ]
        # 12 edges connecting vertices
        self.edges = [
            (0, 1), (1, 2), (2, 3), (3, 0),  # back face
            (4, 5), (5, 6), (6, 7), (7, 4),  # front face
            (0, 4), (1, 5), (2, 6), (3, 7),  # connecting edges
        ]
        self.angle_x = 0.0
        self.angle_y = 0.0
        self.angle_z = 0.0

    def rotate_x(self, angle):
        """Rotate vertices around X axis."""
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        for v in self.vertices:
            y = v[1] * cos_a - v[2] * sin_a
            z = v[1] * sin_a + v[2] * cos_a
            v[1] = y
            v[2] = z

    def rotate_y(self, angle):
        """Rotate vertices around Y axis."""
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        for v in self.vertices:
            x = v[0] * cos_a + v[2] * sin_a
            z = -v[0] * sin_a + v[2] * cos_a
            v[0] = x
            v[2] = z

    def rotate_z(self, angle):
        """Rotate vertices around Z axis."""
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        for v in self.vertices:
            x = v[0] * cos_a - v[1] * sin_a
            y = v[0] * sin_a + v[1] * cos_a
            v[0] = x
            v[1] = y

    def update_rotation(self, dx, dy, dz):
        """Update rotation angles."""
        self.angle_x += dx
        self.angle_y += dy
        self.angle_z += dz
        self.rotate_x(dx)
        self.rotate_y(dy)
        self.rotate_z(dz)

    def get_vertices(self):
        """Return current vertices."""
        return self.vertices

    def get_edges(self):
        """Return edges."""
        return self.edges


class Projector:
    """Orthographic 3D to 2D projection."""

    def __init__(self, width, height, scale=1.0):
        self.width = width
        self.height = height
        self.scale = scale
        self.center_x = width // 2
        self.center_y = height // 2

    def project(self, vertices):
        """Project 3D vertices to 2D screen coordinates."""
        projected = []
        for v in vertices:
            # Orthographic projection: drop Z, scale X and Y
            x = int(v[0] * self.scale + self.center_x)
            y = int(-v[1] * self.scale + self.center_y)  # Flip Y for screen coords
            projected.append((x, y))
        return projected

    def update_size(self, width, height):
        """Update projection for new terminal size."""
        self.width = width
        self.height = height
        self.center_x = width // 2
        self.center_y = height // 2


class Rasterizer:
    """Draws lines between projected points using Bresenham algorithm."""

    # ASCII characters for line drawing
    CHARS = {
        'vertical': '│',      # │
        'horizontal': '─',    # ─
        'tl': '┌',            # ┌
        'tr': '┐',            # ┐
        'bl': '└',            # └
        'br': '┘',            # ┘
        't_down': '┬',        # ┬
        't_up': '┴',          # ┴
        't_right': '├',       # ├
        't_left': '┤',        # ┤
        'cross': '┼',         # ┼
        'dot': '·',           # ·
    }

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.buffer = [[' ' for _ in range(width)] for _ in range(height)]

    def clear(self):
        """Clear the raster buffer."""
        self.buffer = [[' ' for _ in range(self.width)] for _ in range(self.height)]

    def set_char(self, x, y, char):
        """Set a character at position if in bounds."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.buffer[y][x] = char

    def get_char(self, x, y):
        """Get character at position."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.buffer[y][x]
        return ' '

    def draw_line(self, x0, y0, x1, y1):
        """Draw line using Bresenham's algorithm with appropriate ASCII chars."""
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy

        x, y = x0, y0
        points = []

        while True:
            points.append((x, y))
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

        # Determine line orientation for character selection
        if len(points) < 2:
            if points:
                self.set_char(points[0][0], points[0][1], self.CHARS['dot'])
            return

        # Check if predominantly horizontal or vertical
        total_dx = abs(x1 - x0)
        total_dy = abs(y1 - y0)
        is_horizontal = total_dx > total_dy

        for i, (x, y) in enumerate(points):
            if i == 0:
                # Start point
                if is_horizontal:
                    self.set_char(x, y, self.CHARS['horizontal'])
                else:
                    self.set_char(x, y, self.CHARS['vertical'])
            elif i == len(points) - 1:
                # End point
                if is_horizontal:
                    self.set_char(x, y, self.CHARS['horizontal'])
                else:
                    self.set_char(x, y, self.CHARS['vertical'])
            else:
                # Middle points
                if is_horizontal:
                    self.set_char(x, y, self.CHARS['horizontal'])
                else:
                    self.set_char(x, y, self.CHARS['vertical'])

    def render(self, edges, projected_vertices):
        """Render all edges to buffer."""
        self.clear()
        for edge in edges:
            v0 = projected_vertices[edge[0]]
            v1 = projected_vertices[edge[1]]
            self.draw_line(v0[0], v0[1], v1[0], v1[1])

    def get_frame(self):
        """Return frame as string."""
        return '\n'.join(''.join(row) for row in self.buffer)


class AnimationLoop:
    """Runs the animation loop."""

    def __init__(self, cube, projector, rasterizer, frames=30, delay=0.1):
        self.cube = cube
        self.projector = projector
        self.rasterizer = rasterizer
        self.frames = frames
        self.delay = delay
        self.running = False

    @staticmethod
    def clear_screen():
        """Clear terminal screen using ANSI escape codes."""
        # Hide cursor, clear screen, and move to top-left
        sys.stdout.write('\033[?25l\033[2J\033[H')
        sys.stdout.flush()

    @staticmethod
    def get_terminal_size():
        """Get terminal dimensions."""
        try:
            size = os.get_terminal_size()
            # Subtract 1 to prevent auto-wrapping and scrolling in the terminal
            return max(1, size.columns - 1), max(1, size.lines - 1)
        except OSError:
            return 79, 23

    def run(self):
        """Run the animation loop."""
        self.running = True
        frame_count = 0

        # Rotation speeds per frame (radians)
        rot_x = 0.05
        rot_y = 0.07
        rot_z = 0.03

        try:
            while self.running and frame_count < self.frames:
                # Get current terminal size and update if changed
                width, height = self.get_terminal_size()
                if width != self.projector.width or height != self.projector.height:
                    self.projector.update_size(width, height)
                    self.rasterizer = Rasterizer(width, height)

                # Update cube rotation
                self.cube.update_rotation(rot_x, rot_y, rot_z)

                # Project vertices
                vertices = self.cube.get_vertices()
                projected = self.projector.project(vertices)

                # Render edges
                edges = self.cube.get_edges()
                self.rasterizer.render(edges, projected)

                # Clear screen and display frame
                self.clear_screen()
                sys.stdout.write(self.rasterizer.get_frame())
                sys.stdout.flush()

                frame_count += 1
                time.sleep(self.delay)

        except KeyboardInterrupt:
            pass
        finally:
            # Clear screen on exit and restore cursor
            self.clear_screen()
            sys.stdout.write('\033[?25hAnimation complete.\n')
            sys.stdout.flush()


def main():
    """Main entry point."""
    # Get initial terminal size
    try:
        width, height = os.get_terminal_size()
    except OSError:
        width, height = 80, 24

    # Ensure minimum size
    width = max(width, 40)
    height = max(height, 20)

    # Scale factor for cube size relative to terminal
    scale = min(width, height) * 0.35

    # Initialize components
    cube = Cube3D()
    projector = Projector(width, height, scale)
    rasterizer = Rasterizer(width, height)
    animation = AnimationLoop(cube, projector, rasterizer, frames=30, delay=0.1)

    # Run animation
    animation.run()


if __name__ == '__main__':
    main()
