import discord
from discord import app_commands
from discord.ext import commands

class ConfigCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="config_categoria", description="Define a categoria para canais de apostas")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_category(self, interaction: discord.Interaction, categoria: discord.CategoryChannel):
        await self.bot.config_manager.set_bet_category(interaction.guild_id, categoria.id)
        
        embed = discord.Embed(
            title="✅ Configuração Atualizada",
            description=f"Categoria de apostas definida: {categoria.mention}",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="config_logs", description="Define o canal de logs")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_logs(self, interaction: discord.Interaction, canal: discord.TextChannel):
        await self.bot.config_manager.set_log_channel(interaction.guild_id, canal.id)
        
        embed = discord.Embed(
            title="✅ Configuração Atualizada",
            description=f"Canal de logs definido: {canal.mention}",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="config_taxa", description="Define a taxa fixa sobre apostas")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(valor="Valor da taxa em reais (padrão: R$ 0,40)")
    async def set_tax(self, interaction: discord.Interaction, valor: float = 0.40):
        await self.bot.config_manager.set_tax(interaction.guild_id, valor)
        
        embed = discord.Embed(
            title="✅ Configuração Atualizada",
            description=f"Taxa fixa definida: **R$ {valor:.2f}**",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="config_cor", description="Define a cor tema do bot")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(cor="Cor em hexadecimal (ex: #7289DA)")
    async def set_color(self, interaction: discord.Interaction, cor: str):
        if not cor.startswith('#'):
            cor = f"#{cor}"
            
        try:
            int(cor.replace('#', ''), 16)
        except:
            await interaction.response.send_message("❌ Cor inválida! Use formato hexadecimal.", ephemeral=True)
            return
            
        await self.bot.config_manager.set_theme_color(interaction.guild_id, cor)
        
        color_int = int(cor.replace('#', ''), 16)
        embed = discord.Embed(
            title="✅ Configuração Atualizada",
            description=f"Cor tema definida: `{cor}`",
            color=color_int
        )
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="config_mediador", description="Define o cargo de mediador")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_mediator(self, interaction: discord.Interaction, cargo: discord.Role):
        await self.bot.config_manager.set_mediator_role(interaction.guild_id, cargo.id)
        
        embed = discord.Embed(
            title="✅ Configuração Atualizada",
            description=f"Cargo de mediador definido: {cargo.mention}",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="config_premio", description="Define quantas moedas o vencedor recebe")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_win_coins(self, interaction: discord.Interaction, moedas: int):
        await self.bot.config_manager.set_win_coins(interaction.guild_id, moedas)
        
        embed = discord.Embed(
            title="✅ Configuração Atualizada",
            description=f"Prêmio por vitória: {moedas} moedas",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="config_ver", description="Visualiza as configurações do servidor")
    async def view_config(self, interaction: discord.Interaction):
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        
        if not config:
            await interaction.response.send_message("❌ Servidor sem configuração!", ephemeral=True)
            return
            
        color = self.bot.config_manager.get_color(config)
        
        embed = discord.Embed(
            title="⚙️ Configurações do Servidor",
            color=color
        )
        
        category = interaction.guild.get_channel(config['bet_category_id']) if config['bet_category_id'] else None
        log_channel = interaction.guild.get_channel(config['log_channel_id']) if config['log_channel_id'] else None
        mediator_role = interaction.guild.get_role(config['mediator_role_id']) if config['mediator_role_id'] else None
        
        embed.add_field(
            name="📁 Categoria de Apostas",
            value=category.mention if category else "Não configurado",
            inline=False
        )
        
        embed.add_field(
            name="📝 Canal de Logs",
            value=log_channel.mention if log_channel else "Não configurado",
            inline=False
        )
        
        # Formatação corrigida da taxa
        tax_value = config.get('tax_value', 0.40)
        tax_type = config.get('tax_type', 'fixed')
        tax_text = f"R$ {tax_value:.2f}" if tax_type == 'fixed' else f"{tax_value}%"
        
        embed.add_field(
            name="💰 Taxa",
            value=tax_text,
            inline=True
        )
        
        embed.add_field(
            name="🎨 Cor Tema",
            value=config.get('theme_color', '#7289DA'),
            inline=True
        )
        
        embed.add_field(
            name="👔 Cargo Mediador",
            value=mediator_role.mention if mediator_role else "Não configurado",
            inline=False
        )
        
        queue_mode = config.get('queue_mode', 'rotation')
        queue_mode_text = "Rodízio" if queue_mode == 'rotation' else "Mediador Sai"
        embed.add_field(
            name="🔄 Modo da Fila",
            value=queue_mode_text,
            inline=True
        )
        
        embed.add_field(
            name="🏆 Prêmio por Vitória",
            value=f"{config.get('win_coins', 100)} moedas",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(ConfigCog(bot))