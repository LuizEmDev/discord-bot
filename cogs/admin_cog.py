import discord
from discord import app_commands
from discord.ext import commands
from typing import Optional

class AdminCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="mensagem_custom", description="Criar mensagem customizada")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(
        titulo="Título da mensagem",
        descricao="Descrição da mensagem",
        canal="Canal onde enviar a mensagem",
        cor="Cor em hexadecimal (ex: #FF5733)",
        imagem="URL da imagem (opcional)"
    )
    async def custom_message(self, interaction: discord.Interaction, titulo: str,
                            descricao: str, canal: discord.TextChannel,
                            cor: Optional[str] = None, imagem: Optional[str] = None):
        if cor:
            if not cor.startswith('#'):
                cor = f"#{cor}"
            try:
                color_int = int(cor.replace('#', ''), 16)
            except:
                await interaction.response.send_message(
                    "❌ Cor inválida! Use formato hexadecimal.",
                    ephemeral=True
                )
                return
        else:
            config = await self.bot.config_manager.get_config(interaction.guild_id)
            color_int = self.bot.config_manager.get_color(config)
            
        embed = discord.Embed(
            title=titulo,
            description=descricao,
            color=color_int
        )
        
        if imagem:
            embed.set_image(url=imagem)
            
        embed.set_footer(text=f"Enviado por {interaction.user.name}")
        
        try:
            await canal.send(embed=embed)
            await interaction.response.send_message(
                f"✅ Mensagem enviada em {canal.mention}!",
                ephemeral=True
            )
        except:
            await interaction.response.send_message(
                "❌ Erro ao enviar mensagem! Verifique as permissões do bot.",
                ephemeral=True
            )
            
    @app_commands.command(name="ajuda", description="Ver todos os comandos do bot")
    async def help_command(self, interaction: discord.Interaction):
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        embed = discord.Embed(
            title="📖 Comandos do Bot de Apostas",
            description="Aqui estão todos os comandos disponíveis:",
            color=color
        )
        
        # Comandos de Configuração
        config_commands = """
        `/config_categoria` - Define categoria de apostas
        `/config_logs` - Define canal de logs
        `/config_taxa` - Define taxa sobre apostas
        `/config_cor` - Define cor tema
        `/config_mediador` - Define cargo mediador
        `/config_fila` - Define modo da fila
        `/config_premio` - Define prêmio por vitória
        `/config_ver` - Ver configurações
        """
        embed.add_field(name="⚙️ Configuração (Admin)", value=config_commands, inline=False)
        
        # Comandos de Fila
        queue_commands = """
        `/entrar_fila` - Entrar na fila de mediadores
        `/sair_fila` - Sair da fila
        `/ver_fila` - Ver fila atual
        `/limpar_fila` - Limpar fila (Admin)
        """
        embed.add_field(name="📋 Fila de Mediadores", value=queue_commands, inline=False)
        
        # Comandos de Aposta
        bet_commands = """
        `/criar_aposta` - Criar nova aposta
        `/finalizar_aposta` - Finalizar aposta
        `/cancelar_aposta` - Cancelar aposta
        """
        embed.add_field(name="🎲 Apostas (Mediadores)", value=bet_commands, inline=False)
        
        # Comandos de Perfil
        profile_commands = """
        `/perfil` - Ver perfil de usuário
        `/ranking` - Ver ranking do servidor
        `/transferir` - Transferir moedas
        `/dar_moedas` - Adicionar moedas (Admin)
        `/remover_moedas` - Remover moedas (Admin)
        """
        embed.add_field(name="👤 Perfil & Economia", value=profile_commands, inline=False)
        
        # Comandos de Loja
        shop_commands = """
        `/loja` - Ver itens da loja
        `/comprar` - Comprar item
        `/adicionar_item` - Adicionar item (Admin)
        `/remover_item` - Remover item (Admin)
        """
        embed.add_field(name="🛒 Loja", value=shop_commands, inline=False)
        
        # Comandos de Punição
        punishment_commands = """
        `/avisar` - Dar aviso a usuário
        `/banir` - Banir usuário temporariamente
        `/desbanir` - Remover banimento
        `/limpar_avisos` - Limpar avisos
        `/ver_punicoes` - Ver punições de usuário
        """
        embed.add_field(name="⚠️ Punições (Moderação)", value=punishment_commands, inline=False)
        
        # Comandos Administrativos
        admin_commands = """
        `/mensagem_custom` - Criar mensagem personalizada
        `/ajuda` - Ver este menu
        """
        embed.add_field(name="🛠️ Administrativo", value=admin_commands, inline=False)
        
        embed.set_footer(text="Use os comandos com / na frente")
        
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="stats", description="Ver estatísticas do bot")
    async def stats(self, interaction: discord.Interaction):
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        # Estatísticas gerais
        total_users = await self.bot.db.fetch_one(
            "SELECT COUNT(*) as count FROM user_profiles WHERE guild_id = ?",
            (interaction.guild_id,)
        )
        
        total_bets = await self.bot.db.fetch_one(
            "SELECT COUNT(*) as count FROM bet_history WHERE guild_id = ?",
            (interaction.guild_id,)
        )
        
        total_coins = await self.bot.db.fetch_one(
            "SELECT SUM(coins) as total FROM user_profiles WHERE guild_id = ?",
            (interaction.guild_id,)
        )
        
        shop_items = await self.bot.db.fetch_one(
            "SELECT COUNT(*) as count FROM shop_items WHERE guild_id = ?",
            (interaction.guild_id,)
        )
        
        embed = discord.Embed(
            title="📊 Estatísticas do Bot",
            color=color
        )
        
        embed.add_field(
            name="👥 Usuários Registrados",
            value=f"`{total_users['count']:,}`",
            inline=True
        )
        
        embed.add_field(
            name="🎲 Apostas Realizadas",
            value=f"`{total_bets['count']:,}`",
            inline=True
        )
        
        embed.add_field(
            name="💰 Total de Moedas",
            value=f"`{total_coins['total'] or 0:,}`",
            inline=True
        )
        
        embed.add_field(
            name="🛒 Itens na Loja",
            value=f"`{shop_items['count']}`",
            inline=True
        )
        
        embed.add_field(
            name="🤖 Servidores",
            value=f"`{len(self.bot.guilds)}`",
            inline=True
        )
        
        embed.set_footer(text=f"Bot ativo")
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(AdminCog(bot))