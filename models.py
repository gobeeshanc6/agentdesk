from pydantic import BaseModel


class WidgetChatRequest(BaseModel):
    message: str
    visitor_id: str
    thread_id: str | None = None


class WidgetChatResponse(BaseModel):
    response: str
    thread_id: str
    intent: str | None = None


class WidgetConfigResponse(BaseModel):
    color: str = "#6366f1"
    position: str = "right"
    greeting: str = "Hi! How can I help you today?"
    quick_replies: list[str] = []
    powered_by: bool = True
    business_name: str = ""


class ConversationMessage(BaseModel):
    role: str
    content: str
    time: str | None = None


class ConversationThread(BaseModel):
    id: str
    messages: list[ConversationMessage]
    created_at: str


class HistoryResponse(BaseModel):
    conversations: list[ConversationThread]


class ScrapeRequest(BaseModel):
    url: str
    business_type: str = ""


class ScrapeResponse(BaseModel):
    preview_id: str
    business_name: str
    summary: dict
    sample_questions: list[str]


class PreviewChatRequest(BaseModel):
    message: str
    thread: list[dict] = []


class PreviewChatResponse(BaseModel):
    response: str
    intent: str | None = None


class PreviewUpdateRequest(BaseModel):
    business_name: str | None = None
    hours: str | None = None
    extra_info: str | None = None
    tone: str | None = None
    response_length: str | None = None
    escalation_sensitivity: str | None = None
    greeting: str | None = None
    widget_colour: str | None = None
