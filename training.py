import discord
from discord import app_commands

# Creates the training command group
training = app_commands.Group(
    name="training",
    description="Track MapleStory training sessions.",
)

# Adds a start command to the training group
@training.command(name="start", description="Start a training session.")
async def start(interaction: discord.Interaction):
    # Reply to the person who ran /training start
    await interaction.response.send_message("Training command received!")