import uuid
import json
import logging
from database.neo4j import get_session
from claude.summarizer import get_client
from config import settings

logger = logging.getLogger(__name__)


def _extract_keywords_bertopic(texts: list[str]) -> list[str]:
    try:
        from bertopic import BERTopic
        if len(texts) < 2:
            return texts[:10]
        topic_model = BERTopic(verbose=False, nr_topics="auto")
        topics, _ = topic_model.fit_transform(texts[:200])
        topic_info = topic_model.get_topic_info()
        all_words = []
        for _, row in topic_info.iterrows():
            topic_id = row["Topic"]
            if topic_id == -1:
                continue
            words = topic_model.get_topic(topic_id)
            if words:
                all_words.extend([w[0] for w in words[:3]])
        return list(dict.fromkeys(all_words))[:10]
    except Exception as e:
        logger.warning(f"BERTopic failed: {e}, falling back to word frequency")
        from collections import Counter
        import re
        words = []
        for text in texts:
            words.extend(re.findall(r'\b[a-zA-Z]{4,}\b', text.lower()))
        stop_words = {"that", "this", "with", "from", "have", "been", "were", "they", "when", "which"}
        filtered = [w for w in words if w not in stop_words]
        return [w for w, _ in Counter(filtered).most_common(10)]


def _map_tags_with_claude(keywords: list[str], sample_titles: list[str], cluster_id: str) -> dict:
    client = get_client()
    if client is None:
        return {"tags": ["Vulnerability Disclosure"], "confidence": 0.5}

    taxonomy = ", ".join(settings.fixed_taxonomy_tags)
    prompt = f"""You are mapping cybersecurity report keywords to a fixed taxonomy.

Keywords from this cluster: {", ".join(keywords)}
Sample titles: {"; ".join(sample_titles[:5])}

Fixed taxonomy (pick 1 to 3 that best match):
{taxonomy}

Respond with JSON only:
{{"tags": ["Tag1", "Tag2"], "confidence": 0.95}}

If nothing fits above 0.7 confidence add an auto_tag field:
{{"tags": ["Tag1"], "auto_tag": "Discovered Label", "confidence": 0.65}}"""

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text.strip()
        text = text.replace("```json", "").replace("```", "").strip()
        result = json.loads(text)
        valid_tags = [t for t in result.get("tags", []) if t in settings.fixed_taxonomy_tags]
        if not valid_tags:
            valid_tags = ["Vulnerability Disclosure"]
        result["tags"] = valid_tags
        return result
    except Exception as e:
        logger.error(f"Claude tag mapping failed for cluster {cluster_id}: {e}")
        return {"tags": ["Vulnerability Disclosure"], "confidence": 0.5}


def build_topic_model(label_map: dict[str, int]) -> int:
    if not label_map:
        return 0

    cluster_to_ids: dict[int, list[str]] = {}
    for rid, label in label_map.items():
        cluster_to_ids.setdefault(label, []).append(rid)

    colors = settings.cluster_color_palette
    clusters_created = 0

    for idx, (cluster_label, report_ids) in enumerate(cluster_to_ids.items()):
        with get_session() as session:
            result = session.run(
                "MATCH (r:Report) WHERE r.id IN $ids RETURN r.title AS title, r.description AS description",
                {"ids": report_ids},
            )
            rows = [(rec["title"] or "", rec["description"] or "") for rec in result]

        if not rows:
            continue

        texts = [f"{t} {d[:200]}" for t, d in rows]
        titles = [t for t, _ in rows]
        keywords = _extract_keywords_bertopic(texts)
        tag_result = _map_tags_with_claude(keywords, titles, str(cluster_label))

        primary_tag = tag_result["tags"][0] if tag_result["tags"] else "Vulnerability Disclosure"
        cluster_id = str(uuid.uuid4())
        color = colors[idx % len(colors)]

        with get_session() as session:
            session.run(
                """
                MERGE (c:Cluster {label: $label})
                SET c.id = $id, c.color = $color, c.size = $size
                """,
                {"label": primary_tag, "id": cluster_id, "color": color, "size": len(report_ids)},
            )

            for tag_name in tag_result["tags"]:
                session.run(
                    "MERGE (t:Tag {name: $name}) SET t.is_auto = false",
                    {"name": tag_name},
                )

            if tag_result.get("auto_tag"):
                session.run(
                    "MERGE (t:Tag {name: $name}) SET t.is_auto = true",
                    {"name": tag_result["auto_tag"]},
                )

            for rid in report_ids:
                session.run(
                    """
                    MATCH (r:Report {id: $rid})
                    MATCH (c:Cluster {label: $label})
                    MERGE (r)-[:BELONGS_TO]->(c)
                    """,
                    {"rid": rid, "label": primary_tag},
                )
                for tag_name in tag_result["tags"]:
                    session.run(
                        """
                        MATCH (r:Report {id: $rid})
                        MATCH (t:Tag {name: $tag})
                        MERGE (r)-[:HAS_TAG]->(t)
                        """,
                        {"rid": rid, "tag": tag_name},
                    )

        clusters_created += 1

    with get_session() as session:
        session.run(
            """
            MATCH (c1:Cluster)<-[:BELONGS_TO]-(r:Report)-[:HAS_TAG]->(t:Tag)
                  <-[:HAS_TAG]-(r2:Report)-[:BELONGS_TO]->(c2:Cluster)
            WHERE c1 <> c2
            WITH c1, c2, count(DISTINCT t) AS shared WHERE shared >= 2
            MERGE (c1)-[:RELATED_TO {shared_tags: shared}]->(c2)
            """
        )

    logger.info(f"Topic model: created {clusters_created} clusters")
    return clusters_created
