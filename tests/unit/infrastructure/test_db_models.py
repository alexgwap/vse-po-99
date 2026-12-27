import pytest
from sqlalchemy import ForeignKey, create_engine
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,  # noqa: TC002 - SQLAlchemy reads these annotations
    Session,
    mapped_column,
    selectinload,
)

from vse_po_99.infrastructure.db.models.base import relationship
from vse_po_99.infrastructure.db.registry import Base

pytestmark = pytest.mark.unit


def test_project_relationships_use_lazy_raise():
    Base.registry.configure()
    violations = [
        f"{mapper.class_.__name__}.{relation.key}"
        for mapper in Base.registry.mappers
        for relation in mapper.relationships
        if relation.lazy != "raise"
    ]
    assert not violations


def test_relationship_requires_explicit_loading():
    class TestBase(DeclarativeBase):
        pass

    class Parent(TestBase):
        __tablename__ = "parents"
        id: Mapped[int] = mapped_column(primary_key=True)
        children: Mapped[list[Child]] = relationship("Child")

    class Child(TestBase):
        __tablename__ = "children"
        id: Mapped[int] = mapped_column(primary_key=True)
        parent_id: Mapped[int] = mapped_column(ForeignKey("parents.id"))

    engine = create_engine("sqlite://")
    try:
        TestBase.metadata.create_all(engine)
        with Session(engine) as db:
            db.add(Parent(id=1, children=[Child(id=1)]))
            db.commit()
        with Session(engine) as db:
            parent = db.get_one(Parent, 1)
            with pytest.raises(InvalidRequestError, match="lazy='raise'"):
                _ = parent.children
            parent = db.get_one(
                Parent,
                1,
                options=[selectinload(Parent.children)],
                populate_existing=True,
            )
            assert [child.id for child in parent.children] == [1]
    finally:
        engine.dispose()
