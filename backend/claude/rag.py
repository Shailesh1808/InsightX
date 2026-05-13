import re
import logging
from ml.embedder import embed_text
from database.neo4j import get_session
from claude.prompts import RAG_PROMPT
from claude.summarizer import get_client

logger = logging.getLogger(__name__)


def search(query: str) -> dict:
    client = get_client()

    embedding = embed_text(query)

    with get_session() as session:
        try:
            result = session.run(
                """
                CALL db.index.vector.queryNodes('report_embeddings', 8, $embedding)
                YIELD node, score
                WHERE score > 0.6
                RETURN node.cve_id AS cve_id, node.title AS title,
                       node.description AS description, node.severity AS severity,
                       node.cvss_score AS cvss_score, score
                """,
                {"embedding": embedding},
            )
            hits = [dict(rec) for rec in result]
        except Exception as e:
            logger.error(f"RAG vector search failed: {e}")
            hits = []

    if not hits:
        return {
            "answer": "No relevant reports found for your query in the current database.",
            "sources": [],
        }

    context_parts = []
    for h in hits:
        context_parts.append(
            f"CVE: {h['cve_id']}\nTitle: {h['title']}\n"
            f"Severity: {h['severity']} (CVSS {h['cvss_score']})\n"
            f"Description: {(h['description'] or '')[:400]}\n"
        )
    context = "\n---\n".join(context_parts)

    if client is None:
        return {
            "answer": f"Found {len(hits)} relevant reports. AI summarization is not configured — add your ANTHROPIC_API_KEY to enable it.",
            "sources": [h["cve_id"] for h in hits],
        }

    try:
        prompt = RAG_PROMPT.format(query=query, context=context)
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=800,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text

        answer = ""
        sources = []
        answer_match = re.search(r"ANSWER:\s*(.*?)(?=SOURCES:|$)", text, re.DOTALL)
        if answer_match:
            answer = answer_match.group(1).strip()

        sources_match = re.search(r"SOURCES:\s*(.*?)$", text, re.DOTALL)
        if sources_match:
            raw_sources = sources_match.group(1).strip()
            sources = [s.strip() for s in re.split(r"[,\n]", raw_sources) if s.strip().startswith("CVE-")]

        if not answer:
            answer = text

        return {"answer": answer, "sources": sources, "hit_count": len(hits)}
    except Exception as e:
        logger.error(f"RAG Claude call failed: {e}")
        return {
            "answer": "Search is temporarily unavailable. Please try again.",
            "sources": [],
        }
