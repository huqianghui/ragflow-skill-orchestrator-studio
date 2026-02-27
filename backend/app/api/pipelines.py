from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.ids import new_id
from app.core.validation import validate_pipeline_dsl
from app.db import get_db
from app.models import Pipeline, PipelineVersion
from app.schemas.pipeline import CreatePipelineRequest, PublishVersionRequest, UpdateDraftRequest

router = APIRouter(tags=["pipelines"])


def success(request: Request, data: dict):
    return {
        "requestId": request.state.request_id,
        "traceId": request.state.trace_id,
        "data": data,
    }


@router.post("/pipelines", status_code=status.HTTP_201_CREATED)
def create_pipeline(payload: CreatePipelineRequest, request: Request, db: Session = Depends(get_db)):
    pipeline_id = new_id("pl")
    record = Pipeline(
        pipeline_id=pipeline_id,
        name=payload.name,
        description=payload.description,
        draft_dsl={
            "pipelineId": pipeline_id,
            "name": payload.name,
            "description": payload.description,
            "status": "draft",
            "nodes": [],
            "edges": [],
            "settings": {
                "retryPolicy": {"maxAttempts": 1, "backoffMs": 500},
                "timeoutMs": 300000,
                "failurePolicy": "fail_fast",
            },
        },
    )
    db.add(record)
    db.commit()
    return success(
        request,
        {
            "pipelineId": record.pipeline_id,
            "name": record.name,
            "status": "draft",
        },
    )


@router.get("/pipelines")
def list_pipelines(
    request: Request,
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(Pipeline).where(Pipeline.deleted_at.is_(None)).order_by(Pipeline.updated_at.desc())
    if keyword:
        stmt = stmt.where(func.lower(Pipeline.name).contains(keyword.lower()))

    items = db.execute(stmt).scalars().all()

    total = len(items)
    start = (page - 1) * pageSize
    paged = items[start : start + pageSize]
    data = {
        "items": [
            {
                "pipelineId": item.pipeline_id,
                "name": item.name,
                "description": item.description,
                "updatedAt": item.updated_at,
            }
            for item in paged
        ],
        "page": page,
        "pageSize": pageSize,
        "total": total,
    }
    return success(request, data)


@router.get("/pipelines/{pipeline_id}")
def get_pipeline(pipeline_id: str, request: Request, db: Session = Depends(get_db)):
    item = db.get(Pipeline, pipeline_id)
    if item and item.deleted_at is not None:
        item = None
    if not item:
        raise HTTPException(status_code=404, detail="PIPELINE_NOT_FOUND")
    return success(
        request,
        {
            "pipelineId": item.pipeline_id,
            "name": item.name,
            "description": item.description,
            "dsl": item.draft_dsl,
            "status": "draft",
            "createdAt": item.created_at,
            "updatedAt": item.updated_at,
        },
    )


@router.put("/pipelines/{pipeline_id}/draft")
def update_pipeline_draft(
    pipeline_id: str,
    payload: UpdateDraftRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    item = db.get(Pipeline, pipeline_id)
    if item and item.deleted_at is not None:
        item = None
    if not item:
        raise HTTPException(status_code=404, detail="PIPELINE_NOT_FOUND")

    dsl = payload.dsl
    dsl["pipelineId"] = pipeline_id
    errors = validate_pipeline_dsl(dsl)
    if errors:
        return {
            "requestId": request.state.request_id,
            "traceId": request.state.trace_id,
            "error": {
                "code": "PIPELINE_VALIDATION_FAILED",
                "message": "validation failed",
                "details": errors,
            },
        }

    item.draft_dsl = dsl
    item.updated_at = datetime.now(timezone.utc)
    db.add(item)
    db.commit()
    return success(request, {"pipelineId": pipeline_id, "status": "draft", "updatedAt": item.updated_at})


@router.delete("/pipelines/{pipeline_id}", status_code=status.HTTP_200_OK)
def delete_pipeline(pipeline_id: str, request: Request, db: Session = Depends(get_db)):
    item = db.get(Pipeline, pipeline_id)
    if item and item.deleted_at is not None:
        item = None
    if not item:
        raise HTTPException(status_code=404, detail="PIPELINE_NOT_FOUND")
    item.deleted_at = datetime.now(timezone.utc)
    item.updated_at = datetime.now(timezone.utc)
    db.add(item)
    db.commit()
    return success(request, {"pipelineId": pipeline_id, "deleted": True})


@router.post("/pipelines/{pipeline_id}/versions", status_code=status.HTTP_201_CREATED)
def publish_version(
    pipeline_id: str,
    payload: PublishVersionRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    item = db.get(Pipeline, pipeline_id)
    if item and item.deleted_at is not None:
        item = None
    if not item:
        raise HTTPException(status_code=404, detail="PIPELINE_NOT_FOUND")

    errors = validate_pipeline_dsl(item.draft_dsl)
    if errors:
        return {
            "requestId": request.state.request_id,
            "traceId": request.state.trace_id,
            "error": {
                "code": "PIPELINE_VALIDATION_FAILED",
                "message": "validation failed",
                "details": errors,
            },
        }

    version_count = db.scalar(select(func.count(PipelineVersion.id)).where(PipelineVersion.pipeline_id == pipeline_id)) or 0
    version = f"v{version_count + 1}"
    frozen_dsl = {**item.draft_dsl, "version": version, "status": "published"}
    version_record = PipelineVersion(
        pipeline_id=pipeline_id,
        version=version,
        dsl=frozen_dsl,
        publish_message=payload.publishMessage,
        published_at=datetime.now(timezone.utc),
    )
    item.updated_at = datetime.now(timezone.utc)
    db.add(version_record)
    db.add(item)
    db.commit()
    return success(
        request,
        {
            "version": version,
            "status": "published",
            "publishedAt": version_record.published_at,
        },
    )


@router.get("/pipelines/{pipeline_id}/versions")
def list_versions(pipeline_id: str, request: Request, db: Session = Depends(get_db)):
    item = db.get(Pipeline, pipeline_id)
    if item and item.deleted_at is not None:
        item = None
    if not item:
        raise HTTPException(status_code=404, detail="PIPELINE_NOT_FOUND")

    versions = db.execute(
        select(PipelineVersion)
        .where(PipelineVersion.pipeline_id == pipeline_id)
        .order_by(PipelineVersion.published_at.desc())
    ).scalars().all()

    data = {
        "items": [
            {
                "version": version.version,
                "publishedAt": version.published_at,
                "publishMessage": version.publish_message,
            }
            for version in versions
        ]
    }
    return success(request, data)


@router.get("/pipelines/{pipeline_id}/versions/{version}")
def get_version(pipeline_id: str, version: str, request: Request, db: Session = Depends(get_db)):
    item = db.get(Pipeline, pipeline_id)
    if item and item.deleted_at is not None:
        item = None
    if not item:
        raise HTTPException(status_code=404, detail="PIPELINE_NOT_FOUND")

    payload = db.scalar(
        select(PipelineVersion).where(
            PipelineVersion.pipeline_id == pipeline_id,
            PipelineVersion.version == version,
        )
    )
    if payload is None:
        raise HTTPException(status_code=404, detail="VERSION_NOT_FOUND")
    return success(
        request,
        {
            "dsl": payload.dsl,
            "version": payload.version,
            "publishedAt": payload.published_at,
            "publishMessage": payload.publish_message,
        },
    )
