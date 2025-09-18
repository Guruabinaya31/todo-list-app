from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base 
from .config import settings

# Use pymysql if you prefer: mysql+pymysql://...
DATABASE_URL = "mysql+pymysql://root:Abinaya%40123@localhost:3306/todo_db"

engine = create_engine(DATABASE_URL, echo=True, future=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependency for FastAPI
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
