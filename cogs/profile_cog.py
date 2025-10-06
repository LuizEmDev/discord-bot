import discord
from discord import app_commands
from discord.ext import commands
from typing import Optional

class ProfileCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="perfil", description="Ver perfil de um usuário")
    @app_commands.describe(usuario="Usuário para ver o perfil (deixe vazio para ver o seu)")
    async def profile(self, interaction: discord.Interaction, usuario: Optional[discord.Member] = None):
        target = usuario or interaction.user
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        profile = await self.bot.profile_manager.get_profile(target.id, interaction.guild_id)
        
        if not profile:
            await interaction.response.send_message(
                "❌ Perfil não encontrado!",
                ephemeral=True
            )
            return
            
        embed = self.bot.profile_manager.format_profile_embed(target, profile, color)
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="ranking", description="Ver ranking de usuários")
    @app_commands.describe(tipo="Tipo de ranking")
    @app_commands.choices(tipo=[
        app_commands.Choice(name="Moedas", value="coins"),
        app_commands.Choice(name="Vitórias", value="wins"),
        app_commands.Choice(name="Total de Apostas", value="total_bets")
    ])
    async def leaderboard(self, interaction: discord.Interaction, 
                         tipo: Optional[app_commands.Choice[str]] = None):
        ranking_type = tipo.value if tipo else "coins"
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        profiles = await self.bot.db.fetch_all(
            f"""SELECT * FROM user_profiles 
            WHERE guild_id = ? 
            ORDER BY {ranking_type} DESC 
            LIMIT 10""",
            (interaction.guild_id,)
        )
        
        if not profiles:
            await interaction.response.send_message(
                "❌ Nenhum perfil encontrado!",
                ephemeral=True
            )
            return
            
        embed = discord.Embed(
            title=f"🏆 Ranking - {tipo.name if tipo else 'Moedas'}",
            color=color
        )
        
        ranking_text = ""
        medals = ["🥇", "🥈", "🥉"]
        
        for idx, profile in enumerate(profiles):
            user = interaction.guild.get_member(profile['user_id'])
            if user:
                medal = medals[idx] if idx < 3 else f"**{idx + 1}.**"
                value = profile[ranking_type]
                ranking_text += f"{medal} {user.mention} - `{value:,}`\n"
                
        embed.description = ranking_text if ranking_text else "Nenhum dado disponível"
        
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="dar_moedas", description="Dar moedas a um usuário")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(
        usuario="Usuário para receber moedas",
        quantidade="Quantidade de moedas"
    )
    async def give_coins(self, interaction: discord.Interaction, 
                        usuario: discord.Member, quantidade: int):
        if quantidade <= 0:
            await interaction.response.send_message(
                "❌ Quantidade deve ser maior que 0!",
                ephemeral=True
            )
            return
            
        await self.bot.profile_manager.add_coins(usuario.id, interaction.guild_id, quantidade)
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        embed = discord.Embed(
            title="✅ Moedas Adicionadas",
            description=f"{usuario.mention} recebeu **{quantidade:,}** moedas!",
            color=color
        )
        await interaction.response.send_message(embed=embed)
        
        await self.bot.logger_manager.log_transaction(
            interaction.guild_id,
            config.get('log_channel_id'),
            usuario,
            'add',
            quantidade,
            f"Moedas adicionadas por {interaction.user.name}",
            color
        )
        
    @app_commands.command(name="remover_moedas", description="Remover moedas de um usuário")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(
        usuario="Usuário para remover moedas",
        quantidade="Quantidade de moedas"
    )
    async def remove_coins(self, interaction: discord.Interaction, 
                          usuario: discord.Member, quantidade: int):
        if quantidade <= 0:
            await interaction.response.send_message(
                "❌ Quantidade deve ser maior que 0!",
                ephemeral=True
            )
            return
            
        success = await self.bot.profile_manager.remove_coins(
            usuario.id, interaction.guild_id, quantidade
        )
        
        if success:
            config = await self.bot.config_manager.get_config(interaction.guild_id)
            color = self.bot.config_manager.get_color(config)
            
            embed = discord.Embed(
                title="✅ Moedas Removidas",
                description=f"{usuario.mention} perdeu **{quantidade:,}** moedas!",
                color=color
            )
            await interaction.response.send_message(embed=embed)
            
            await self.bot.logger_manager.log_transaction(
                interaction.guild_id,
                config.get('log_channel_id'),
                usuario,
                'remove',
                quantidade,
                f"Moedas removidas por {interaction.user.name}",
                color
            )
        else:
            await interaction.response.send_message(
                "❌ Usuário não tem moedas suficientes!",
                ephemeral=True
            )
            
    @app_commands.command(name="transferir", description="Transferir moedas para outro usuário")
    @app_commands.describe(
        usuario="Usuário para receber as moedas",
        quantidade="Quantidade de moedas"
    )
    async def transfer_coins(self, interaction: discord.Interaction, 
                            usuario: discord.Member, quantidade: int):
        if quantidade <= 0:
            await interaction.response.send_message(
                "❌ Quantidade deve ser maior que 0!",
                ephemeral=True
            )
            return
            
        if usuario.id == interaction.user.id:
            await interaction.response.send_message(
                "❌ Você não pode transferir para si mesmo!",
                ephemeral=True
            )
            return
            
        success = await self.bot.profile_manager.transfer_coins(
            interaction.user.id, usuario.id, interaction.guild_id, quantidade
        )
        
        if success:
            config = await self.bot.config_manager.get_config(interaction.guild_id)
            color = self.bot.config_manager.get_color(config)
            
            embed = discord.Embed(
                title="✅ Transferência Realizada",
                description=f"{interaction.user.mention} transferiu **{quantidade:,}** moedas para {usuario.mention}!",
                color=color
            )
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message(
                "❌ Você não tem moedas suficientes!",
                ephemeral=True
            )

async def setup(bot):
    await bot.add_cog(ProfileCog(bot))