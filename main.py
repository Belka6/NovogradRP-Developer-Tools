"""Novograd RP Discord community management bot."""
from __future__ import annotations

import logging
import os
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from storage import Database

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
log = logging.getLogger("novograd")


def is_admin(interaction: discord.Interaction) -> bool:
    return bool(interaction.guild and interaction.user.guild_permissions.manage_guild)


def is_moderator(interaction: discord.Interaction) -> bool:
    return bool(interaction.guild and interaction.user.guild_permissions.moderate_members)


class NovogradBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)
        self.db = Database(Path("data") / "novograd.db")

    async def setup_hook(self) -> None:
        guild_id = os.getenv("GUILD_ID", "").strip()
        if guild_id:
            guild = discord.Object(id=int(guild_id))
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            log.info("Synced %s commands to development guild %s", len(synced), guild_id)
        else:
            synced = await self.tree.sync()
            log.info("Synced %s global commands", len(synced))

    async def close(self) -> None:
        await super().close()


bot = NovogradBot()


@bot.event
async def on_ready() -> None:
    log.info("Logged in as %s (ID: %s)", bot.user, bot.user.id if bot.user else "unknown")


@bot.tree.command(name="ping", description="Check the bot's response time.")
async def ping(interaction: discord.Interaction) -> None:
    await interaction.response.send_message(
        f"Pong! Latency: {round(bot.latency * 1000)} ms", ephemeral=True
    )


@bot.tree.command(name="faction_add", description="Add a faction to the community directory.")
@app_commands.describe(name="Faction name", description="Short description of the faction")
async def faction_add(interaction: discord.Interaction, name: str, description: str) -> None:
    if not is_admin(interaction):
        await interaction.response.send_message("You need **Manage Server** permission.", ephemeral=True)
        return
    if not interaction.guild:
        await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
        return
    try:
        faction_id = await bot.db.add_faction(interaction.guild.id, name, description)
    except ValueError as exc:
        await interaction.response.send_message(str(exc), ephemeral=True)
        return
    await interaction.response.send_message(
        f"Faction **{discord.utils.escape_markdown(name)}** registered (ID: {faction_id})."
    )


@bot.tree.command(name="faction_list", description="Show the registered factions.")
async def faction_list(interaction: discord.Interaction) -> None:
    if not interaction.guild:
        await interaction.response.send_message("Use this command in a server.", ephemeral=True)
        return
    factions = await bot.db.list_factions(interaction.guild.id)
    if not factions:
        await interaction.response.send_message("No factions have been registered yet.", ephemeral=True)
        return
    lines = [f"**{discord.utils.escape_markdown(n)}** — {discord.utils.escape_markdown(d)}" for _, n, d in factions]
    embed = discord.Embed(title="Novograd RP | Factions", description="\n".join(lines)[:4000], color=0x5865F2)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="faction_remove", description="Remove a faction from the directory.")
@app_commands.describe(faction_id="The ID shown when the faction was registered")
async def faction_remove(interaction: discord.Interaction, faction_id: int) -> None:
    if not is_admin(interaction):
        await interaction.response.send_message("You need **Manage Server** permission.", ephemeral=True)
        return
    if not interaction.guild:
        await interaction.response.send_message("Use this command in a server.", ephemeral=True)
        return
    removed = await bot.db.remove_faction(interaction.guild.id, faction_id)
    await interaction.response.send_message("Faction removed." if removed else "Faction not found.", ephemeral=True)


@bot.tree.command(name="apply", description="Submit an application to the server staff.")
@app_commands.describe(position="Faction or position", answers="Your application (max 1500 characters)")
async def apply(interaction: discord.Interaction, position: str, answers: str) -> None:
    if not interaction.guild:
        await interaction.response.send_message("Use this command in a server.", ephemeral=True)
        return
    if len(answers) > 1500:
        await interaction.response.send_message("Please keep your application under 1500 characters.", ephemeral=True)
        return
    application_id = await bot.db.create_application(
        interaction.guild.id, interaction.user.id, position, answers
    )
    await interaction.response.send_message(
        f"Your application was submitted. Reference: **#{application_id}**.", ephemeral=True
    )


@bot.tree.command(name="application_review", description="Approve or reject an application.")
@app_commands.describe(application_id="Application reference", decision="approve or reject", note="Optional staff note")
@app_commands.choices(decision=[
    app_commands.Choice(name="Approve", value="approved"),
    app_commands.Choice(name="Reject", value="rejected"),
])
async def application_review(
    interaction: discord.Interaction,
    application_id: int,
    decision: app_commands.Choice[str],
    note: str = "",
) -> None:
    if not is_admin(interaction):
        await interaction.response.send_message("You need **Manage Server** permission.", ephemeral=True)
        return
    if not interaction.guild:
        await interaction.response.send_message("Use this command in a server.", ephemeral=True)
        return
    updated = await bot.db.review_application(
        interaction.guild.id, application_id, interaction.user.id, decision.value, note[:500]
    )
    await interaction.response.send_message(
        "Application review saved." if updated else "Pending application not found.", ephemeral=True
    )


@bot.tree.command(name="warn", description="Record a moderation warning for a member.")
@app_commands.describe(member="Member to warn", reason="Reason for the warning")
async def warn(interaction: discord.Interaction, member: discord.Member, reason: str) -> None:
    if not is_moderator(interaction):
        await interaction.response.send_message("You need **Moderate Members** permission.", ephemeral=True)
        return
    warning_id = await bot.db.add_warning(interaction.guild_id, member.id, interaction.user.id, reason[:500])
    await interaction.response.send_message(
        f"Warning #{warning_id} recorded for {member.mention}.", ephemeral=True
    )


@bot.tree.command(name="warnings", description="View a member's recorded warnings.")
@app_commands.describe(member="Member whose warnings should be displayed")
async def warnings(interaction: discord.Interaction, member: discord.Member) -> None:
    if not is_moderator(interaction):
        await interaction.response.send_message("You need **Moderate Members** permission.", ephemeral=True)
        return
    rows = await bot.db.list_warnings(interaction.guild_id, member.id)
    if not rows:
        await interaction.response.send_message("No warnings found.", ephemeral=True)
        return
    description = "\n".join(
        f"**#{wid}** — {reason} (by <@{moderator_id}>)" for wid, reason, moderator_id in rows
    )
    embed = discord.Embed(title=f"Warnings: {member}", description=description[:4000], color=0xED4245)
    await interaction.response.send_message(embed=embed, ephemeral=True)


def main() -> None:
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token or token == "replace_me":
        raise SystemExit("Set DISCORD_TOKEN in your .env file before starting the bot.")
    bot.run(token, log_handler=None)


if __name__ == "__main__":
    main()
