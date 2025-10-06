import discord
from typing import Optional, Dict
from datetime import datetime

class ProfileManager:
    def __init__(self, db):
        self.db = db
        
    async def get_profile(self, user_id: int, guild_id: int) -> Optional[Dict]:
        """Retorna o perfil de um usuário"""
        profile = await self.db.fetch_one(
            "SELECT * FROM user_profiles WHERE user_id = ? AND guild_id = ?",
            (user_id, guild_id)
        )
        
        if not profile:
            await self.db.execute(
                "INSERT INTO user_profiles (user_id, guild_id) VALUES (?, ?)",
                (user_id, guild_id)
            )
            profile = await self.db.fetch_one(
                "SELECT * FROM user_profiles WHERE user_id = ? AND guild_id = ?",
                (user_id, guild_id)
            )
            
        return profile
        
    async def add_coins(self, user_id: int, guild_id: int, amount: int):
        """Adiciona moedas ao perfil do usuário"""
        await self.db.execute(
            """INSERT INTO user_profiles (user_id, guild_id, coins)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, guild_id) DO UPDATE SET
            coins = coins + ?""",
            (user_id, guild_id, amount, amount)
        )
        
        await self.db.execute(
            """INSERT INTO transactions_log 
            (guild_id, user_id, transaction_type, amount, description)
            VALUES (?, ?, 'add', ?, 'Moedas adicionadas')""",
            (guild_id, user_id, amount)
        )
        
    async def remove_coins(self, user_id: int, guild_id: int, amount: int) -> bool:
        """Remove moedas do perfil do usuário"""
        profile = await self.get_profile(user_id, guild_id)
        
        if profile['coins'] < amount:
            return False
            
        await self.db.execute(
            """UPDATE user_profiles SET coins = coins - ? 
            WHERE user_id = ? AND guild_id = ?""",
            (amount, user_id, guild_id)
        )
        
        await self.db.execute(
            """INSERT INTO transactions_log 
            (guild_id, user_id, transaction_type, amount, description)
            VALUES (?, ?, 'remove', ?, 'Moedas removidas')""",
            (guild_id, user_id, amount)
        )
        
        return True
        
    async def transfer_coins(self, from_user: int, to_user: int, guild_id: int, amount: int) -> bool:
        """Transfere moedas entre usuários"""
        from_profile = await self.get_profile(from_user, guild_id)
        
        if from_profile['coins'] < amount:
            return False
            
        await self.remove_coins(from_user, guild_id, amount)
        await self.add_coins(to_user, guild_id, amount)
        
        return True
        
    def format_profile_embed(self, user: discord.Member, profile: Dict, color: int) -> discord.Embed:
        """Formata um embed com o perfil do usuário"""
        embed = discord.Embed(
            title=f"📊 Perfil de {user.display_name}",
            color=color,
            timestamp=datetime.utcnow()
        )
        
        embed.set_thumbnail(url=user.display_avatar.url)
        
        total = profile['wins'] + profile['losses']
        win_rate = (profile['wins'] / total * 100) if total > 0 else 0
        
        embed.add_field(
            name="💰 Moedas",
            value=f"`{profile['coins']:,}`",
            inline=True
        )
        
        embed.add_field(
            name="🏆 Vitórias",
            value=f"`{profile['wins']}`",
            inline=True
        )
        
        embed.add_field(
            name="💔 Derrotas",
            value=f"`{profile['losses']}`",
            inline=True
        )
        
        embed.add_field(
            name="🎯 Taxa de Vitória",
            value=f"`{win_rate:.1f}%`",
            inline=True
        )
        
        embed.add_field(
            name="📈 Total de Apostas",
            value=f"`{profile['total_bets']}`",
            inline=True
        )
        
        embed.set_footer(text=f"ID: {user.id}")
        return embed
        
    async def get_leaderboard(self, guild_id: int, limit: int = 10):
        """Retorna o ranking dos usuários"""
        return await self.db.fetch_all(
            """SELECT * FROM user_profiles 
            WHERE guild_id = ? 
            ORDER BY coins DESC 
            LIMIT ?""",
            (guild_id, limit)
        )