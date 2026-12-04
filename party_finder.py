import discord
import httpx
from discord import app_commands

from api_client import join_party_queue

# Group matchmaking commands under /party
party = app_commands.Group(
    name="party",
    description="Find a party for a MapleStory quest.",
)

# When selecting "join" after /party
@party.command(name="join", description="Join a party quest queue.")
@app_commands.choices(
    world=[
        app_commands.Choice(name="Windia", value="windia"),
        app_commands.Choice(name="Zenith", value="zenith"),
    ],
    quest=[
        app_commands.Choice(name="Moon Bunny's Rice Cake", value="moon_bunny"),
        app_commands.Choice(name="Kerning Party Quest (Bonus)", value="kpq_bonus"),
        app_commands.Choice(name="Kerning Party Quest (Rush)", value="kpq_rush"),
    ],
)

# Defines what happens with /party join is called
async def join(
    interaction: discord.Interaction,
    world: app_commands.Choice[str],
    quest: app_commands.Choice[str],
):

    # A queue belongs to a Discord server, so the command needs a server ID
    server_id = interaction.guild_id

    if server_id is None:
        await interaction.response.send_message(
            "Use /party join in a Discord server!",
            ephemeral=True,
        )
        return

    # Acknowledge the command with a private response while the API works
    await interaction.response.defer(ephemeral=True, thinking=True)

    # Attempt to join the party queue
    try:
        joined = await join_party_queue(
            server_id=server_id,
            user_id=interaction.user.id,
            world=world.value,
            quest=quest.value,
        )
    except httpx.HTTPError:
        await interaction.edit_original_response(
            content="I couldn't join the queue right now. Try /party join again in a moment!"
        )
        return

    # Use the display names in the player's confirmation
    if joined:
        message = f"You joined the **{world.name} · {quest.name}** queue!"
    else:
        message = "You're already in a party queue in this server!"

    # Edits the Discord message with the confirmation
    await interaction.edit_original_response(content=message)