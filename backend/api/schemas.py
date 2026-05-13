from __future__ import annotations
import ast
from typing import Optional, List
from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: str


class AuthResponse(BaseModel):
    access_token: str
    user: UserOut


class SummaryOut(BaseModel):
    what_happened: str = ""
    who_is_affected: str = ""
    how_attack_works: str = ""
    why_it_matters: str = ""


class ClusterOut(BaseModel):
    id: str
    label: str
    color: str


class ReportSummary(BaseModel):
    id: str
    cve_id: str
    title: str
    published_at: str
    cvss_score: float
    severity: str
    affected_systems: List[str]
    source_name: str
    tags: List[str]
    has_summary: bool


class ReportDetail(BaseModel):
    id: str
    cve_id: str
    title: str
    description: str
    published_at: str
    last_modified_at: str
    cvss_score: float
    cvss_version: str
    severity: str
    affected_systems: List[str]
    source_name: str
    source_url: str
    references: List[str]
    summary: Optional[SummaryOut]
    tags: List[str]
    cluster: Optional[ClusterOut]
    similar_reports: List[ReportSummary]


class ReportListResponse(BaseModel):
    reports: List[ReportSummary]
    total: int
    page: int
    pages: int


class SearchRequest(BaseModel):
    query: str


class SearchResponse(BaseModel):
    answer: str
    sources: List[ReportSummary]


class TagOut(BaseModel):
    name: str
    count: int
    is_auto: bool


class TagListResponse(BaseModel):
    tags: List[TagOut]


class TagPreferencesOut(BaseModel):
    preferred_tags: List[str]


class TagPreferencesIn(BaseModel):
    tags: List[str]


class GraphNode(BaseModel):
    id: str
    cve_id: str
    title: str
    severity: str
    cvss_score: float
    cluster_id: Optional[str]
    umap_x: Optional[float]
    umap_y: Optional[float]


class GraphEdge(BaseModel):
    source: str
    target: str
    score: float


class GraphResponse(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]


class PipelineRunOut(BaseModel):
    finished_at: Optional[str]
    status: str
    reports_fetched: int
    new_reports: int


class PipelineStatusResponse(BaseModel):
    last_run: Optional[PipelineRunOut]
    next_runs: List[str]


class PipelineTriggerResponse(BaseModel):
    message: str
    run_id: str


def parse_summary(summary_str: Optional[str]) -> Optional[SummaryOut]:
    if not summary_str:
        return None
    try:
        data = ast.literal_eval(summary_str)
        return SummaryOut(**data)
    except Exception:
        return SummaryOut(what_happened=summary_str)
