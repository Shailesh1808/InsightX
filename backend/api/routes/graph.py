from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from database.neo4j import get_session
from api.middleware import get_current_user
from api.schemas import GraphResponse, GraphNode, GraphEdge

router = APIRouter(prefix="/api/graph", tags=["graph"])


def _build_graph_response(nodes_data: list, edges_data: list) -> GraphResponse:
    nodes = []
    seen_ids = set()
    for item in nodes_data:
        r = dict(item) if not isinstance(item, dict) else item
        rid = r.get("id", "")
        if rid and rid not in seen_ids:
            seen_ids.add(rid)
            nodes.append(GraphNode(
                id=rid,
                cve_id=r.get("cve_id", ""),
                title=r.get("title", ""),
                severity=r.get("severity", ""),
                cvss_score=float(r.get("cvss_score", 0)),
                cluster_id=r.get("cluster_id"),
                umap_x=r.get("umap_x"),
                umap_y=r.get("umap_y"),
            ))

    edges = []
    for e in edges_data:
        if e["source"] in seen_ids and e["target"] in seen_ids:
            edges.append(GraphEdge(
                source=e["source"],
                target=e["target"],
                score=float(e.get("score", 0.8)),
            ))

    return GraphResponse(nodes=nodes, edges=edges)


@router.get("", response_model=GraphResponse)
def get_graph(
    tags: Optional[str] = Query(None),
    _user: dict = Depends(get_current_user),
):
    if not tags:
        return GraphResponse(nodes=[], edges=[])

    tag_list = [t.strip() for t in tags.split(",") if t.strip()]

    with get_session() as session:
        result = session.run(
            """
            MATCH (r:Report)-[:HAS_TAG]->(t:Tag)
            WHERE t.name IN $tags
            WITH collect(DISTINCT r) AS reports
            UNWIND reports AS r
            OPTIONAL MATCH (r)-[sim:SIMILAR_TO]->(r2:Report)-[:HAS_TAG]->(t2:Tag)
            WHERE t2.name IN $tags
            RETURN r, collect({target: r2.id, score: sim.score}) AS similar_to
            LIMIT 200
            """,
            {"tags": tag_list},
        )
        rows = [dict(rec) for rec in result]

    nodes_data = [dict(row["r"]) for row in rows]
    edges_data = []
    for row in rows:
        src_id = dict(row["r"]).get("id", "")
        for sim in row.get("similar_to", []):
            if sim.get("target"):
                edges_data.append({
                    "source": src_id,
                    "target": sim["target"],
                    "score": sim.get("score", 0.8),
                })

    return _build_graph_response(nodes_data, edges_data)


@router.get("/{cve_id}", response_model=GraphResponse)
def get_ego_graph(cve_id: str, _user: dict = Depends(get_current_user)):
    with get_session() as session:
        result = session.run(
            """
            MATCH (root:Report {cve_id: $cve_id})
            OPTIONAL MATCH (root)-[sim:SIMILAR_TO]->(neighbor:Report)
            RETURN root, collect({node: neighbor, score: sim.score}) AS neighbors
            """,
            {"cve_id": cve_id},
        ).single()

    if not result:
        raise HTTPException(status_code=404, detail="Report not found")

    root = dict(result["root"])
    neighbors_raw = result["neighbors"] or []

    nodes_data = [root]
    edges_data = []

    for item in neighbors_raw:
        n = item.get("node")
        score = item.get("score", 0.8)
        if n:
            neighbor_dict = dict(n)
            nodes_data.append(neighbor_dict)
            edges_data.append({
                "source": root.get("id", ""),
                "target": neighbor_dict.get("id", ""),
                "score": score,
            })

    return _build_graph_response(nodes_data, edges_data)
