from pathlib import Path
from sqlalchemy import Column, Integer, MetaData, Table, create_engine, select

# Find the app's database beside this file
database_path = Path(__file__).resolve().parent / "database.db"

# Create one engine that other modules can use to connect
# Keep it read-only while we're only looking up EXP values
engine = create_engine(f"sqlite:///{database_path.as_uri()}?mode=ro&uri=true")

# Describe the existing table so SQLAlchemy knows its column names.
level_exp = Table(
    "level_exp",
    MetaData(),
    Column("level", Integer, primary_key=True),
    Column("exp_to_next", Integer),
    Column("total_exp_to_reach", Integer, nullable=False),
)

# Fetches the total EXP to reach a certain level (returns int or none)
def get_total_exp_to_reach(level: int) -> int | None:

    # Select the EXP total for the requested level.
    query = select(level_exp.c.total_exp_to_reach).where(
        level_exp.c.level == level
    )

    # Return the EXP number, or None if the level is missing.
    with engine.connect() as connection:
        return connection.execute(query).scalar_one_or_none()