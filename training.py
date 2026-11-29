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
        f"Starting EXP: {exp:,}\n"
        f"Starting mesos: {mesos:,}",
        ephemeral=True,
    )

# Adds an end command to the training group
@training.command(name="end", description="End a training session.")
async def end(
    interaction: discord.Interaction,
    level: int,
    exp: int,
    mesos: int,
):

    # Look up the session using the ID of the player who ran the command
    session = active_sessions.get(interaction.user.id)

    # A dictionary.get() returns None if key is missing (no session)
    if session is None:
        await interaction.response.send_message(
            "You don't have an active session. Use /training start first.",
            ephemeral=True,
        )
        return

    # For now we'll just calculate exp changes without level up case
    if level != session["level"]:
        await interaction.response.send_message(
            "This version does not take into account level changes.",
            ephemeral=True,
        )
        return

    # Find the difference of start and end values
    # Players can lose up to 10% EXP on death, so negative values are valid
    exp_change = exp - session["exp"]
    meso_change = mesos - session["mesos"]
    area = session["area"]

    # Show the final message
    await interaction.response.send_message(
        f"Training area: {area}\n"
        f"Net EXP change: {exp_change:+,}\n"
        f"Net meso change: {meso_change:+,}",
        ephemeral=True,
    )