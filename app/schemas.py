from pydantic import BaseModel, Field


class SessionIn(BaseModel):
    tester_id: str
    task_id: str


class ClickIn(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    t_ms: int = Field(ge=0)


class Box(BaseModel):
    x: int
    y: int
    w: int
    h: int


class ClickOut(BaseModel):
    is_correct: bool
    is_early: bool
    box: Box | None
    step: int
    finished: bool
    success: bool


class FinishIn(BaseModel):
    t_ms: int = Field(ge=0)
    gave_up: bool


class SusForm(BaseModel):
    q1: int = Field(ge=1, le=5)
    q2: int = Field(ge=1, le=5)
    q3: int = Field(ge=1, le=5)
    q4: int = Field(ge=1, le=5)
    q5: int = Field(ge=1, le=5)
    q6: int = Field(ge=1, le=5)
    q7: int = Field(ge=1, le=5)
    q8: int = Field(ge=1, le=5)
    q9: int = Field(ge=1, le=5)
    q10: int = Field(ge=1, le=5)
