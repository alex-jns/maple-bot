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

    # Now to find the elapsed time (now - start)
    elapsed = datetime.now(timezone.utc) - session["started_at"]
    elapsed_seconds = elapsed.total_seconds()

    # Difference can't be less than zero
    if elapsed_seconds <= 0:
        await interaction.response.send_message(
            "Session duration is less than zero.",
            ephemeral=True,
        )
        return

    # Convert seconds to hours (timedelta has no total_hours method)
    elapsed_hours = elapsed_seconds / 3600
    exp_per_hour = exp_change / elapsed_hours
    mesos_per_hour = meso_change / elapsed_hours

    # Show the final message
    await interaction.response.send_message(
        f"Training area: {area}\n"
        f"Duration: {elapsed_seconds / 60:.1f} minutes\n"
        f"Net EXP change: {exp_change:+,}\n"
        f"Net meso change: {meso_change:+,}\n"
        f"Net EXP per hour: {exp_per_hour:+,.0f}\n"
        f"Net mesos per hour: {mesos_per_hour:+,.0f}",
        ephemeral=True,
    )

    # Finally, clear the session so the user can start another
    user_id = interaction.user.id
    if active_sessions.get(user_id) is session:
        del active_sessions[user_id]