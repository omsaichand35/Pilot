# from pathlib import Path
# import math
#
# from PIL import Image, ImageDraw, ImageFont
#
#
# def _load_font(size: int):
#     for name in ("arial.ttf", "segoeui.ttf"):
#         try:
#             return ImageFont.truetype(name, size)
#         except Exception:
#             continue
#     return ImageFont.load_default()
#
#
# def visualize_graph(filename="workflow.png"):
#     """
#     Generate a readable workflow diagram.
#
#     LangGraph's default Mermaid layout becomes hard to read with many conditional
#     edges, so this renders the same high-level workflow with stable positions.
#     """
#     width, height = 1800, 1040
#     image = Image.new("RGB", (width, height), "white")
#     draw = ImageDraw.Draw(image)
#
#     font = _load_font(22)
#     small = _load_font(15)
#     title_font = _load_font(30)
#
#     purple = "#8B5CF6"
#     text = "#333333"
#     line = "#333333"
#     light = "#F5F1FF"
#     blue = "#EFF6FF"
#     green = "#ECFDF5"
#     yellow = "#FFFBEB"
#     orange = "#FFF7ED"
#     gray = "#F3F4F6"
#
#     nodes = {
#         "START": (840, 48, 960, 94, "#FFFFFF"),
#         "Supervisor": (800, 135, 1000, 195, light),
#         "Researcher": (105, 320, 305, 380, blue),
#         "WEB_TOOLS": (105, 460, 305, 520, blue),
#         "Planner": (420, 320, 620, 380, yellow),
#         "Designer": (420, 460, 620, 520, orange),
#         "BackendEngineer": (720, 460, 990, 520, orange),
#         "MLSupervisor": (1080, 320, 1280, 380, yellow),
#         "Coder": (1080, 460, 1280, 520, light),
#         "FILESYSTEM_TOOLS": (1000, 650, 1300, 710, green),
#         "FILE_MATERIALIZER": (1025, 810, 1325, 870, green),
#         "Reviewer": (1500, 460, 1700, 520, light),
#         "Executor": (1500, 650, 1700, 710, light),
#         "TERMINAL_TOOLS": (1500, 810, 1700, 870, green),
#         "Analyzer": (555, 650, 755, 710, blue),
#         "FINISH": (840, 940, 960, 990, gray),
#     }
#
#     edges = [
#         ("START", "Supervisor", ""),
#         ("Supervisor", "Researcher", "context"),
#         ("Supervisor", "Planner", "plan"),
#         ("Supervisor", "Designer", "UI"),
#         ("Supervisor", "BackendEngineer", "backend"),
#         ("Supervisor", "MLSupervisor", "ML project"),
#         ("Supervisor", "Analyzer", "inspect"),
#         ("Supervisor", "Executor", "run"),
#         ("Supervisor", "FINISH", ""),
#         ("Researcher", "WEB_TOOLS", "search"),
#         ("WEB_TOOLS", "Researcher", ""),
#         ("Researcher", "FILESYSTEM_TOOLS", "files"),
#         ("Researcher", "Planner", ""),
#         ("Researcher", "Analyzer", ""),
#         ("Researcher", "Designer", ""),
#         ("Researcher", "BackendEngineer", ""),
#         ("Researcher", "MLSupervisor", ""),
#         ("Researcher", "Coder", ""),
#         ("Researcher", "FINISH", "context only"),
#         ("Planner", "Designer", "UI / frontend"),
#         ("Planner", "BackendEngineer", "backend"),
#         ("Planner", "MLSupervisor", "ML"),
#         ("Planner", "Coder", "direct"),
#         ("Planner", "FINISH", ""),
#         ("Designer", "BackendEngineer", ""),
#         ("Designer", "Coder", ""),
#         ("BackendEngineer", "Coder", ""),
#         ("MLSupervisor", "Coder", "ML DAG"),
#         ("Analyzer", "FILESYSTEM_TOOLS", "tools"),
#         ("Analyzer", "TERMINAL_TOOLS", "run"),
#         ("FILESYSTEM_TOOLS", "Analyzer", "tool result"),
#         ("TERMINAL_TOOLS", "Analyzer", ""),
#         ("Analyzer", "Coder", "fix tasks"),
#         ("Analyzer", "FINISH", "clean"),
#         ("Coder", "FILESYSTEM_TOOLS", "tools"),
#         ("FILESYSTEM_TOOLS", "Coder", ""),
#         ("Coder", "FILE_MATERIALIZER", "JSON files"),
#         ("FILE_MATERIALIZER", "Coder", "incomplete"),
#         ("FILESYSTEM_TOOLS", "Researcher", ""),
#         ("FILESYSTEM_TOOLS", "Executor", ""),
#         ("FILE_MATERIALIZER", "Reviewer", ""),
#         ("Reviewer", "Coder", ""),
#         ("Reviewer", "Researcher", ""),
#         ("Reviewer", "Designer", ""),
#         ("Reviewer", "BackendEngineer", ""),
#         ("Reviewer", "MLSupervisor", ""),
#         ("Reviewer", "Executor", ""),
#         ("Reviewer", "FINISH", "pass"),
#         ("Executor", "TERMINAL_TOOLS", "run"),
#         ("TERMINAL_TOOLS", "Executor", ""),
#         ("TERMINAL_TOOLS", "Researcher", ""),
#         ("TERMINAL_TOOLS", "Coder", ""),
#         ("Executor", "Reviewer", ""),
#         ("Executor", "FINISH", "success"),
#     ]
#
#     def center(name):
#         x1, y1, x2, y2, _ = nodes[name]
#         return (x1 + x2) / 2, (y1 + y2) / 2
#
#     def boundary(name, target):
#         cx, cy = center(name)
#         tx, ty = center(target)
#         x1, y1, x2, y2, _ = nodes[name]
#         half_width = (x2 - x1) / 2
#         half_height = (y2 - y1) / 2
#         dx = tx - cx
#         dy = ty - cy
#         scale = max(abs(dx) / half_width if half_width else 0, abs(dy) / half_height if half_height else 0)
#         return cx + dx / scale, cy + dy / scale
#
#     def draw_arrow(source, target, label=""):
#         x1, y1 = boundary(source, target)
#         x2, y2 = boundary(target, source)
#         draw.line((x1, y1, x2, y2), fill=line, width=2)
#
#         angle = math.atan2(y2 - y1, x2 - x1)
#         size = 12
#         p1 = (x2 - size * math.cos(angle - math.pi / 6), y2 - size * math.sin(angle - math.pi / 6))
#         p2 = (x2 - size * math.cos(angle + math.pi / 6), y2 - size * math.sin(angle + math.pi / 6))
#         draw.polygon([(x2, y2), p1, p2], fill=line)
#
#         if label:
#             mx, my = (x1 + x2) / 2, (y1 + y2) / 2
#             box = draw.textbbox((0, 0), label, font=small)
#             tw, th = box[2] - box[0], box[3] - box[1]
#             draw.rectangle((mx - tw / 2 - 5, my - th / 2 - 3, mx + tw / 2 + 5, my + th / 2 + 3), fill="white")
#             draw.text((mx - tw / 2, my - th / 2), label, fill="#555555", font=small)
#
#     title = "CodingAgent Actual Workflow Graph"
#     title_box = draw.textbbox((0, 0), title, font=title_font)
#     draw.text(((width - (title_box[2] - title_box[0])) / 2, 10), title, fill="#111827", font=title_font)
#
#     for source, target, label in edges:
#         draw_arrow(source, target, label)
#
#     for name, (x1, y1, x2, y2, fill) in nodes.items():
#         draw.rounded_rectangle((x1, y1, x2, y2), radius=14, fill=fill, outline=purple, width=2)
#         box = draw.textbbox((0, 0), name, font=font)
#         tw, th = box[2] - box[0], box[3] - box[1]
#         draw.text((x1 + (x2 - x1 - tw) / 2, y1 + (y2 - y1 - th) / 2), name, fill=text, font=font)
#
#     for name in ("Planner", "Designer", "BackendEngineer", "MLSupervisor", "Coder"):
#         x1, y1, x2, y2, _ = nodes[name]
#         draw.rounded_rectangle((x1 - 6, y1 - 6, x2 + 6, y2 + 6), radius=18, outline="#F97316", width=4)
#
#     output = Path(filename)
#     image.save(output)
#     print(f"Graph saved to {output.resolve()}")
#
#
# if __name__ == "__main__":
#     visualize_graph()
from Agents.CodingAgent.Workflow.workflow import app

app.get_graph().draw_mermaid_png(output_file_path="workflow.png")