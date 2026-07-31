import random
import heapq


def generate_maze(width=20, height=20):
    """Generate a maze using Recursive Backtracking algorithm.
    Uses a cell-based approach: 10x10 cells -> 21x21 display -> cropped to 20x20.
    Returns a 2D grid where 1 = wall (█), 0 = path ( ).
    """
    # Internal cell grid dimensions (must be odd for proper maze)
    cell_width = (width - 1) // 2  # 9 for width=20, but use 10 for better maze
    cell_height = (height - 1) // 2
    
    # Use 10x10 cells for a good 20x20 maze
    cell_width = 10
    cell_height = 10
    
    # Display grid is 2*cell + 1 = 21x21
    display_width = cell_width * 2 + 1
    display_height = cell_height * 2 + 1
    
    # Initialize display grid with all walls
    display = [[1 for _ in range(display_width)] for _ in range(display_height)]
    
    # Track visited cells
    visited = [[False for _ in range(cell_width)] for _ in range(cell_height)]
    
    def carve(cx, cy):
        """Recursive backtracking from cell (cx, cy)."""
        visited[cy][cx] = True
        # Cell center in display grid
        dx, dy = cx * 2 + 1, cy * 2 + 1
        display[dy][dx] = 0
        
        # Four directions: right, down, left, up
        directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        random.shuffle(directions)
        
        for dir_x, dir_y in directions:
            nx, ny = cx + dir_x, cy + dir_y
            if 0 <= nx < cell_width and 0 <= ny < cell_height and not visited[ny][nx]:
                # Knock down wall between current and next cell
                wall_x = dx + dir_x
                wall_y = dy + dir_y
                display[wall_y][wall_x] = 0
                carve(nx, ny)
    
    # Start from cell (0, 0)
    carve(0, 0)
    
    # Crop to requested width x height (20x20)
    maze = [row[:width] for row in display[:height]]
    
    # Ensure start (0,0) and goal (19,19) are paths and connected
    maze[0][0] = 0
    maze[height - 1][width - 1] = 0
    
    # Connect start to maze if isolated
    if maze[0][1] == 1 and maze[1][0] == 1:
        maze[0][1] = 0
    if maze[height - 1][width - 2] == 1 and maze[height - 2][width - 1] == 1:
        maze[height - 1][width - 2] = 0
    
    return maze


def print_maze(maze, path=None):
    """Print maze with walls as █, paths as space, and optional path as ."""
    for y, row in enumerate(maze):
        line = ""
        for x, cell in enumerate(row):
            if path and (x, y) in path:
                line += "."
            elif cell == 1:
                line += "█"
            else:
                line += " "
        print(line)


def manhattan_distance(a, b):
    """Calculate Manhattan distance between two points."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def a_star(maze, start, goal):
    """A* pathfinding with Manhattan distance heuristic.
    Returns list of (x, y) coordinates representing the path, or None if no path.
    """
    width = len(maze[0])
    height = len(maze)
    
    # Priority queue: (f_score, g_score, position, path)
    open_set = []
    heapq.heappush(open_set, (manhattan_distance(start, goal), 0, start, [start]))
    
    # Track visited with best g_score
    g_scores = {start: 0}
    
    while open_set:
        f_score, g_score, current, path = heapq.heappop(open_set)
        
        if current == goal:
            return path
        
        # Skip if we found a better path to this node
        if g_score > g_scores.get(current, float('inf')):
            continue
        
        x, y = current
        # Check 4 neighbors (up, down, left, right)
        for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            nx, ny = x + dx, y + dy
            
            if 0 <= nx < width and 0 <= ny < height and maze[ny][nx] == 0:
                neighbor = (nx, ny)
                tentative_g = g_score + 1
                
                if tentative_g < g_scores.get(neighbor, float('inf')):
                    g_scores[neighbor] = tentative_g
                    f = tentative_g + manhattan_distance(neighbor, goal)
                    heapq.heappush(open_set, (f, tentative_g, neighbor, path + [neighbor]))
    
    return None


def main():
    width = 20
    height = 20
    
    print("Generating maze...")
    maze = generate_maze(width, height)
    
    print("\nOriginal Maze:")
    print_maze(maze)
    
    start = (0, 0)
    goal = (width - 1, height - 1)
    
    print("\nSolving with A*...")
    path = a_star(maze, start, goal)
    
    if path:
        print("\nSolved Maze (path marked with .):")
        print_maze(maze, set(path))
        print(f"\nPath length: {len(path)} steps")
    else:
        print("\nNo path found!")


if __name__ == "__main__":
    main()
