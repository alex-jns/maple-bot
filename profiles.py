import discord
from discord import app_commands

import httpx
from api_client import get_profile, put_profile

# Group the profile commands under /profile
profiles = app_commands.Group(
    name="profile",
    description="Manage your MapleStory character profile.",
)

# Display a dropdown with the classes available at the chosen level
class ClassPicker(discord.ui.View):
    def __init__(self, level: int):
        # Store the level for the save callback and give the player two minutes to choose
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

        # Fill in the dropdown after we know the player's level
        self.choose_class.options = [
            discord.SelectOption(label=name, value=name)
            for name in class_names
        ]

    # Discord calls this method when the player selects a class
    @discord.ui.select(placeholder="Choose your character's class")
    async def choose_class(
        self,
        interaction: discord.Interaction,
        menu: discord.ui.Select,
    ):
        # The menu allows one choice, so grab the first selected value
        character_class = menu.values[0]

        # Acknowledge the selection while we wait for the API
        await interaction.response.defer()

        try:
            await put_profile(interaction.user.id, self.level, character_class)
        except httpx.HTTPError:
            # Keep the dropdown available so the player can try again
            await interaction.edit_original_response(
                content="I couldn't save your profile right now. Try choosing your class again!",
                view=self,
            )
            return

        # Confirm the save and remove the dropdown
        await interaction.edit_original_response(
            content=f"Saved your profile as a **level {self.level} {character_class}**!",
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

    # The API client returns None when the player has no saved profile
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
