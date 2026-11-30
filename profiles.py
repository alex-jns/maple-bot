import discord
from discord import app_commands

import httpx
from api_client import get_profile
from database import save_player_profile

# Put profile commands under /profile, just like the /training group.
profiles = app_commands.Group(
    name="profile",
    description="Manage your MapleStory character profile.",
)

class ClassPicker(discord.ui.View):
    def __init__(self, level: int):
        super().__init__(timeout=120)
        self.level = level

        # Pick one list based on the character's level
        if level < 10:
            class_names = ["Beginner"]

        # If at least level 10, assumes 1st job
        elif level < 30:
            class_names = ["Warrior", "Magician", "Bowman", "Thief"]

        # If at least level 30, assumes 2nd job
        else:
            class_names = [
                "Fighter", "Page", "Spearman",  # Warrior
                "Wizard (Fire/Poison)", "Wizard (Ice/Lightning)", "Cleric",  # Magician
                "Hunter", "Crossbowman",  # Bowman
                "Assassin", "Bandit",  # Thief
            ]

        # Fill in the dropdown after we know the player's level.
        self.choose_class.options = [
            discord.SelectOption(label=name, value=name)
            for name in class_names
        ]

    # Once a level is chosen, a dropbox is displayed
    @discord.ui.select(placeholder="Choose your character's class")
    async def choose_class(
        self,
        interaction: discord.Interaction,
        menu: discord.ui.Select,
    ):
        # The menu allows one choice, so grab the first selected value
        character_class = menu.values[0]

        # Save the profile in the database
        save_player_profile(interaction.user.id, self.level, character_class)

        # Replace the menu with a preview of the chosen level and class (edits message)
        await interaction.response.edit_message(
            content=f"You selected **level {self.level} {character_class}**.",
            view=None,
        )

# Edits a character profile
@profiles.command(name="edit", description="Edit your character profile.")
async def edit(
    interaction: discord.Interaction,
    level: app_commands.Range[int, 1, 100],
):
    # Send a private menu built for the level the player entered
    await interaction.response.send_message(
        f"Choose your class for level **{level}**.",
        view=ClassPicker(level),
        ephemeral=True,
    )

# View a character profile
@profiles.command(name="show", description="Show your saved level and class.")
async def show(interaction: discord.Interaction):

    try:
        # Ask the API for the profile without blocking other Discord commands
        saved = await get_profile(interaction.user.id)
    except httpx.HTTPError:
        # A failed request is different from a player having no profile
        await interaction.response.send_message(
            "I couldn't load your profile right now. Try /profile show again in a moment!",
            ephemeral=True,
        )
        return

    if saved is None:
        await interaction.response.send_message(
            "You don't have a profile yet. Use /profile edit to set one up!",
            ephemeral=True,
        )
        return

    # Match the style of the training cards
    embed = discord.Embed(
        title="🍁 Your Character Profile",
        color=0xE67E22,
    )

    # Show the saved level and class side by side
    embed.add_field(name="Level", value=str(saved["level"]), inline=True)
    embed.add_field(name="Class", value=saved["character_class"], inline=True)
    embed.set_footer(text="Use /profile edit to update your character.")

    # Only the player who ran /profile show sees the card
    await interaction.response.send_message(embed=embed, ephemeral=True)