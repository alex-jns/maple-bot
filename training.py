import discord
from discord import app_commands
from datetime import datetime, timezone

import httpx
from api_client import get_profile, get_level_exp, patch_profile_level

# Creates the training command group
training = app_commands.Group(
    name="training",
    description="Track MapleStory training sessions.",
)

# Keep one active session per Discord user ID in memory
active_sessions = {}

# Validate user inputs for starting and ending
def get_training_input_error(
    level: int, exp: int, mesos: int, exp_limit: int | None
) -> str | None:

    # Players enter their current EXP and meso; cannot be negative
    if exp < 0 or mesos < 0:
        return "Enter your current EXP and mesos as zero or higher!"

    # Consider the level cap; EXP is locked at 0
    if level == 100:
        if exp != 0:
            return "Enter 0 EXP at level 100 because there's no next level!"

        # At the cap there is no next-level EXP value to check
        return None

    # Level must be between 1 and 100
    if exp_limit is None:
        return "Enter a character level from 1 to 100!"

    # Cannot have more EXP than EXP to next level
    if exp >= exp_limit:
        return f"At level {level}, enter EXP from 0 to {exp_limit - 1:,}!"

    # None means the values passed all the checks
    return None

# Adds a start command to the training group
@training.command(name="start", description="Start a training session.")
async def start(
    interaction: discord.Interaction,
    area: str,
    exp: int,
    mesos: int,
):
    
    # Gets the user's id
    user_id = interaction.user.id

    try:
        # Ask the API for the player's saved profile
        profile = await get_profile(user_id)
    except httpx.HTTPError:
        # An API failure gets a private retry message
        await interaction.response.send_message(
            "I couldn't load your profile right now. Try /training start again in a moment!",
            ephemeral=True,
        )
        return

    # The API client returns None when the player hasn't saved a profile
    if profile is None:
        await interaction.response.send_message(
            "Set up your character with /profile edit, then try /training start again!",
            ephemeral=True,
        )
        return

    level = profile["level"]
    character_class = profile["character_class"]

    try:
        # Use the saved profile's level to look up the EXP limit
        level_exp = await get_level_exp(level)
    except httpx.HTTPError:
        await interaction.response.send_message(
            "I couldn't look up EXP for your level right now. Try /training start again in a moment!",
            ephemeral=True,
        )
        return

    # The API returns None for the next-level EXP at level 100
    exp_limit = level_exp["exp_to_next"]
    error = get_training_input_error(level, exp, mesos, exp_limit)

    # If inputs are wrong, send a private message
    if error is not None:
        await interaction.response.send_message(error, ephemeral=True)
        return

    # Strip spaces so an area made entirely of spaces counts as empty
    area = area.strip()
    if not area:
        await interaction.response.send_message(
            "Enter a training area, such as Ant Tunnel!",
            ephemeral=True,
        )
        return

    # Check after the API call because another start could have finished while we waited
    if user_id in active_sessions:
        await interaction.response.send_message(
            "You already have an active training session. Use /training end to finish it first!",
            ephemeral=True,
        )
        return

    # Save these values so /training end can look them up later
    active_sessions[user_id] = {
        "area": area,
        "level": level,
        # Reuse the cumulative starting EXP later to avoid another lookup
        "starting_base": level_exp["total_exp_to_reach"],
        "character_class": character_class,
        "exp": exp,
        "mesos": mesos,
        "started_at": datetime.now(timezone.utc),
    }

    # Match the orange accent used in the training results
    embed = discord.Embed(
        title="🍁 Training Started!",
        description=f"**{area}** · Level {level} {character_class}",
        color=0xE67E22,
    )

    # Show the starting values side by side when there's room
    embed.add_field(name="Starting EXP ✨", value=f"{exp:,}", inline=True)
    embed.add_field(name="Starting Mesos 🪙", value=f"{mesos:,}", inline=True)

    # Tell the player how to finish the session
    embed.set_footer(text="Use /training end when you finish training.")

    # Show the confirmation to the channel
    await interaction.response.send_message(embed=embed)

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
            "You haven't started a training session yet. Use /training start to begin!",
            ephemeral=True,
        )
        return

    # Look up the EXP needed to reach level from level 1
    starting_level = session["level"]

    # Check the ending level before making an API request
    if level < 1 or level > 100:
        await interaction.response.send_message(
            "Enter a level from 1 to 100!",
            ephemeral=True,
        )
        return

    # If ending level is lower, probably operator error
    if level < starting_level:
        await interaction.response.send_message(
            f"Your entered a level of {level}, which is lower than your starting level of {starting_level}. Please check it and try again!",
            ephemeral=True,
        )
        return

    try:
        # One request gives us both EXP values for the ending level
        ending_level_exp = await get_level_exp(level)
    except httpx.HTTPError:
        # Leave the session open so the player can retry
        await interaction.response.send_message(
            "I couldn't look up EXP right now. Your session is still open. Try /training end again in a moment!",
            ephemeral=True,
        )
        return

    # Use the starting value we saved and the ending values we just fetched
    starting_base = session["starting_base"]
    ending_base = ending_level_exp["total_exp_to_reach"]
    exp_limit = ending_level_exp["exp_to_next"]

    # Check for valid user inputs
    error = get_training_input_error(level, exp, mesos, exp_limit)

    # If user inputs are incorrect, send private message
    if error is not None:
        await interaction.response.send_message(error, ephemeral=True)
        return

    # Combine the EXP needed to reach each level with progress within that level
    # EXP loss from deaths can make the difference negative
    starting_total = starting_base + session["exp"]
    ending_total = ending_base + exp
    exp_change = ending_total - starting_total
    meso_change = mesos - session["mesos"]
    area = session["area"]

    # Now to find the elapsed time (now - start)
    elapsed = datetime.now(timezone.utc) - session["started_at"]
    elapsed_seconds = elapsed.total_seconds()

    # A zero or negative duration cannot give a meaningful hourly rate
    if elapsed_seconds <= 0:
        await interaction.response.send_message(
            "I couldn't measure the session time. Try /training end again in a moment!",
            ephemeral=True,
        )
        return

    # Convert seconds to hours (timedelta has no total_hours method)
    elapsed_hours = elapsed_seconds / 3600
    exp_per_hour = exp_change / elapsed_hours
    mesos_per_hour = meso_change / elapsed_hours

    # Build a results card with a maple-orange accent
    embed = discord.Embed(
        title="🍁 Training Complete!",
        description=(
            f"**{area}**\n"
            f"Level {starting_level} → {level} · "
            f"{elapsed_seconds / 60:.1f} minutes"
        ),
        color=0xE67E22,
    )

    # Put the net change and hourly rate together for each stat
    embed.add_field(
        name="EXP ✨",
        value=f"**{exp_change:+,}**\n{exp_per_hour:+,.0f} EXP/hr",
        inline=True,
    )
    embed.add_field(
        name="Mesos 🪙",
        value=f"**{meso_change:+,}**\n{mesos_per_hour:+,.0f} mesos/hr",
        inline=True,
    )

    # Save a new profile level only when the player leveled up
    if level > starting_level:

        try:
            # Send the starting profile details so the API can check for edits
            updated = await patch_profile_level(
                user_id=interaction.user.id,
                starting_level=starting_level,
                starting_class=session["character_class"],
                ending_level=level,
            )
        except httpx.HTTPError:
            # Keep the session open so the player can retry the save
            await interaction.response.send_message(
                "I couldn't save your new level. Your session is still open. "
                "Try /training end again in a moment!",
                ephemeral=True,
            )
            return
        
        # A profile conflict still lets the player finish the training session
        if not updated:
            embed.set_footer(
                text="Your training result was calculated."
            )

    # Send the card to the channel
    await interaction.response.send_message(embed=embed)

    # Clear only the session we just finished in case it changed while sending the card
    user_id = interaction.user.id
    if active_sessions.get(user_id) is session:
        del active_sessions[user_id]
