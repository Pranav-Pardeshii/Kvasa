from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

DomainType = Literal["tech", "science", "psychology", "economics", "philosophy"]


class SourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str | None = Field(default=None, max_length=2048)
    title: str | None = Field(default=None, min_length=1, max_length=255)
    domain: DomainType = Field(default="tech")
    content_markdown: str | None = Field(default=None, max_length=100_000)

    @model_validator(mode="after")
    def validate_source_input(self) -> "SourceCreate":
        has_url = bool(self.url and self.url.strip())
        has_content = bool(self.content_markdown and self.content_markdown.strip())

        if not has_url and not has_content:
            raise ValueError("Either a valid public URL or raw markdown content must be provided.")

        if has_url:
            self.url = self.url.strip() if self.url else None

        if has_content:
            self.content_markdown = self.content_markdown.strip() if self.content_markdown else None
            if not self.title or not self.title.strip():
                raise ValueError("A title must be provided when submitting raw markdown content.")
            self.title = self.title.strip()

        return self


class SourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    url: str | None
    domain: str
    is_curated: bool
    created_at: datetime
    updated_at: datetime


class SourceDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    url: str | None
    domain: str
    content_markdown: str
    is_curated: bool
    created_at: datetime
    updated_at: datetime


class OffsetPagination(BaseModel):
    limit: int
    offset: int
    has_more: bool


class SourceListResponse(BaseModel):
    items: list[SourceResponse]
    pagination: OffsetPagination


class CuratedSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    domain: str
    content_markdown: str
    url: str | None
    is_curated: bool
    created_at: datetime
