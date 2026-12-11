from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import DateTime
import datetime


class Base(DeclarativeBase):
    type_annotation_map = {datetime.datetime: DateTime(timezone=True)}
