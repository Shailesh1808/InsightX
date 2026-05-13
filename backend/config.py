import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    neo4j_uri: str = "bolt://neo4j:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "insightx"

    postgres_url: str = "postgresql://insightx:insightx@postgres:5432/insightx"

    anthropic_api_key: str = ""

    jwt_secret: str = "insightx-jwt-secret"
    jwt_expiry_hours: int = 24

    nvd_api_key: str = ""

    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_batch_size: int = 32
    embedding_dim: int = 384

    cluster_color_palette: list = [
        "#DC2626", "#2563EB", "#16A34A", "#D97706", "#0891B2",
        "#7C3AED", "#DB2777", "#059669", "#EA580C", "#4F46E5",
        "#0284C7", "#65A30D", "#DC2626", "#9333EA", "#0D9488",
    ]

    fixed_taxonomy_tags: list = [
        "Ransomware", "Phishing", "Zero-Day", "Data Breach", "Supply Chain",
        "Microsoft", "Network Security", "Government / APT", "Browser / Web",
        "Vulnerability Disclosure", "AI / ML Attacks", "Cloud Security",
        "IoT / OT", "Cryptography", "Authentication", "Linux", "Mobile",
        "Financial", "Healthcare", "Critical Infrastructure",
    ]

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


settings = Settings()
