from collections import Counter, defaultdict, deque

SUPPORTED_NODE_TYPES = {
    "input",
    "transform",
    "http_skill",
    "python_skill",
    "embedding",
    "output",
}


def validate_pipeline_dsl(dsl: dict) -> list[dict]:
    errors: list[dict] = []
    nodes = dsl.get("nodes", [])
    edges = dsl.get("edges", [])

    node_ids = [node.get("id") for node in nodes]
    edge_ids = [edge.get("id") for edge in edges]

    for duplicate in [item for item, count in Counter(node_ids).items() if item and count > 1]:
        errors.append({"code": "NODE_ID_DUPLICATE", "message": f"duplicated node id: {duplicate}"})

    for duplicate in [item for item, count in Counter(edge_ids).items() if item and count > 1]:
        errors.append({"code": "EDGE_ID_DUPLICATE", "message": f"duplicated edge id: {duplicate}"})

    node_map = {node.get("id"): node for node in nodes if node.get("id")}

    input_count = 0
    output_count = 0
    for node in nodes:
        node_type = node.get("type")
        node_id = node.get("id")
        if node_type not in SUPPORTED_NODE_TYPES:
            errors.append({"code": "NODE_CONFIG_INVALID", "message": f"unsupported node type: {node_type}"})
        if node_type == "input":
            input_count += 1
        if node_type == "output":
            output_count += 1
        if not node_id:
            errors.append({"code": "NODE_CONFIG_INVALID", "message": "node id is required"})

    if input_count < 1:
        errors.append({"code": "PIPELINE_VALIDATION_FAILED", "message": "at least one input node is required"})
    if output_count < 1:
        errors.append({"code": "PIPELINE_VALIDATION_FAILED", "message": "at least one output node is required"})

    indegree = defaultdict(int)
    graph = defaultdict(list)
    for edge in edges:
        from_node = edge.get("from")
        to_node = edge.get("to")
        if not from_node or not to_node:
            errors.append({"code": "PIPELINE_VALIDATION_FAILED", "message": "edge from/to is required"})
            continue
        if from_node == to_node:
            errors.append({"code": "PIPELINE_VALIDATION_FAILED", "message": f"self-loop edge: {edge.get('id')}"})
            continue
        if from_node not in node_map or to_node not in node_map:
            errors.append({"code": "PIPELINE_VALIDATION_FAILED", "message": f"edge node not found: {edge.get('id')}"})
            continue
        graph[from_node].append(to_node)
        indegree[to_node] += 1

    if errors:
        return errors

    queue = deque([node_id for node_id in node_map if indegree[node_id] == 0])
    visited = 0
    while queue:
        current = queue.popleft()
        visited += 1
        for next_node in graph[current]:
            indegree[next_node] -= 1
            if indegree[next_node] == 0:
                queue.append(next_node)

    if visited != len(node_map):
        errors.append({"code": "DAG_CYCLE_DETECTED", "message": "cycle detected in pipeline graph"})

    return errors
