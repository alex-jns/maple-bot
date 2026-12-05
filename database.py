from pathlib import Path
from sqlalchemy import String, Column, Integer, MetaData, Table, func, create_engine, select, delete, update, UniqueConstraint
from sqlalchemy.dialects.sqlite import insert

# Find the app's database beside this file
project_dir = Path(__file__).resolve().parent
exp_path = project_dir / "classic_exp.db"
player_path = project_dir / "player_data.db"

# Open the EXP reference database in read-only mode
exp_engine = create_engine(f"sqlite:///{exp_path.as_uri()}?mode=ro&uri=true")

# Open the player database for reading and writing, creating it if needed
player_engine = create_engine(f"sqlite:///{player_path.as_uri()}?mode=rwc&uri=true")

# Describe the existing table so SQLAlchemy knows its column names
level_exp = Table(
    "level_exp",
    MetaData(),
    Column("level", Integer, primary_key=True),
    Column("exp_to_next", Integer),
    Column("total_exp_to_reach", Integer, nullable=False),
)

# Fetches the total EXP to reach a certain level (returns int or none)
def get_total_exp_to_reach(level: int) -> int | None:

    # Select the EXP total for the requested level
    query = select(level_exp.c.total_exp_to_reach).where(
        level_exp.c.level == level
    )

    # Return the EXP number, or None if the level is missing
    with exp_engine.connect() as connection:
        return connection.execute(query).scalar_one_or_none()

# Describe the table that stores profiles in player_data.db
player_profiles = Table(
    "player_profiles",
    MetaData(),
    Column("user_id", Integer, primary_key=True),
    Column("level", Integer, nullable=False),
    Column("character_class", String, nullable=False),
)

# Find out how much EXP is needed to reach the next level
def get_exp_to_next(level: int) -> int | None:

    query = select(level_exp.c.exp_to_next).where(level_exp.c.level == level)

    # Read the EXP value from the reference database
    with exp_engine.connect() as connection:
        return connection.execute(query).scalar_one_or_none()

# Create the player_data.db if it does not exist
def initialize_player_database() -> None:

    # Create the profile table if it is missing
    player_profiles.create(player_engine, checkfirst=True)

    # Create the queue table on API startup if it is missing
    party_queue.create(player_engine, checkfirst=True)

# When editing a profile, saves the information to the database (creates and updates)
def save_player_profile(user_id: int, level: int, character_class: str) -> None:

    # Prepare a new profile using the values the player chose
    new_profile = insert(player_profiles).values(
        user_id=user_id,
        level=level,
        character_class=character_class,
    )

    # If this user already has a profile, update its level and class
    save = new_profile.on_conflict_do_update(
        index_elements=[player_profiles.c.user_id],
        set_={"level": level, "character_class": character_class},
    )

    # Commit the change
    with player_engine.begin() as connection:
        connection.execute(save)

# Gets player info from the database (read)
def get_player_profile(user_id: int) -> dict | None:

    # Look up only the two values the training command needs
    query = select(
        player_profiles.c.level,
        player_profiles.c.character_class,
    ).where(player_profiles.c.user_id == user_id)

    # Mappings() lets you read the result by name (level, character_class)
    with player_engine.connect() as connection:
        row = connection.execute(query).mappings().one_or_none()

    # A player who hasn't set up a profile has no matching row
    if row is None:
        return None

    # Convert the row to a regular dictionary that the API can return as JSON
    return dict(row)

# On training session end, update the database (user profile)
def update_player_level(
    user_id: int,
    starting_level: int,
    starting_class: str,
    ending_level: int,
) -> bool:
    
    # Update the profile only if it still matches the session's starting profile
    statement = update(player_profiles).where(
        player_profiles.c.user_id == user_id,
        player_profiles.c.level == starting_level,
        player_profiles.c.character_class == starting_class,
    ).values(level=ending_level)

    # Commit the update and report whether it matched one profile
    with player_engine.begin() as connection:
        result = connection.execute(statement)
        return result.rowcount == 1

# Each row represents one player waiting for a party
party_queue = Table(
    "party_queue",
    MetaData(),

    # SQLite assigns an ID when a player joins, so we can sort by join order
    Column("id", Integer, primary_key=True),
    Column("server_id", Integer, nullable=False),   # This can help is players are on different servers
    Column("user_id", Integer, nullable=False),
    Column("world", String, nullable=False),        # Players on different worlds can't party together
    Column("quest", String, nullable=False),        # The actual name of the party quest

    # Allow one queue entry per player in each Discord server
    UniqueConstraint("server_id", "user_id"),
)

# Handles removing a player from the queue
def remove_party_queue_entry(server_id: int, user_id: int) -> bool:
    
    # Find this player's entry in this Discord server
    statement = delete(party_queue).where(
        party_queue.c.server_id == server_id,
        party_queue.c.user_id == user_id,
    )

    # True means one waiting entry was removed
    with player_engine.begin() as connection:
        result = connection.execute(statement)
        return result.rowcount == 1

# Finds out how many people are waiting in queue on a given world & server
def get_party_queue_status(server_id: int, user_id: int) -> dict | None:

    # Find the world and quest the player joined in this server
    entry_query = select(party_queue.c.world, party_queue.c.quest).where(
        party_queue.c.server_id == server_id,
        party_queue.c.user_id == user_id,
    )

    with player_engine.connect() as connection:
        entry = connection.execute(entry_query).mappings().one_or_none()

        if entry is None:
            return None

        # Count everyone waiting in this same server, world, and quest
        count_query = select(func.count()).select_from(party_queue).where(
            party_queue.c.server_id == server_id,
            party_queue.c.world == entry["world"],
            party_queue.c.quest == entry["quest"],
        )
        waiting = connection.execute(count_query).scalar_one()

    return {
        "world": entry["world"],
        "quest": entry["quest"],
        "waiting": waiting,
    }

# Adds a player to the party queue
def add_party_queue_entry(
    server_id: int,
    user_id: int,
    world: str,
    quest: str,
    party_size: int,
) -> list[int] | None:
    
    # A duplicate returns None and a player still waiting gets an empty list

    # Add one waiting entry and keep any entry the player already has
    entry = insert(party_queue).values(
        server_id=server_id,
        user_id=user_id,
        world=world,
        quest=quest,
    ).on_conflict_do_nothing(
        # If already queued, skip the insert
        index_elements=[party_queue.c.server_id, party_queue.c.user_id],
    )

    # Look for the oldest entries in this server, world, and quest
    oldest_entries = (
        select(party_queue.c.id, party_queue.c.user_id)
        .where(
            party_queue.c.server_id == server_id,
            party_queue.c.world == world,
            party_queue.c.quest == quest,
        )
        .order_by(party_queue.c.id)
        .limit(party_size) # Returns at most enough players to fill a party
    )

    # Write first so another join cannot claim the same players mid-match
    with player_engine.begin() as connection:

        result = connection.execute(entry)

        # The unique constraint skipped the insert if the player was already waiting
        if result.rowcount == 0:
            return None

        # Read up to a full party from the queue after inserting the new entry
        players = connection.execute(oldest_entries).all()

        # Keep the entries in the queue until there are enough players
        if len(players) < party_size:
            return []

        # Remove only the entries that formed this party
        entry_ids = [player.id for player in players]

        connection.execute(
            delete(party_queue).where(party_queue.c.id.in_(entry_ids))
        )

        # Return Discord user IDs so the bot can mention the matched players
        return [player.user_id for player in players]
