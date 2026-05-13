from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database.postgres import get_db
from database.models import UserTagPreference
from database.neo4j import get_session
from api.middleware import get_current_user
from api.schemas import TagListResponse, TagOut, TagPreferencesOut, TagPreferencesIn

router = APIRouter(prefix="/api/tags", tags=["tags"])


@router.get("", response_model=TagListResponse)
def list_tags(_user: dict = Depends(get_current_user)):
    with get_session() as session:
        result = session.run(
            """
            MATCH (t:Tag)
            OPTIONAL MATCH (r:Report)-[:HAS_TAG]->(t)
            RETURN t.name AS name, t.is_auto AS is_auto, count(r) AS cnt
            ORDER BY cnt DESC
            """
        )
        tags = [
            TagOut(name=rec["name"], count=rec["cnt"], is_auto=bool(rec["is_auto"]))
            for rec in result
        ]
    return TagListResponse(tags=tags)


@router.get("/preferences", response_model=TagPreferencesOut)
def get_preferences(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = db.query(UserTagPreference).filter(
        UserTagPreference.user_id == current_user["sub"]
    ).all()
    return TagPreferencesOut(preferred_tags=[p.tag_name for p in prefs])


@router.put("/preferences", response_model=TagPreferencesOut)
def set_preferences(
    body: TagPreferencesIn,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(UserTagPreference).filter(
        UserTagPreference.user_id == current_user["sub"]
    ).delete()

    for tag_name in body.tags:
        db.add(UserTagPreference(user_id=current_user["sub"], tag_name=tag_name))
    db.commit()

    return TagPreferencesOut(preferred_tags=body.tags)
