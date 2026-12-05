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

# Return True for a saved level and False if the profile no longer matches
async def patch_profile_level(
    user_id: int,
    starting_level: int,
    starting_class: str,
    ending_level: int,
) -> bool:

    # Send the original profile values and the level we want to save
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=2.0) as client:
        response = await client.patch(
            f"/profiles/{user_id}/level",
            json={
                "starting_level": starting_level,
                "starting_class": starting_class,
                "ending_level": ending_level,
            },
        )

    # Let training finish even when the profile no longer matches
    if response.status_code == 409:
        return False

    # Let the command handle other failures and keep the session open
    response.raise_for_status()
    return True

# Sends a POST to the /party/queue endpoint
async def join_party_queue(
    server_id: int,
    user_id: int,
    world: str,
    quest: str,
) -> dict | None:
    
    # Send the player and their choices to the join endpoint
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=2.0) as client:
        response = await client.post(
            "/party/queue",
            json={
                "server_id": server_id,
                "user_id": user_id,
                "world": world,
                "quest": quest,
            },
        )

    # A 409 means the player already has a queue entry in this server
    if response.status_code == 409:
        return None

    # Let the Discord command handle any other request failure
    response.raise_for_status()

    # Read the list of matched Discord user IDs from the JSON response
    return response.json()

# Send a DELETE request to the /party/queue/{server_id}/{user_id} endpoint
async def leave_party_queue(server_id: int, user_id: int) -> bool:

    # Ask the API to remove this player's waiting entry
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=2.0) as client:
        response = await client.delete(f"/party/queue/{server_id}/{user_id}")

    # A missing entry is a normal outcome when trying to leave
    if response.status_code == 404:
        return False

    # Let the Discord command handle any other request failure
    response.raise_for_status()
    return True

# Sends a GET request to /party/queue/{server_id}/{user_id}
async def get_party_status(server_id: int, user_id: int) -> dict | None:

    # Ask the API for this player's current queue
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=2.0) as client:
        response = await client.get(f"/party/queue/{server_id}/{user_id}")

    if response.status_code == 404:
        return None

    response.raise_for_status()
    return response.json()
