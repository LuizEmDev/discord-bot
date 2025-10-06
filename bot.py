import discord
from discord.ext import commands
from discord import app_commands
import os
from dotenv import load_dotenv
import asyncio
from config_manager import ConfigManager
from queue_manager import QueueManager
from bet_manager import BetManager
from profile_manager import ProfileManager
from shop_manager import ShopManager
from punishment_manager import PunishmentManager
from logger_manager import LoggerManager
from database import Database

load_dotenv()

class BettingBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        
        super().__init__(
            command_prefix="!",
            intents=intents,
            application_id=os.getenv('APPLICATION_ID')
        )
        
        self.db = Database()
        self.config_manager = ConfigManager(self.db)
        self.queue_manager = QueueManager(self.db, self)  # CORRIGIDO: passa o bot
        self.bet_manager = BetManager(self.db, self)
        self.profile_manager = ProfileManager(self.db)
        self.shop_manager = ShopManager(self.db, self)
        self.punishment_manager = PunishmentManager(self.db)
        self.logger_manager = LoggerManager(self)
        
    async def setup_hook(self):
        await self.db.initialize()
        await self.load_extension('cogs.config_cog')
        await self.load_extension('cogs.queue_cog')
        await self.load_extension('cogs.bet_cog')
        await self.load_extension('cogs.profile_cog')
        await self.load_extension('cogs.shop_cog')
        await self.load_extension('cogs.punishment_cog')
        await self.load_extension('cogs.admin_cog')
        await self.tree.sync()
        
    async def on_ready(self):
        print(f'{self.user} está online!')
        print(f'Bot ID: {self.user.id}')
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="apostas | /ajuda"
            )
        )

bot = BettingBot()

if __name__ == "__main__":
    bot.run(os.getenv('DISCORD_TOKEN'))