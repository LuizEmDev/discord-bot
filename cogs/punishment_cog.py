import discord
from discord import app_commands
from discord.ext import commands

class PunishmentCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="avisar", description="Dar aviso a um usuário")
    @app_commands.checks.has_permissions(manage_messages=True)
    @app_commands.describe(
        usuario="Usuário para avisar",
        max_avisos="Número máximo de avisos antes do ban (padrão: 3)",
        duracao_ban="Duração do ban em horas após atingir máximo (padrão: 24)"
    )
    async def warn(self, interaction: discord.Interaction, usuario: discord.Member,
                  max_avisos: int = 3, duracao_ban: int = 24):
        if usuario.bot:
            await interaction.response.send_message(
                "❌ Você não pode avisar um bot!",
                ephemeral=True
            )
            return
            
        warnings, is_banned = await self.bot.punishment_manager.add_warning(
            usuario.id,
            interaction.guild_id,
            interaction.user.id,
            max_avisos,
            duracao_ban
        )
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        if is_banned:
            embed = discord.Embed(
                title="⚠️ Usuário Banido Automaticamente",
                description=f"{usuario.mention} foi banido por {duracao_ban} horas!",
                color=0xFF0000
            )
            embed.add_field(
                name="Motivo",
                value=f"Atingiu {warnings} avisos (máximo: {max_avisos})",
                inline=False
            )
            
            await self.bot.logger_manager.log_punishment(
                interaction.guild_id,
                config.get('log_channel_id'),
                usuario,
                interaction.user,
                f"Ban automático ({duracao_ban}h)",
                f"Excesso de avisos ({warnings}/{max_avisos})",
                color
            )
        else:
            embed = discord.Embed(
                title="⚠️ Aviso Aplicado",
                description=f"{usuario.mention} recebeu um aviso!",
                color=0xFFA500
            )
            embed.add_field(
                name="Avisos Totais",
                value=f"{warnings}/{max_avisos}",
                inline=True
            )
            embed.add_field(
                name="Avisos Restantes",
                value=f"{max_avisos - warnings}",
                inline=True
            )
            
            await self.bot.logger_manager.log_punishment(
                interaction.guild_id,
                config.get('log_channel_id'),
                usuario,
                interaction.user,
                "Aviso",
                f"Aviso {warnings}/{max_avisos}",
                color
            )
            
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="banir", description="Banir temporariamente um usuário do bot")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(
        usuario="Usuário para banir",
        duracao="Duração do ban em horas",
        motivo="Motivo do banimento"
    )
    async def ban(self, interaction: discord.Interaction, usuario: discord.Member,
                 duracao: int, motivo: str):
        if usuario.bot:
            await interaction.response.send_message(
                "❌ Você não pode banir um bot!",
                ephemeral=True
            )
            return
            
        if duracao <= 0:
            await interaction.response.send_message(
                "❌ Duração deve ser maior que 0!",
                ephemeral=True
            )
            return
            
        await self.bot.punishment_manager.ban_user(
            usuario.id,
            interaction.guild_id,
            duracao,
            motivo,
            interaction.user.id
        )
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        embed = discord.Embed(
            title="🔨 Usuário Banido",
            description=f"{usuario.mention} foi banido por **{duracao} horas**!",
            color=0xFF0000
        )
        embed.add_field(name="Motivo", value=motivo, inline=False)
        embed.add_field(
            name="Expira em",
            value=f"<t:{int((discord.utils.utcnow().timestamp() + duracao * 3600))}:F>",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)
        
        await self.bot.logger_manager.log_punishment(
            interaction.guild_id,
            config.get('log_channel_id'),
            usuario,
            interaction.user,
            f"Ban temporário ({duracao}h)",
            motivo,
            color
        )
        
    @app_commands.command(name="desbanir", description="Remover banimento de um usuário")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(usuario="Usuário para desbanir")
    async def unban(self, interaction: discord.Interaction, usuario: discord.Member):
        await self.bot.punishment_manager.unban_user(usuario.id, interaction.guild_id)
        
        embed = discord.Embed(
            title="✅ Usuário Desbanido",
            description=f"{usuario.mention} foi desbanido e pode usar o bot novamente!",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="limpar_avisos", description="Limpar avisos de um usuário")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(usuario="Usuário para limpar avisos")
    async def clear_warnings(self, interaction: discord.Interaction, usuario: discord.Member):
        await self.bot.punishment_manager.clear_warnings(usuario.id, interaction.guild_id)
        
        embed = discord.Embed(
            title="✅ Avisos Limpos",
            description=f"Os avisos de {usuario.mention} foram limpos!",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="ver_punicoes", description="Ver punições de um usuário")
    @app_commands.describe(usuario="Usuário para verificar punições")
    async def view_punishments(self, interaction: discord.Interaction, usuario: discord.Member):
        punishment = await self.bot.punishment_manager.get_punishment(
            usuario.id, interaction.guild_id
        )
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        if not punishment or (punishment['warnings'] == 0 and not punishment['banned_until']):
            embed = discord.Embed(
                title="✅ Sem Punições",
                description=f"{usuario.mention} não possui punições ativas!",
                color=0x00FF00
            )
            await interaction.response.send_message(embed=embed)
        else:
            embed = self.bot.punishment_manager.format_punishment_embed(
                usuario, punishment, color
            )
            await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(PunishmentCog(bot))