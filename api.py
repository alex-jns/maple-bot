from contextlib import asynccontextmanager
from typing import Annotated, Literal
from pydantic import BaseModel, Field, StringConstraints
from fastapi import FastAPI, HTTPException
from database import get_party_queue_status, remove_party_queue_entry, get_player_profile, initialize_player_database, save_player_profile, get_exp_to_next, get_total_exp_to_reach, update_player_level, add_party_queue_entry

# Set up the database before the API accepts requests
@asynccontextmanager
async def lifespan(app: FastAPI):

    # Create the player profile table if it's missing
    initialize_player_database()

    # The API can start accepting requests here
    yield

app = FastAPI(title="MapleStory Classic World Helper API", lifespan=lifespan)

# Look up a saved profile by its Discord user ID
@app.get("/profiles/{user_id}")
def read_profile(user_id: int):

    # FastAPI takes the user ID from the URL and passes it here
    profile = get_player_profile(user_id)

    # A missing profile gets a 404 so the bot can prompt the player to create one
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")

    # FastAPI converts the dictionary to JSON for the caller
    return profile

# Return the two EXP values for one character level
@app.get("/levels/{level}/exp")
def read_level_exp(level: int):
    # Look up the total EXP needed to reach this level from level 1
    total_exp = get_total_exp_to_reach(level)

    # None means the level is missing, while 0 is valid for level 1
    if total_exp is None:
        raise HTTPException(status_code=404, detail="Level not found")

    # At level 100 there is no next level, so this value is None
    exp_to_next = get_exp_to_next(level)

    return {
        "total_exp_to_reach": total_exp,
        "exp_to_next": exp_to_next,
    }

# Describe the JSON fields the bot sends when saving a profile
class ProfileInput(BaseModel):
    # Accept levels from 1 through 100, including both endpoints
    level: int = Field(ge=1, le=100)

    # Trim surrounding spaces and reject a class name that is still empty
    character_class: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1)
    ]

# A successful save returns 204, which means the response has no body
@app.put("/profiles/{user_id}", status_code=204)
def write_profile(user_id: int, profile: ProfileInput):
    # The database helper creates the profile or updates the existing one
    save_player_profile(user_id, profile.level, profile.character_class)

# Describe the JSON body sent when training ends with a level-up
class LevelUpdate(BaseModel):
    # The starting values let us check whether the profile still matches
    starting_level: int = Field(ge=1, le=100)
    starting_class: str
    ending_level: int = Field(ge=1, le=100)


# Return 204 with an empty response when the new level is saved
@app.patch("/profiles/{user_id}/level", status_code=204)
def write_profile_level(user_id: int, change: LevelUpdate):

    # Training can only increase the saved level
    if change.ending_level <= change.starting_level:
        raise HTTPException(
            status_code=422,
            detail="Ending level must be higher than starting level.",
        )

    # Compare the old values and save the new level in one database operation
    updated = update_player_level(
        user_id=user_id,
        starting_level=change.starting_level,
        starting_class=change.starting_class,
        ending_level=change.ending_level,
    )

    # A conflict means the saved profile no longer matches the starting values
    if not updated:
        raise HTTPException(status_code=409, detail="Profile no longer matches.")

# Describe what the bot sends when a player joins
class PartyJoinInput(BaseModel):
    server_id: int = Field(gt=0)
    user_id: int = Field(gt=0)

    # Literal means the API accepts only the values listed here
    world: Literal["windia", "zenith"]
    quest: Literal["moon_bunny", "kpq_bonus", "kpq_rush"]

# Each quest determines how many players are needed to form a party
PARTY_SIZES = {
    "moon_bunny": 3,
    "kpq_bonus": 4,
    "kpq_rush": 4,
}

# Returns 201 when someone joins the queue
@app.post("/party/queue", status_code=201)
def join_party_queue(entry: PartyJoinInput):
    # Use the quest's required size when adding the player and checking for a match
    matched_user_ids = add_party_queue_entry(
        server_id=entry.server_id,
        user_id=entry.user_id,
        world=entry.world,
        quest=entry.quest,
        party_size=PARTY_SIZES[entry.quest],
    )

    # None means the insert was skipped because the player is already waiting
    if matched_user_ids is None:
        raise HTTPException(status_code=409, detail="You are already in a party queue!")

    # An empty list tells Discord the player joined and is still waiting
    return {"matched_user_ids": matched_user_ids}

# Return 204 with an empty response after removing the queue entry
@app.delete("/party/queue/{server_id}/{user_id}", status_code=204)
def leave_party_queue(server_id: int, user_id: int):
    removed = remove_party_queue_entry(server_id, user_id)

    # A 404 tells the bot the player has no waiting entry here
    if not removed:
        raise HTTPException(status_code=404, detail="You are not in a party queue!")

# Return 200 OK unless it's not here (then it's 404)
@app.get("/party/queue/{server_id}/{user_id}")
def read_party_queue_status(server_id: int, user_id: int):

    # A missing entry means the player is not currently waiting
    status = get_party_queue_status(server_id, user_id)
    
    if status is None:
        raise HTTPException(status_code=404, detail="You are not in a party queue!")

    return status
