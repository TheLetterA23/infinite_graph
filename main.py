"""
main.py

Display and interaction code for the generative graph with pan and zoom controls,
and scaled node sizes with accurate click detection.
"""

import sys
import pygame
from generation import generate_neighbors, generate_children

WIDTH, HEIGHT = 1000, 700
BACKGROUND_COLOR = (0, 0, 0)
EDGE_COLOR = (150, 150, 150)
NODE_OUTLINE_COLOR = (255, 255, 255)
ROOT_COLOR = (255, 255, 255)
NODE_RADIUS = 18

# 1 world unit = 2 * NODE_RADIUS screen pixels
SCALE = 3 * NODE_RADIUS

# How far out generate_children searches for children, in world cells.
CHILD_SEARCH_DISTANCE = 2

# view_mode is "normal" (the regular neighbor graph) or "children"
# (right-clicked into a single node's child scene). child_root is the
# Node whose children are currently being displayed while in that mode.
view_mode = "normal"
child_root = None

# Initialize pan and zoom transformation variables
offset_x, offset_y = 0, 0
scale = SCALE
pan_start = None  # To track dragging

def world_to_screen(x, y):
    """Convert a world-space coordinate to a screen-space pixel with pan and zoom."""
    global offset_x, offset_y, scale
    screen_x = WIDTH / 2 + (x * scale) + offset_x
    screen_y = HEIGHT / 2 + (y * scale) + offset_y
    return int(screen_x), int(screen_y)

def screen_to_world(px, py):
    """Convert a screen pixel to world coordinates considering pan and zoom."""
    global offset_x, offset_y, scale
    world_x = (px - WIDTH / 2 - offset_x) / scale
    world_y = (py - HEIGHT / 2 - offset_y) / scale
    return world_x, world_y

class Node:
    """A single graph node: id, WORLD-space position, color, and expansion state."""
    _next_id = 0

    def __init__(self, x, y, color):
        self.id = Node._next_id
        Node._next_id += 1
        self.x = x
        self.y = y
        self.color = color
        self.expanded = False

        # Children are a separate structure from neighbors and are
        # never drawn in the normal graph view. None means "not
        # generated yet"; an empty list means "generated, but this
        # node turned out to have no children". Each child is stored
        # as a dict {"x", "y", "color"} with x/y RELATIVE to this
        # node, exactly as generate_children returns them.
        self.children = None

    def ensure_children_generated(self):
        """Generate this node's children on demand (once) via
        generation.py. Only called on right-click."""
        if self.children is None:
            self.children = generate_children(self.x, self.y, CHILD_SEARCH_DISTANCE)
        return self.children

    def contains_point(self, screen_px, screen_py, current_scale):
        """Hit-test against a screen-space point, considering current scale."""
        screen_x, screen_y = world_to_screen(self.x, self.y)
        scaled_radius = NODE_RADIUS * (current_scale / SCALE)
        if scaled_radius < 1:
            scaled_radius = 1
        return (screen_x - screen_px) ** 2 + (screen_y - screen_py) ** 2 <= scaled_radius ** 2

class Graph:
    """Holds all nodes and edges."""
    def __init__(self):
        self.nodes = {}
        self.edges = set()

    def add_node(self, x, y, color):
        node = Node(x, y, color)
        self.nodes[node.id] = node
        return node

    def add_edge(self, id_a, id_b):
        if id_a == id_b:
            return
        self.edges.add(frozenset((id_a, id_b)))

    def expand_node(self, node):
        """Ask generation.py for this node's neighbors and add them."""
        if node.expanded:
            return
        node.expanded = True
        neighbor_data = generate_neighbors(node.x, node.y, 2)
        for data in neighbor_data:
            new_node = self.add_node(data["x"], data["y"], data["color"])
            self.add_edge(node.id, new_node.id)

    def get_node_at(self, px, py, current_scale):
        """Return the topmost node containing the point, considering scale."""
        for node in reversed(list(self.nodes.values())):
            if node.contains_point(px, py, current_scale):
                return node
        return None

def draw_node_circle(screen, screen_x, screen_y, color, base_radius=NODE_RADIUS):
    scaled_radius = int(base_radius * (scale / SCALE))
    if scaled_radius < 1:
        scaled_radius = 1
    pygame.draw.circle(screen, color, (int(screen_x), int(screen_y)), scaled_radius)
    pygame.draw.circle(screen, NODE_OUTLINE_COLOR, (int(screen_x), int(screen_y)), scaled_radius, 2)


