"""
main.py

Display and interaction code for the generative graph.

Run this file. It opens a black-background window with a single root
node in the middle. Click a node to expand it: generation.py is asked
for neighbor data (given only the clicked node's position), and this
file turns that data into real Node objects, adds edges, and draws
everything.

The graph is stored as a node dict + an edge set, not a tree, so
cycles/loops are handled naturally - an edge is just an unordered pair
of node ids, and nothing stops two different parents from eventually
connecting to (or being connected through) the same node.

Coordinate system:
    Nodes store their position in WORLD coordinates, not screen
    pixels. The root node sits at world (0, 0). world_to_screen()
    converts a world coordinate to a screen pixel by scaling it and
    shifting it so (0, 0) lands in the middle of the window. The
    scale is set so that 1 world unit = 2 * NODE_RADIUS screen
    pixels, so e.g. (-1, 1) is one full node-diameter away from the
    origin. All click detection and drawing goes through this
    conversion; generation.py still works purely in world
    coordinates and never sees pixels.

Requires: pip install pygame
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

# 1 world unit = 2 * NODE_RADIUS screen pixels, so a node one unit
# away from another (e.g. (-1, 1) relative to (0, 0)) sits two node
# radii away on screen. Change this if you want the graph more
# zoomed in/out without touching any node's stored coordinates.
SCALE = 3 * NODE_RADIUS


def world_to_screen(x, y):
    """Convert a world-space coordinate to a screen-space pixel,
    scaling by SCALE and centering the world origin (0, 0) in the
    middle of the window."""
    screen_x = WIDTH / 2 + x * SCALE
    screen_y = HEIGHT / 2 + y * SCALE
    return screen_x, screen_y


def screen_to_world(px, py):
    """Inverse of world_to_screen - convert a screen pixel (e.g. a
    mouse click) back into world-space coordinates."""
    world_x = (px - WIDTH / 2) / SCALE
    world_y = (py - HEIGHT / 2) / SCALE
    return world_x, world_y


class Node:
    """A single graph node: id, WORLD-space position, color, and
    whether it has already been expanded (so clicking it again
    doesn't regenerate neighbors)."""

    _next_id = 0

    def __init__(self, x, y, color):
        self.id = Node._next_id
        Node._next_id += 1
        self.x = x  # world coordinates
        self.y = y
        self.color = color
        self.expanded = False

    def contains_point(self, screen_px, screen_py):
        """Hit-test against a screen-space point (e.g. a mouse
        click). NODE_RADIUS is a fixed pixel size, so this converts
        the node's world position to screen space first rather than
        comparing world coordinates directly."""
        screen_x, screen_y = world_to_screen(self.x, self.y)
        return (screen_x - screen_px) ** 2 + (screen_y - screen_py) ** 2 <= NODE_RADIUS ** 2


class Graph:
    """Holds all nodes and edges. Edges are stored as a set of
    frozensets of two node ids, so duplicate edges collapse and
    cycles/loops in the connection structure are perfectly fine -
    drawing just walks the edge set and draws a line per pair."""

    def __init__(self):
        self.nodes = {}
        self.edges = set()

    def add_node(self, x, y, color):
        node = Node(x, y, color)
        self.nodes[node.id] = node
        return node

    def add_edge(self, id_a, id_b):
        if id_a == id_b:
            return  # no self-loops from generation, but guard anyway
        self.edges.add(frozenset((id_a, id_b)))

    def expand_node(self, node):
        """Ask generation.py for this node's neighbors and add them
        to the graph. Only runs once per node."""
        if node.expanded:
            return
        node.expanded = True

        neighbor_data = generate_neighbors(node.x, node.y, 2)

        for data in neighbor_data:
            new_node = self.add_node(data["x"], data["y"], data["color"])
            self.add_edge(node.id, new_node.id)

    def get_node_at(self, px, py):
        """Return the topmost node containing the given point, or
        None. Iterated in reverse so newer (visually top) nodes win
        if they overlap."""
        for node in reversed(list(self.nodes.values())):
            if node.contains_point(px, py):
                return node
        return None


def draw(screen, graph, font):
    screen.fill(BACKGROUND_COLOR)

    # Edges first, so nodes draw on top of them.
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
        pygame.draw.circle(screen, node.color, (int(screen_x), int(screen_y)), NODE_RADIUS)
        pygame.draw.circle(
            screen, NODE_OUTLINE_COLOR, (int(screen_x), int(screen_y)), NODE_RADIUS, 2
        )

    hint = font.render(
        "Click a node to generate its neighbors", True, (120, 120, 120)
    )
    screen.blit(hint, (12, HEIGHT - 28))

    pygame.display.flip()


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Generative Graph")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 22)

    graph = Graph()
    graph.add_node(0, 0, ROOT_COLOR)  # root sits at the world origin

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_x, mouse_y = event.pos
                clicked_node = graph.get_node_at(mouse_x, mouse_y)
                if clicked_node is not None:
                    graph.expand_node(clicked_node)

        draw(screen, graph, font)
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()