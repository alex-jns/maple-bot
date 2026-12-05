import discord
import httpx
from discord import app_commands

from api_client import join_party_queue, leave_party_queue, get_party_status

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

# Defines what happens when /party join is called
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
        result = await join_party_queue(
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

    # A duplicate join gets a private explanation
    if result is None:
        await interaction.edit_original_response(
            content="You're already in a party queue in this server!"
        )
        return

    matched_user_ids = result["matched_user_ids"]

    # The joining player may still be waiting if an older group filled first
    if interaction.user.id in matched_user_ids:
        message = "Your party is ready! Check the announcement in this channel."
    else:
        message = f"You joined the **{world.name} · {quest.name}** queue!"

    # Update the private reply before posting a separate public announcement
    await interaction.edit_original_response(content=message)

    # Only announce a party when the API returns a full group
    if matched_user_ids:
        # Turn the Discord user IDs into mentions so the players can be notified
        mentions = [f"<@{user_id}>" for user_id in matched_user_ids]
        players = ", ".join(mentions)
        # The first player in join order is the suggested leader
        leader = mentions[0]

        await interaction.followup.send(
            f"**Party found for {world.name} · {quest.name}!**\n"
            f"Players: {players}\n"
            f"Suggested leader: {leader}",
            ephemeral=False,
            allowed_mentions=discord.AllowedMentions(
                users=True, roles=False, everyone=False
            ),
        )

# Defines what happens when /party leave is called
@party.command(name="leave", description="Leave your party quest queue.")
async def leave(interaction: discord.Interaction):

    # The command uses the current server and the person who ran it
    server_id = interaction.guild_id

    # Checks if the command is sent in a Discord server (not a private message)
    if server_id is None:
        await interaction.response.send_message(
            "Use /party leave in a Discord server.",
            ephemeral=True,
        )
        return

    # Acknowledge the command privately while the API works (thinking...)
    await interaction.response.defer(ephemeral=True, thinking=True)

    # Attempts to leave queue
    try:
        removed = await leave_party_queue(server_id, interaction.user.id)
    except httpx.HTTPError:
        await interaction.edit_original_response(
            content="I couldn't leave the queue right now. Try /party leave again in a moment!"
        )
        return

    if removed:
        message = "You left the party queue!"
    else:
        message = "You're not in a party queue in this server!"

    await interaction.edit_original_response(content=message)

# Defines what happens when /party status is called
@party.command(name="status", description="Check your party quest queue.")
async def status(interaction: discord.Interaction):

    # Get the server id
    server_id = interaction.guild_id

    # If no server id, wasn't sent in a server (private message)
    if server_id is None:
        await interaction.response.send_message(
            "Use /party status in a Discord server!",
            ephemeral=True,
        )
        return

    # Keep the queue status private while the API works
    await interaction.response.defer(ephemeral=True, thinking=True)

    # Get the status
    try:
        queue_status = await get_party_status(server_id, interaction.user.id)
    except httpx.HTTPError:
        await interaction.edit_original_response(
            content="I couldn't check your queue right now. Try /party status again in a moment!"
        )
        return

    # If no status: not in queue
    if queue_status is None:
        await interaction.edit_original_response(
            content="You're not in a party queue. Use /party join to get started!"
        )
        return

    # Show readable names in place of the values stored in SQLite
    quest_names = {
        "moon_bunny": "Moon Bunny's Rice Cake",
        "kpq_bonus": "Kerning Party Quest (Bonus)",
        "kpq_rush": "Kerning Party Quest (Rush)",
        "fhpq": "Forgotten Hollow Party Quest",
    }
    
    world = queue_status["world"].title()
    quest = quest_names.get(queue_status["quest"], queue_status["quest"])
    waiting = queue_status["waiting"]

    await interaction.edit_original_response(
        content=f"**{world} · {quest}**\nPlayers waiting, including you: **{waiting}**"
    )
