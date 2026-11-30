from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from database import get_player_profile, initialize_player_database

# Lifespan runs the database setup once the API starts
@asynccontextmanager
async def lifespan(app: FastAPI):

    # Create the player profile table if it's missing
    initialize_player_database()

    # The API can start accepting requests here
    yield

app = FastAPI(title="MapleStory Classic World Helper API", lifespan=lifespan)

# Connects an incoming get request to read_profile()
@app.get("/profiles/{user_id}")
def read_profile(user_id: int):

    # FastAPI takes the user ID from the URL and passes it here
    profile = get_player_profile(user_id)

    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")

    # FastAPI converts the dictionary to JSON for the caller
    return profile