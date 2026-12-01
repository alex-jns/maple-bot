from contextlib import asynccontextmanager
from typing import Annotated
from pydantic import BaseModel, Field, StringConstraints
from fastapi import FastAPI, HTTPException
from database import get_player_profile, initialize_player_database, save_player_profile, get_exp_to_next, get_total_exp_to_reach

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
