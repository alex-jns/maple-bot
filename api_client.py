import httpx

# The API runs locally beside the bot
API_BASE_URL = "http://127.0.0.1:8000"

# Fetch a profile or return None if the player has never saved one
async def get_profile(user_id: int) -> dict | None:

    # Ask the API for this user's profile while letting the bot do other work
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=2.0) as client:
        response = await client.get(f"/profiles/{user_id}")

    # A 404 means the player hasn't saved a profile yet
    if response.status_code == 404:
        return None

    # Let the caller know if another kind of error occurred
    response.raise_for_status()

    # Convert the JSON response into a Python dictionary
    return response.json()

# Send a profile to the API for creation or update
async def put_profile(user_id: int, level: int, character_class: str) -> None:
    # Send the chosen level and class as JSON
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=2.0) as client:
        response = await client.put(
            f"/profiles/{user_id}",
            json={"level": level, "character_class": character_class},
        )

    # Let the Discord command handle a failed save
    response.raise_for_status()

# Fetch the EXP needed to reach the next level given a level
async def get_level_exp(level: int) -> dict:
    
    # Ask the API for the EXP values for this level
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=2.0) as client:
        response = await client.get(f"/levels/{level}/exp")

    # Let the Discord command handle a failed lookup
    response.raise_for_status()
    return response.json()