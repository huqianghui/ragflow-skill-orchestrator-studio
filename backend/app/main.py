from contextvars import ContextVar
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.api.health import router as health_router
from app.api.pipelines import router as pipelines_router
from app.api.runs import router as runs_router


trace_id_ctx: ContextVar[str] = ContextVar("trace_id", default="")


def _build_error_response(request_id: str, trace_id: str, code: str, message: str, details: list | None = None) -> dict:
    return {
        "requestId": request_id,
        "traceId": trace_id,
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
        },
    }


app = FastAPI(title="RAGFlow Skill Orchestrator API", version="0.1.0")


@app.middleware("http")
async def inject_trace_context(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-Id") or f"trace_{uuid4().hex[:12]}"
    request_id = f"req_{uuid4().hex[:12]}"
    trace_id_ctx.set(trace_id)
    request.state.trace_id = trace_id
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Trace-Id"] = trace_id
    response.headers["X-Request-Id"] = request_id
    return response


@app.exception_handler(ValueError)
async def handle_value_error(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=422,
        content=_build_error_response(
            request_id=request.state.request_id,
            trace_id=request.state.trace_id,
            code="PIPELINE_VALIDATION_FAILED",
            message=str(exc),
        ),
    )


@app.exception_handler(HTTPException)
async def handle_http_exception(request: Request, exc: HTTPException):
    detail = exc.detail
    code = detail if isinstance(detail, str) else "INTERNAL_ERROR"
    return JSONResponse(
        status_code=exc.status_code,
        content=_build_error_response(
            request_id=request.state.request_id,
            trace_id=request.state.trace_id,
            code=code,
            message=code,
        ),
    )


app.include_router(health_router, prefix="/api/v1")
app.include_router(pipelines_router, prefix="/api/v1")
app.include_router(runs_router, prefix="/api/v1")