def draw(screen, graph, font):
    screen.fill(BACKGROUND_COLOR)

    if view_mode == "children":
        # Child scene: only child_root and its children are visible.
        # child_root is drawn at its own (relative) origin - i.e. we
        # treat it as if it were sitting at world (0, 0) for this
        # view - and each child is drawn at its stored offset from
        # child_root, since generate_children already returns
        # coordinates relative to the parent.
        for child in child_root.children:
            child_screen = world_to_screen(child["x"], child["y"])
            pygame.draw.line(
                screen, EDGE_COLOR, world_to_screen(0, 0), child_screen, 2
            )

        for child in child_root.children:
            screen_x, screen_y = world_to_screen(child["x"], child["y"])
            draw_node_circle(screen, screen_x, screen_y, child["color"],NODE_RADIUS/3)

        root_screen_x, root_screen_y = world_to_screen(0, 0)
        draw_node_circle(screen, root_screen_x, root_screen_y, child_root.color)

        hint_text = "Viewing children - press Backspace to go back"
    else:
        # Normal scene: the full neighbor graph.
        for edge in graph.edges:
            id_a, id_b = tuple(edge)
            node_a = graph.nodes[id_a]
            node_b = graph.nodes[id_b]
            pygame.draw.line(
                screen,
                EDGE_COLOR,
                world_to_screen(node_a.x, node_a.y),
                world_to_screen(node_b.x, node_b.y),
                2,
            )

        for node in graph.nodes.values():
            screen_x, screen_y = world_to_screen(node.x, node.y)
            draw_node_circle(screen, screen_x, screen_y, node.color)

        hint_text = "Left-click: generate neighbors   Right-click: view children"

    hint = font.render(hint_text, True, (120, 120, 120))
    screen.blit(hint, (12, HEIGHT - 28))
    pygame.display.flip()

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Generative Graph with Pan & Zoom and Scale Nodes")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 22)

    global offset_x, offset_y, scale, pan_start, view_mode, child_root

    graph = Graph()
    graph.add_node(0, 0, ROOT_COLOR)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_BACKSPACE and view_mode == "children":
                    view_mode = "normal"
                    child_root = None

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = event.pos
                    if view_mode == "children":
                        # Left-click does nothing to child dots for
                        # now - they're just displayed, not expanded.
                        pass
                    else:
                        clicked_node = graph.get_node_at(mouse_x, mouse_y, scale)
                        if clicked_node is not None:
                            graph.expand_node(clicked_node)

                elif event.button == 3:
                    # Right-click: generate (if needed) and enter
                    # this node's child scene.
                    mouse_x, mouse_y = event.pos
                    clicked_node = graph.get_node_at(mouse_x, mouse_y, scale)
                    if view_mode == "normal":
                        if clicked_node is not None:
                            clicked_node.ensure_children_generated()
                            child_root = clicked_node
                            view_mode = "children"
                    elif view_mode == "children":
                        view_mode = "normal"
                        child_root = None


                elif event.button == 4:
                    # Zoom in
                    # Get world position under cursor before zoom
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    world_x_before, world_y_before = screen_to_world(mouse_x, mouse_y)

                    # Adjust scale
                    new_scale = scale * 1.1

                    # Get world position under cursor after zoom
                    world_x_after, world_y_after = screen_to_world(mouse_x, mouse_y)

                    # Calculate the difference and adjust offsets to zoom towards cursor
                    offset_x += (world_x_after - world_x_before) * new_scale
                    offset_y += (world_y_after - world_y_before) * new_scale

                    scale = new_scale

                elif event.button == 5:
                    # Zoom out
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    world_x_before, world_y_before = screen_to_world(mouse_x, mouse_y)

                    new_scale = scale / 1.1

                    world_x_after, world_y_after = screen_to_world(mouse_x, mouse_y)

                    offset_x += (world_x_after - world_x_before) * new_scale
                    offset_y += (world_y_after - world_y_before) * new_scale

                    scale = new_scale

                elif event.button == 2:
                    # Middle mouse button for panning
                    pan_start = event.pos

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 2:
                    pan_start = None

            elif event.type == pygame.MOUSEMOTION:
                if pan_start is not None:
                    dx, dy = event.rel
                    offset_x += dx
                    offset_y += dy

        draw(screen, graph, font)
        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()