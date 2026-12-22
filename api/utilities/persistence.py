from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session


def commit_or_raise_integrity_error(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=400,
            detail="The request violates a foreign key or database constraint",
        ) from error
