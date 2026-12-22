from sqlmodel import create_engine, SQLModel, Session
from sqlalchemy import event
from sqlalchemy.engine import Engine

import db.models

DATABASE_URL = "sqlite:///database.sqlite"
engine = create_engine(DATABASE_URL, echo = True)

def init_db():
    SQLModel.metadata.create_all(engine)

def close_db():
    engine.dispose()

@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

def get_session():
    with Session(engine) as session:
        yield session