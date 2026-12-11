"""FastAPI 待办事项管理应用入口。"""

from __future__ import annotations

import itertools
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from schemas import TodoCreate, TodoResponse, TodoUpdate


# ---------------------------------------------------------------------------
# 内存存储
# ---------------------------------------------------------------------------

_store: list[TodoResponse] = []
_id_counter = itertools.count(1)

# 优先级权重：数值越小越靠前
_PRIORITY_ORDER = {"高": 0, "中": 1, "低": 2}


def _utc_now() -> datetime:
    """返回当前 UTC 时间（timezone-aware）。"""
    return datetime.now(timezone.utc)


def _find_todo(todo_id: int) -> TodoResponse | None:
    """按 id 线性查找，未找到返回 None。"""
    return next((t for t in _store if t.id == todo_id), None)


def _sorted_todos() -> list[TodoResponse]:
    """按 高→中→低 排序，同级按 created_at 升序（先创建的在前）。"""
    return sorted(_store, key=lambda t: (_PRIORITY_ORDER[t.priority], t.created_at))


# ---------------------------------------------------------------------------
# FastAPI 应用
# ---------------------------------------------------------------------------

app = FastAPI(
    title="TodoApp",
    description="学习用的待办事项管理应用（FastAPI + Pydantic v2 + 内存存储）",
    version="0.1.0",
)

# Jinja2Templates 用于挂载前端单页应用
_templates_dir = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(_templates_dir))


# ---------------------------------------------------------------------------
# API 路由
# ---------------------------------------------------------------------------

@app.get("/todos", response_model=dict, summary="获取所有待办")
async def list_todos() -> dict:
    """返回 {"todos": [...]} 格式的全部待办列表，按 高→中→低 排序。"""
    return {"todos": _sorted_todos()}


@app.post("/todos", response_model=TodoResponse, status_code=201, summary="新增待办")
async def create_todo(payload: TodoCreate) -> TodoResponse:
    """根据请求体创建新的待办事项。"""
    todo = TodoResponse(
        id=next(_id_counter),
        title=payload.title,
        is_completed=False,
        priority=payload.priority,
        created_at=_utc_now(),
    )
    _store.append(todo)
    return todo


@app.put("/todos/{todo_id}", response_model=TodoResponse, summary="更新待办")
async def update_todo(todo_id: int, payload: TodoUpdate) -> TodoResponse:
    """按 id 更新待办字段。资源不存在时返回 404。"""
    todo = _find_todo(todo_id)
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(todo, field, value)
    return todo


# ---------------------------------------------------------------------------
# 页面路由（放在 API 路由之后，避免抢占 /todos 等 API 路径）
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    """返回前端单页应用。"""
    return templates.TemplateResponse(request=request, name="index.html")
