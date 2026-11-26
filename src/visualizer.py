"""Mermaid diagram generation and graphical SVG rendering for Stage 5."""

from typing import Dict, List, Set, Tuple

INDENT = "    "
HEADER = "graph TD\n"
ARROW = " --> "
ZERO = 0
ONE = 1
TWO = 2
NODE_WIDTH = 150
HALF_WIDTH = 75
NODE_HEIGHT = 34
HALF_HEIGHT = 17
LAYER_SPACING = 85
NODE_SPACING = 175
PAD_X = 50
PAD_Y = 50
MIN_CANVAS_WIDTH = 800
MIN_CANVAS_HEIGHT = 450
FONT_SIZE = 11


def generate_mermaid(graph: Dict[str, List[str]]) -> str:
    """Generate Mermaid markup from dependency graph adjacency list."""
    lines: List[str] = [HEADER]
    for src, deps in sorted(graph.items()):
        if not deps:
            lines.append(f"{INDENT}{src}\n")
        for dep in deps:
            lines.append(f"{INDENT}{src}{ARROW}{dep}\n")
    return "".join(lines)


def collect_all_nodes(graph: Dict[str, List[str]]) -> List[str]:
    """Return sorted unique list of all graph nodes."""
    nodes_set = set(graph.keys())
    for deps in graph.values():
        nodes_set.update(deps)
    return sorted(list(nodes_set))


def get_in_degrees(
    nodes: List[str], graph: Dict[str, List[str]]
) -> Dict[str, int]:
    """Calculate in-degree count for each node."""
    in_deg = {node: ZERO for node in nodes}
    for deps in graph.values():
        for dep in deps:
            if dep in in_deg:
                in_deg[dep] += ONE
    return in_deg


def find_root_queue(
    nodes: List[str], in_deg: Dict[str, int]
) -> List[str]:
    """Find initial root nodes with zero in-degree."""
    roots = [n for n in nodes if in_deg[n] == ZERO]
    if not roots and nodes:
        return [nodes[ZERO]]
    return roots


def collect_next_layer(
    graph: Dict[str, List[str]],
    queue: List[str],
    visited: Set[str],
) -> List[str]:
    """Collect next adjacent unvisited nodes for BFS layer."""
    next_nodes: List[str] = []
    for u in queue:
        for v in graph.get(u, []):
            if v not in visited:
                next_nodes.append(v)
    return sorted(list(set(next_nodes)))


def assign_layers(
    nodes: List[str], graph: Dict[str, List[str]]
) -> Dict[str, int]:
    """Assign layer level index to each node using BFS traversal."""
    in_deg = get_in_degrees(nodes, graph)
    queue = find_root_queue(nodes, in_deg)
    layers: Dict[str, int] = {}
    visited: Set[str] = set()
    current_layer = ZERO
    while queue:
        for u in queue:
            visited.add(u)
            layers[u] = current_layer
        queue = collect_next_layer(graph, queue, visited)
        current_layer += ONE
    for n in nodes:
        if n not in layers:
            layers[n] = current_layer
    return layers


def group_by_layers(
    layers: Dict[str, int]
) -> Dict[int, List[str]]:
    """Group node names by their layer level."""
    grouped: Dict[int, List[str]] = {}
    for node, lvl in layers.items():
        if lvl not in grouped:
            grouped[lvl] = []
        grouped[lvl].append(node)
    return grouped


def compute_node_positions(
    grouped: Dict[int, List[str]],
    canvas_w: int,
) -> Dict[str, Tuple[int, int]]:
    """Calculate center X and Y coordinates for all nodes."""
    pos: Dict[str, Tuple[int, int]] = {}
    for lvl, layer_nodes in grouped.items():
        count = len(layer_nodes)
        y_pos = PAD_Y + lvl * LAYER_SPACING
        step_x = canvas_w // (count + ONE)
        for idx, node in enumerate(layer_nodes):
            x_pos = step_x * (idx + ONE)
            pos[node] = (x_pos, y_pos)
    return pos


