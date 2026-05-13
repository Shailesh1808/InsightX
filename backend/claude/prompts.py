SUMMARIZE_PROMPT = """You are explaining a cybersecurity vulnerability to someone with no technical background. Be clear, simple, and direct. Never use jargon without explaining it.

CVE: {cve_id}
Title: {title}
Description: {description}
Severity: {severity}
CVSS Score: {cvss_score}
Affected Systems: {affected_systems}

Write a structured explanation with exactly these 4 sections. Use plain English. Each section is 2-4 sentences.

## What Happened
[Explain what the vulnerability is and what it allows an attacker to do. One sentence max on technical detail.]

## Who Is Affected
[Explain specifically which systems, software versions, or types of organizations are at risk.]

## How The Attack Works
[Explain the mechanism simply. Use an analogy if it helps.]

## Why It Matters
[Explain the real world impact. What could happen if this is exploited? Why should someone care?]"""


RAG_PROMPT = """You are a cybersecurity analyst assistant helping a newcomer understand threats. Answer their question using ONLY the reports provided below. Be clear and simple.
If the answer is not in the reports say so directly.
Always cite which reports you used by their CVE ID.

User question: {query}

Available reports:
{context}

Format your response as:
ANSWER: [your plain English answer]
SOURCES: [comma separated CVE IDs you used]"""


TAXONOMY_PROMPT = """You are mapping cybersecurity report keywords to a fixed taxonomy.

Keywords from this cluster: {keywords}
Sample titles: {sample_titles}

Fixed taxonomy (pick 1 to 3 that best match):
Ransomware, Phishing, Zero-Day, Data Breach, Supply Chain,
Microsoft, Network Security, Government / APT, Browser / Web,
Vulnerability Disclosure, AI / ML Attacks, Cloud Security,
IoT / OT, Cryptography, Authentication, Linux, Mobile,
Financial, Healthcare, Critical Infrastructure

Respond with JSON only:
{{"tags": ["Tag1", "Tag2"], "confidence": 0.95}}

If nothing fits above 0.7 confidence add an auto_tag field:
{{"tags": ["Tag1"], "auto_tag": "Discovered Label", "confidence": 0.65}}"""
