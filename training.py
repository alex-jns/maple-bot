import discord
from discord import app_commands
from datetime import datetime, timezone

# Creates the training command group
training = app_commands.Group(
    name="training",
    description="Track MapleStory training sessions.",
)

# Keep one active session per Discord user ID.
active_sessions = {}

# Adds a start command to the training group
@training.command(name="start", description="Start a training session.")
async def start(
    interaction: discord.Interaction,
    area: str,
    level: int,
    exp: int,
    mesos: int,
):
    
    # Gets the user's id
    user_id = interaction.user.id

    # Check if user is mid-session before starting a new one
    if user_id in active_sessions:
        await interaction.response.send_message(
            "You already have an active training session.",
            ephemeral=True,
        )
        return

    # Save these values so /training end can look them up later
    active_sessions[user_id] = {
        "area": area,
        "level": level,
        "exp": exp,
        "mesos": mesos,
        "started_at": datetime.now(timezone.utc),
    }

    # Confirm what was saved in a private reply
    await interaction.response.send_message(
        f"Training area: {area}\n"
        f"Starting level: {level}\n"
        f"Starting EXP: {exp}\n"
        f"Starting mesos: {mesos}",
        ephemeral=True,
    )

# Adds an end command to the training group
@training.command(name="end", description="End a training session.")
async def end(interaction: discord.Interaction):
    # Look up the session using the ID of the player who ran the command
    session = active_sessions.get(interaction.user.id)

    # A dictionary.get() returns None if key is missing (no session)
    if session is None:
        await interaction.response.send_message(
            "You don't have an active session. Use /training start first.",
            ephemeral=True
        )
        return

    # Now that we have a valid session, display a message
    area = session["area"]
    await interaction.response.send_message(
        f"Found your active training session at {area}.",
        ephemeral=True
    )