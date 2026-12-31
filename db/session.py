from sqlmodel import create_engine, SQLModel, Session
from sqlalchemy import event
from sqlalchemy.engine import Engine

import db.models
from db.models.entities import (
    PACKAGE_STATE_INSERT_VALIDATION_TRIGGER_SQL,
    PACKAGE_STATE_TRANSITION_TRIGGER_SQL,
    PACKAGE_STATE_UPDATE_VALIDATION_TRIGGER_SQL,
)

DATABASE_URL = "sqlite:///database.sqlite"
engine = create_engine(DATABASE_URL, echo = True)

def init_db():
    SQLModel.metadata.create_all(engine)
    if engine.dialect.name != "sqlite":
        return

    with engine.begin() as connection:
        connection.exec_driver_sql(PACKAGE_STATE_TRANSITION_TRIGGER_SQL)
        connection.exec_driver_sql(PACKAGE_STATE_INSERT_VALIDATION_TRIGGER_SQL)
        connection.exec_driver_sql(PACKAGE_STATE_UPDATE_VALIDATION_TRIGGER_SQL)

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