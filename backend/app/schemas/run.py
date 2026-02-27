from pydantic import BaseModel, Field


class TriggerRunRequest(BaseModel):
    pipelineId: str
    version: str
    input: dict = Field(default_factory=dict)
    executionId: str


class RetryRunRequest(BaseModel):
    mode: str = "failed_nodes"
