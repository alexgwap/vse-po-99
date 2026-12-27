def fields(obj):
    return {col.name: getattr(obj, col.name) for col in obj.__table__.columns}
