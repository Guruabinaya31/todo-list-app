from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from . import models, schemas, crud
from .database import engine, Base, get_db
from .auth import create_access_token, authenticate_user
from datetime import timedelta
from .config import settings
from .deps import get_current_active_user

# Create database tables (use Alembic in production)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Todo FastAPI")

# --- CORS ---
origins = [
    "http://localhost:8081",  # Expo web
    "http://localhost:19006", # iOS simulator
    "http://10.0.2.2:19000",  # Android emulator
    "http://localhost:19000",  # Expo client
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # For development you can use ["*"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- AUTH ---
@app.post("/auth/register", response_model=schemas.UserOut)
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    if crud.get_user_by_username(db, user_in.username):
        raise HTTPException(status_code=400, detail="Username already registered")
    if crud.get_user_by_email(db, user_in.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    user = crud.create_user(db, user_in)
    return user

@app.post("/auth/login", response_model=schemas.Token)
def login(form_data: schemas.UserCreate | dict, db: Session = Depends(get_db)):
    username = form_data.get("username") if isinstance(form_data, dict) else form_data.username
    password = form_data.get("password") if isinstance(form_data, dict) else form_data.password
    user = authenticate_user(db, username=username, password=password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# --- TODOS ---
@app.get("/todos", response_model=list[schemas.TodoOut])
def read_todos(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user=Depends(get_current_active_user)):
    todos = crud.get_todos_for_user(db, user_id=current_user.id, skip=skip, limit=limit)
    return todos

@app.post("/todos", response_model=schemas.TodoOut, status_code=201)
def create_todo(todo_in: schemas.TodoCreate, db: Session = Depends(get_db), current_user=Depends(get_current_active_user)):
    todo = crud.create_todo(db, todo_in, owner_id=current_user.id)
    return todo

@app.get("/todos/{todo_id}", response_model=schemas.TodoOut)
def get_todo(todo_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_active_user)):
    todo = crud.get_todo(db, todo_id)
    if not todo or todo.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo

@app.put("/todos/{todo_id}", response_model=schemas.TodoOut)
def update_todo(todo_id: int, todo_update: schemas.TodoUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_active_user)):
    todo = crud.get_todo(db, todo_id)
    if not todo or todo.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Todo not found")
    updates = todo_update.dict(exclude_unset=True)
    todo = crud.update_todo(db, todo, updates)
    return todo

@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_active_user)):
    todo = crud.get_todo(db, todo_id)
    if not todo or todo.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Todo not found")
    crud.delete_todo(db, todo)
    return None
