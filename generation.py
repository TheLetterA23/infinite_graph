"""
generation.py

Handles procedural generation of new nodes.

The rule you asked for: the generation function only receives the
(x, y) position of the parent node (the node that was clicked). It
knows nothing else about the graph - not the graph object, not other
nodes, not how many nodes already exist. It just returns data for new
neighbor nodes positioned relative to that point.

Keeping this in its own file means you can later swap out
generate_neighbors() for something fancier (weighted randomness,
noise-based positioning, rules based on node color, etc.) without
touching any of the display/interaction code in main.py.
"""

import math
import random

# Color palette new nodes are randomly chosen from.
NODE_COLORS = [
    (231, 76, 60),    # red
    (46, 204, 113),   # green
    (52, 152, 219),   # blue
    (241, 196, 15),   # yellow
    (155, 89, 182),   # purple
    (26, 188, 156),   # teal
    (230, 126, 34),   # orange
]

SEED = 62

# How many neighbors each expansion creates.
NEIGHBORS_PER_EXPANSION = 2

EXSISTANCE_THRESHOLD = 0.8
NEIGHBORHOOD_THRESHOLD = 0.5

class Node:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color

def generate_node(x, y, space=''):
    random.seed(f"{SEED}:{space}:{x},{y}")
    value = random.random()
    
    if value < EXSISTANCE_THRESHOLD:
        return None

    gray = int(value * 255)
    return Node(x, y, (gray, gray, gray))

def are_connected(node_a, node_b, connection_type, threshold, space=''):

    if node_a is None or node_b is None:
        return False

    random.seed(f"{SEED}:{space}:{connection_type}:{node_a.x},{node_a.y},{node_b.x},{node_b.y}")
    value = random.random()

    random.seed(f"{SEED}:{space}:{connection_type}:{node_b.x},{node_b.y},{node_a.x},{node_a.y}")
    value += random.random()
    print(value)
    return value > threshold

CHILD_THRESHOLD = 0.5


def generate_children(x, y, max_distance):
    """
    Generate child nodes for a parent located at (x, y).

    Parameters:
        x, y: position of the parent node. This is the ONLY
              information this function is given.

    Returns:
        A list of dicts, one per child, each shaped like:
            {"x": float, "y": float, "color": (r, g, b)}
        where x/y are offsets from the parent, not absolute world
        coordinates.
    """
    print(f"node {x},{y} generating children...")
    children = []

    current = Node(x, y, (0, 0, 0))

    for ny in range(y - max_distance, y + max_distance + 1):
        for nx in range(x - max_distance, x + max_distance + 1):
            if nx == x and ny == y:
                continue

            candidate = generate_node(nx, ny, f"{(x,y)}")
            if are_connected(current, candidate, "children", CHILD_THRESHOLD):
                children.append(
                    {"x": candidate.x - x, "y": candidate.y - y, "color": candidate.color}
                )

    return children


def generate_neighbors(x, y, max_distance):
    """
    Generate new neighbor nodes for a parent located at (x, y).

    Parameters:
        x, y: position of the parent node. This is the ONLY
              information this function is given.

    Returns:
        A list of dicts, one per new neighbor, each shaped like:
            {"x": float, "y": float, "color": (r, g, b)}
        It's up to the caller (main.py) to turn these into actual
        Node objects, assign them ids, and wire up edges.
    """
    print(f"node {x},{y} generating neighbors...")
    neighbors = []

    current = Node(x,y, (0,0,0))

    for ny in range(y-max_distance,y+max_distance+1):
        for nx in range(x-max_distance,x+max_distance+1):
            if nx == 0 and ny == 0:
                continue

            neighbor = generate_node(nx,ny)
            if are_connected(current, neighbor, "neighbors", NEIGHBORHOOD_THRESHOLD):
                neighbors.append({"x": neighbor.x, "y": neighbor.y, "color": neighbor.color})


    return neighbors
