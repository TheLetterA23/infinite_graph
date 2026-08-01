"""
main.py

Display and interaction code for the generative graph with pan and zoom controls,
and scaled node sizes with accurate click detection.
"""

import sys
import pygame
from generation import generate_neighbors

WIDTH, HEIGHT = 1000, 700
BACKGROUND_COLOR = (0, 0, 0)
EDGE_COLOR = (150, 150, 150)
NODE_OUTLINE_COLOR = (255, 255, 255)
ROOT_COLOR = (255, 255, 255)
NODE_RADIUS = 18

# 1 world unit = 2 * NODE_RADIUS screen pixels
SCALE = 3 * NODE_RADIUS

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

def draw(screen, graph, font):
    screen.fill(BACKGROUND_COLOR)

    # Draw edges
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

    # Draw nodes with size scaled by zoom
    for node in graph.nodes.values():
        screen_x, screen_y = world_to_screen(node.x, node.y)
        scaled_radius = int(NODE_RADIUS * (scale / SCALE))
        if scaled_radius < 1:
            scaled_radius = 1
        pygame.draw.circle(screen, node.color, (int(screen_x), int(screen_y)), scaled_radius)
        pygame.draw.circle(
            screen, NODE_OUTLINE_COLOR, (int(screen_x), int(screen_y)), scaled_radius, 2
        )

    hint = font.render(
        "Click a node to generate its neighbors", True, (120, 120, 120)
    )
    screen.blit(hint, (12, HEIGHT - 28))
    pygame.display.flip()

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Generative Graph with Pan & Zoom and Scale Nodes")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 22)

    global offset_x, offset_y, scale, pan_start

    graph = Graph()
    graph.add_node(0, 0, ROOT_COLOR)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = event.pos
                    clicked_node = graph.get_node_at(mouse_x, mouse_y, scale)
                    if clicked_node is not None:
                        graph.expand_node(clicked_node)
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

        # Clear the screen each frame
        screen.fill(BACKGROUND_COLOR)

        # Draw edges first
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

        # Draw nodes
        for node in graph.nodes.values():
            screen_x, screen_y = world_to_screen(node.x, node.y)
            scaled_radius = int(NODE_RADIUS * (scale / SCALE))
            if scaled_radius < 1:
                scaled_radius = 1
            pygame.draw.circle(screen, node.color, (int(screen_x), int(screen_y)), scaled_radius)
            pygame.draw.circle(
                screen, NODE_OUTLINE_COLOR, (int(screen_x), int(screen_y)), scaled_radius, 2
            )

        # Draw hint text
        hint = font.render(
            "Click a node to generate its neighbors", True, (120, 120, 120)
        )
        screen.blit(hint, (12, HEIGHT - 28))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()