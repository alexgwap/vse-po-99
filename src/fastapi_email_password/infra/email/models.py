from pydantic import BaseModel, ConfigDict, Field

EmailAddress = str | list[str]


class Tag(BaseModel):
    name: str
    value: str


class AttachmentInput(BaseModel):
    filename: str | None = None
    content: str | None = None
    path: str | None = None
    content_type: str | None = None
    content_id: str | None = None


class SendEmailRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(alias="from")
    to: EmailAddress
    subject: str
    html: str | None = None
    text: str | None = None
    cc: EmailAddress | None = None
    bcc: EmailAddress | None = None
    reply_to: EmailAddress | None = None
    attachments: list[AttachmentInput] | None = None
    tags: list[Tag] | None = None
    headers: dict[str, str] | None = None
    scheduled_at: str | None = None


class SentEmail(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str


class Email(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    object: str | None = None
    message_id: str | None = None
    to: list[str] | None = None
    from_: str | None = Field(default=None, alias="from")
    created_at: str | None = None
    subject: str | None = None
    html: str | None = None
    text: str | None = None
    bcc: list[str] | None = None
    cc: list[str] | None = None
    reply_to: list[str] | None = None
    last_event: str | None = None


class EmailList(BaseModel):
    model_config = ConfigDict(extra="ignore")

    object: str | None = None
    has_more: bool = False
    data: list[Email] = Field(default_factory=list)


class UpdatedEmail(BaseModel):
    model_config = ConfigDict(extra="ignore")

    scheduled_at: str | None = None


class RetrievedAttachment(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    object: str | None = None
    filename: str | None = None
    content_type: str | None = None
    content_id: str | None = None
    content_disposition: str | None = None
    download_url: str | None = None
    expires_at: str | None = None
    size: int | None = None


class AttachmentList(BaseModel):
    model_config = ConfigDict(extra="ignore")

    object: str | None = None
    has_more: bool = False
    data: list[RetrievedAttachment] = Field(default_factory=list)
