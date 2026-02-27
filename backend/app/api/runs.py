from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.ids import new_id
from app.db import get_db
from app.models import Pipeline, PipelineVersion, Run, RunLog, RunNode
from app.schemas.run import RetryRunRequest, TriggerRunRequest

router = APIRouter(tags=["runs"])


def success(request: Request, data: dict):
    return {
        "requestId": request.state.request_id,
        "traceId": request.state.trace_id,
        "data": data,
    }


@router.post("/runs", status_code=status.HTTP_201_CREATED)
def trigger_run(payload: TriggerRunRequest, request: Request, db: Session = Depends(get_db)):
    pipeline = db.get(Pipeline, payload.pipelineId)
    if pipeline and pipeline.deleted_at is not None:
        pipeline = None
    if not pipeline:
        raise HTTPException(status_code=404, detail="PIPELINE_NOT_FOUND")

    version_payload = db.scalar(
        select(PipelineVersion).where(
            PipelineVersion.pipeline_id == payload.pipelineId,
            PipelineVersion.version == payload.version,
        )
    )
    if version_payload is None:
        raise HTTPException(status_code=404, detail="VERSION_NOT_FOUND")

    existing_run = db.scalar(
        select(Run).where(
            Run.pipeline_id == payload.pipelineId,
            Run.version == payload.version,
            Run.execution_id == payload.executionId,
        )
    )
    if existing_run is not None:
        return success(
            request,
            {
                "runId": existing_run.run_id,
                "status": existing_run.status,
                "pipelineId": existing_run.pipeline_id,
                "version": existing_run.version,
                "createdAt": existing_run.created_at,
            },
        )

    run_id = new_id("run")
    node_runs = [
        {
            "nodeId": node.get("id"),
            "status": "pending",
            "attempt": 0,
            "startedAt": None,
            "finishedAt": None,
            "error": None,
        }
        for node in version_payload.dsl.get("nodes", [])
    ]
    run = Run(
        run_id=run_id,
        pipeline_id=payload.pipelineId,
        version=payload.version,
        status="queued",
        input_payload=payload.input,
        execution_id=payload.executionId,
    )
    db.add(run)
    db.flush()

    for node in node_runs:
        db.add(
            RunNode(
                run_id=run_id,
                node_id=node["nodeId"],
                status=node["status"],
                attempt=node["attempt"],
                started_at=node["startedAt"],
                finished_at=node["finishedAt"],
                error=node["error"],
            )
        )

    db.add(
        RunLog(
            run_id=run_id,
            node_id="system",
            timestamp=datetime.now(timezone.utc),
            level="INFO",
            message="run queued",
            trace_id=request.state.trace_id,
            payload=None,
        )
    )
    db.commit()

    return success(
        request,
        {
            "runId": run_id,
            "status": run.status,
            "pipelineId": run.pipeline_id,
            "version": run.version,
            "createdAt": run.created_at,
        },
    )


@router.get("/runs")
def list_runs(
    request: Request,
    pipelineId: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(Run).order_by(Run.created_at.desc())
    if pipelineId:
        stmt = stmt.where(Run.pipeline_id == pipelineId)
    if status_filter:
        stmt = stmt.where(Run.status == status_filter)

    runs = db.execute(stmt).scalars().all()

    total = len(runs)
    start = (page - 1) * pageSize
    paged = runs[start : start + pageSize]
    return success(
        request,
        {
            "items": [
                {
                    "runId": run.run_id,
                    "pipelineId": run.pipeline_id,
                    "version": run.version,
                    "status": run.status,
                    "createdAt": run.created_at,
                }
                for run in paged
            ],
            "page": page,
            "pageSize": pageSize,
            "total": total,
        },
    )


@router.get("/runs/{run_id}")
def get_run(run_id: str, request: Request, db: Session = Depends(get_db)):
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="RUN_NOT_FOUND")

    node_rows = db.execute(select(RunNode).where(RunNode.run_id == run_id)).scalars().all()
    return success(
        request,
        {
            "runId": run.run_id,
            "status": run.status,
            "startedAt": run.started_at,
            "finishedAt": run.finished_at,
            "nodes": [
                {
                    "nodeId": node.node_id,
                    "status": node.status,
                    "attempt": node.attempt,
                    "startedAt": node.started_at,
                    "finishedAt": node.finished_at,
                    "error": node.error,
                }
                for node in node_rows
            ],
        },
    )


@router.get("/runs/{run_id}/nodes/{node_id}/logs")
def get_node_logs(
    run_id: str,
    node_id: str,
    request: Request,
    cursor: str | None = None,
    limit: int = Query(default=200, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="RUN_NOT_FOUND")

    entries_rows = db.execute(
        select(RunLog)
        .where(RunLog.run_id == run_id, RunLog.node_id == node_id)
        .order_by(RunLog.timestamp.desc())
        .limit(limit)
    ).scalars().all()
    entries = [
        {
            "timestamp": entry.timestamp,
            "level": entry.level,
            "message": entry.message,
            "traceId": entry.trace_id,
        }
        for entry in entries_rows
    ]
    return success(request, {"items": entries, "nextCursor": cursor})


@router.post("/runs/{run_id}/retry")
def retry_run(run_id: str, payload: RetryRunRequest, request: Request, db: Session = Depends(get_db)):
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="RUN_NOT_FOUND")

    run.status = "queued"
    run.started_at = None
    run.finished_at = None
    db.add(
        RunLog(
            run_id=run_id,
            node_id="system",
            timestamp=datetime.now(timezone.utc),
            level="INFO",
            message=f"retry requested with mode={payload.mode}",
            trace_id=request.state.trace_id,
            payload=None,
        )
    )

    nodes = db.execute(select(RunNode).where(RunNode.run_id == run_id)).scalars().all()
    for node in nodes:
        if payload.mode == "failed_nodes":
            if node.status == "failed":
                node.status = "pending"
                node.attempt = 0
                node.error = None
        else:
            node.status = "pending"
            node.attempt = 0
            node.error = None
        node.started_at = None
        node.finished_at = None

    db.add(run)
    db.commit()

    return success(request, {"runId": run.run_id, "status": run.status, "mode": payload.mode})
