
from fastapi import FastAPI, status, Query, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional
import json
from datetime import date

app = FastAPI(title="My FastAPI Application")
templates = Jinja2Templates(directory="templates")


# ─────────────────────────────────────────────
#  Pydantic Models for Todo
# ─────────────────────────────────────────────

class TodoCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    priority: Optional[str] = "medium"   # low | medium | high


class TodoUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    completed: Optional[bool] = None


# Home route
@app.get("/", tags=["main"], status_code=status.HTTP_200_OK)
def index():
    return {"msg": "Hello LPU"}

@app.get("/about", tags=["main"])
def about():
    return {"msg": "LPU is a better uni"}


@app.get("/todopage", tags=["todos"], response_class=HTMLResponse)
def todo_page(request: Request):
    """Serve the visual Todo List HTML page."""
    return templates.TemplateResponse("todos.html", {"request": request})


@app.get("/todos_raw", tags=["todos"])
def todos_raw():
    """Return todos dict keyed by ID — used by the frontend UI."""
    return load_todos()


@app.get("/post/{id}")
def index_view(id: int):
    return {"id": id}



@app.post("/", tags=["main"])
def index_post_view(data: str):
    return {"msg": data}


@app.get("/view")
def view():
    data = load_data()
    return data


@app.get("/student/{student_id}")
def student_view(student_id: str):
    data = load_data()

    if student_id not in data:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return data[student_id]


@app.get("/sort")
def sort_patients(
    sort_by: str = Query(..., description="Sort by: height, weight, bmi"),
    order: str = Query("asc", description="asc or desc")
):
    valid_fields = ["height", "weight", "bmi"]

    if sort_by not in valid_fields:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid field. Choose from {valid_fields}"
        )

    if order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400,
            detail="Order must be 'asc' or 'desc'"
        )

    data = load_data()
    sorted_data = sorted(
        data.values(),
        key=lambda x: x[sort_by],
        reverse=(order == "desc")
    )
    return sorted_data


# ─────────────────────────────────────────────
#  Helper Functions
# ─────────────────────────────────────────────

def load_data():
    with open("students.json", "r") as f:
        return json.load(f)


def load_todos():
    with open("todos.json", "r") as f:
        return json.load(f)


def save_todos(data: dict):
    with open("todos.json", "w") as f:
        json.dump(data, f, indent=4)


def next_todo_id(data: dict) -> str:
    if not data:
        return "1"
    return str(max(int(k) for k in data.keys()) + 1)


# ─────────────────────────────────────────────
#  TODO Endpoints
# ─────────────────────────────────────────────

@app.get("/todos", tags=["todos"])
def get_all_todos(
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    priority: Optional[str] = Query(None, description="Filter by priority: low, medium, high")
):
    """List all todos. Optionally filter by completed=true/false or priority."""
    data = load_todos()
    todos = list(data.values())

    if completed is not None:
        todos = [t for t in todos if t["completed"] == completed]

    if priority is not None:
        valid = ["low", "medium", "high"]
        if priority not in valid:
            raise HTTPException(status_code=400, detail=f"Priority must be one of {valid}")
        todos = [t for t in todos if t["priority"] == priority]

    return {"total": len(todos), "todos": todos}


@app.get("/todos/{todo_id}", tags=["todos"])
def get_todo(todo_id: str):
    """Get a single todo by its ID."""
    data = load_todos()
    if todo_id not in data:
        raise HTTPException(status_code=404, detail=f"Todo with id '{todo_id}' not found")
    return data[todo_id]


@app.post("/todos", tags=["todos"], status_code=status.HTTP_201_CREATED)
def create_todo(todo: TodoCreate):
    """Create a new todo item."""
    valid_priorities = ["low", "medium", "high"]
    if todo.priority not in valid_priorities:
        raise HTTPException(status_code=400, detail=f"Priority must be one of {valid_priorities}")

    data = load_todos()
    new_id = next_todo_id(data)

    data[new_id] = {
        "title": todo.title,
        "description": todo.description,
        "completed": False,
        "priority": todo.priority,
        "created_at": str(date.today())
    }

    save_todos(data)
    return {"msg": "Todo created successfully", "id": new_id, "todo": data[new_id]}


@app.put("/todos/{todo_id}", tags=["todos"])
def update_todo(todo_id: str, updates: TodoUpdate):
    """Update any field of an existing todo."""
    data = load_todos()
    if todo_id not in data:
        raise HTTPException(status_code=404, detail=f"Todo with id '{todo_id}' not found")

    todo = data[todo_id]

    if updates.title is not None:
        todo["title"] = updates.title
    if updates.description is not None:
        todo["description"] = updates.description
    if updates.priority is not None:
        valid_priorities = ["low", "medium", "high"]
        if updates.priority not in valid_priorities:
            raise HTTPException(status_code=400, detail=f"Priority must be one of {valid_priorities}")
        todo["priority"] = updates.priority
    if updates.completed is not None:
        todo["completed"] = updates.completed

    data[todo_id] = todo
    save_todos(data)
    return {"msg": "Todo updated successfully", "todo": todo}


@app.patch("/todos/{todo_id}/complete", tags=["todos"])
def mark_complete(todo_id: str):
    """Mark a todo as completed."""
    data = load_todos()
    if todo_id not in data:
        raise HTTPException(status_code=404, detail=f"Todo with id '{todo_id}' not found")
    data[todo_id]["completed"] = True
    save_todos(data)
    return {"msg": f"Todo '{todo_id}' marked as completed", "todo": data[todo_id]}


@app.patch("/todos/{todo_id}/incomplete", tags=["todos"])
def mark_incomplete(todo_id: str):
    """Mark a todo as incomplete."""
    data = load_todos()
    if todo_id not in data:
        raise HTTPException(status_code=404, detail=f"Todo with id '{todo_id}' not found")
    data[todo_id]["completed"] = False
    save_todos(data)
    return {"msg": f"Todo '{todo_id}' marked as incomplete", "todo": data[todo_id]}


@app.delete("/todos/{todo_id}", tags=["todos"], status_code=status.HTTP_200_OK)
def delete_todo(todo_id: str):
    """Delete a todo by ID."""
    data = load_todos()
    if todo_id not in data:
        raise HTTPException(status_code=404, detail=f"Todo with id '{todo_id}' not found")
    deleted = data.pop(todo_id)
    save_todos(data)
    return {"msg": f"Todo '{todo_id}' deleted successfully", "deleted_todo": deleted}