def render_svg_defs(width: int, height: int, desc_text: str) -> List[str]:
    """Generate SVG header, background and marker definitions."""
    escaped_desc = desc_text.replace("&", "&amp;").replace("<", "&lt;")
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">\n',
        f"<desc>{escaped_desc}</desc>\n",
        "<defs>\n",
        '  <marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto-start-reverse">\n',
        '    <path d="M 0 1 L 10 5 L 0 9 z" fill="#89b4fa"/>\n',
        "  </marker>\n",
        "</defs>\n",
        '<rect width="100%" height="100%" fill="#1e1e2e"/>\n',
    ]


def render_svg_edges(
    graph: Dict[str, List[str]],
    pos: Dict[str, Tuple[int, int]],
) -> List[str]:
    """Generate SVG paths for graph dependency edges with arrows."""
    edges: List[str] = []
    for src, deps in graph.items():
        if src not in pos:
            continue
        x1, y1 = pos[src]
        for dep in deps:
            if dep not in pos:
                continue
            x2, y2 = pos[dep]
            y_start = y1 + HALF_HEIGHT if y2 >= y1 else y1 - HALF_HEIGHT
            y_end = y2 - HALF_HEIGHT if y2 >= y1 else y2 + HALF_HEIGHT
            edge_tag = (
                f'<path d="M {x1} {y_start} L {x2} {y_end}" '
                'stroke="#89b4fa" stroke-width="1.5" '
                'marker-end="url(#arrow)"/>\n'
            )
            edges.append(edge_tag)
    return edges


def render_svg_nodes(
    pos: Dict[str, Tuple[int, int]],
) -> List[str]:
    """Generate SVG groups containing rectangles and labels for nodes."""
    nodes_markup: List[str] = []
    for node, (cx, cy) in sorted(pos.items()):
        rx = cx - HALF_WIDTH
        ry = cy - HALF_HEIGHT
        ty = cy + 4
        escaped = node.replace("&", "&amp;").replace("<", "&lt;")
        node_tag = (
            f'<g id="node_{escaped}">\n'
            f'  <rect x="{rx}" y="{ry}" width="{NODE_WIDTH}" '
            f'height="{NODE_HEIGHT}" rx="6" ry="6" fill="#313244" '
            'stroke="#89b4fa" stroke-width="2"/>\n'
            f'  <text x="{cx}" y="{ty}" fill="#cdd6f4" '
            f'font-size="{FONT_SIZE}px" font-family="sans-serif" '
            f'text-anchor="middle">{escaped}</text>\n'
            "</g>\n"
        )
        nodes_markup.append(node_tag)
    return nodes_markup


def render_svg_diagram(
    graph: Dict[str, List[str]],
    mermaid_code: str,
    output_path: str,
) -> None:
    """Render standalone graphical SVG diagram with nodes and arrows."""
    all_nodes = collect_all_nodes(graph)
    layers = assign_layers(all_nodes, graph)
    grouped = group_by_layers(layers)
    max_cols = max([len(items) for items in grouped.values()] or [ONE])
    total_layers = len(grouped)
    calc_w = max_cols * NODE_SPACING + PAD_X * TWO
    canvas_w = max(MIN_CANVAS_WIDTH, calc_w)
    calc_h = total_layers * LAYER_SPACING + PAD_Y * TWO
    canvas_h = max(MIN_CANVAS_HEIGHT, calc_h)
    pos = compute_node_positions(grouped, canvas_w)

    lines: List[str] = []
    lines.extend(render_svg_defs(canvas_w, canvas_h, mermaid_code))
    lines.extend(render_svg_edges(graph, pos))
    lines.extend(render_svg_nodes(pos))
    lines.append("</svg>\n")

    with open(output_path, "w", encoding="utf-8") as svg_file:
        svg_file.writelines(lines)
