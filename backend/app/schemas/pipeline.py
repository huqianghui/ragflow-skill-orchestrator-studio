from pydantic import BaseModel, Field


class CreatePipelineRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)


class UpdateDraftRequest(BaseModel):
    dsl: dict


class PublishVersionRequest(BaseModel):
    publishMessage: str | None = None
