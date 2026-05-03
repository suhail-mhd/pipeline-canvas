from collections import defaultdict, deque
from typing import Any, Dict, List, Set, Tuple

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PipelinePayload(BaseModel):
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]


def _normalize_edges(node_ids: Set[str], edges: List[Dict[str, Any]]) -> List[Tuple[str, str]]:
    cleaned: List[Tuple[str, str]] = []
    for edge in edges:
        source = edge.get("source")
        target = edge.get("target")
        if source in node_ids and target in node_ids:
            cleaned.append((source, target))
    return cleaned


def is_directed_acyclic_graph(node_ids: Set[str], directed_edges: List[Tuple[str, str]]) -> bool:
    """
    Kahn's algorithm: a DAG yields a topological ordering that visits every node.
    Isolated nodes are allowed and treated as indegree zero.
    """
    if not node_ids:
        return True

    adjacency: Dict[str, List[str]] = defaultdict(list)
    indegree: Dict[str, int] = {node_id: 0 for node_id in node_ids}

    for source, target in directed_edges:
        adjacency[source].append(target)
        indegree[target] += 1

    queue = deque(sorted(node for node in node_ids if indegree[node] == 0))
    visited = 0

    while queue:
        current = queue.popleft()
        visited += 1
        for neighbor in adjacency[current]:
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                queue.append(neighbor)

    return visited == len(node_ids)


@app.get("/")
def read_root():
    return {"Ping": "Pong"}


@app.post("/pipelines/parse")
def parse_pipeline(payload: PipelinePayload):
    node_ids = {node["id"] for node in payload.nodes if "id" in node}
    filtered_edges = _normalize_edges(node_ids, payload.edges)

    return {
        "num_nodes": len(payload.nodes),
        "num_edges": len(payload.edges),
        "is_dag": is_directed_acyclic_graph(node_ids, filtered_edges),
    }
