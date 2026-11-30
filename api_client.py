import httpx

API_BASE_URL = "http://127.0.0.1:8000"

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