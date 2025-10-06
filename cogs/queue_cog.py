import discord
from discord import app_commands
from discord.ext import commands
from typing import List

class QueueCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="criar_filas", description="Cria sistema de filas com valores pré-definidos")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(
        categoria="Categoria onde as filas serão criadas",
        tipo_base="Tipo base (ex: 2v2, 3v3, 4v4)"
    )
    async def create_queues(self, interaction: discord.Interaction, 
                           categoria: discord.CategoryChannel,
                           tipo_base: str):
        await interaction.response.defer()
        
        try:
            valores = [1, 3, 5, 8, 10, 20, 30, 40, 50, 
                        65, 70, 80, 85, 100]
            
            bet_types = [f"{tipo_base} R$ {valor}" for valor in valores]
            
            await self.bot.config_manager.set_bet_types(interaction.guild_id, bet_types)
            
            config = await self.bot.config_manager.get_config(interaction.guild_id)
            
            created = await self.bot.queue_manager.create_queue_system(
                interaction.guild,
                categoria,
                bet_types,
                config or {}
            )
            
            embed = discord.Embed(
                title="Sistema de Filas Criado",
                description=f"**{len(created)}** tipo(s) de fila de {tipo_base} criado(s) na categoria {categoria.mention}",
                color=0x00FF00
            )
            
            embed.add_field(
                name="Valores disponíveis",
                value="R$ 1 até R$ 100 (29 opções)",
                inline=False
            )
            
            embed.set_footer(text="Os jogadores escolhem a fila pelo valor desejado")
            
            await interaction.followup.send(embed=embed)
            
            if config and config.get('log_channel_id'):
                await self.bot.logger_manager.log_action(
                    interaction.guild_id,
                    config['log_channel_id'],
                    "Sistema de Filas Criado",
                    f"Filas {tipo_base} criadas por {interaction.user.mention}",
                    0x00FF00,
                    [{"name": "Categoria", "value": categoria.name, "inline": True}],
                    interaction.user
                )
        except Exception as e:
            await interaction.followup.send(
                f"Erro ao criar filas: {str(e)}",
                ephemeral=True
            )
            print(f"Erro em criar_filas: {e}")
    
    @app_commands.command(name="deletar_todas_filas", description="Deleta TODAS as filas do servidor")
    @app_commands.checks.has_permissions(administrator=True)
    async def delete_all_queues(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        queues = await self.bot.db.fetch_all(
            "SELECT DISTINCT channel_id FROM queue_channels WHERE guild_id = ?",
            (interaction.guild_id,)
        )
        
        deleted = 0
        for queue in queues:
            try:
                channel = interaction.guild.get_channel(queue['channel_id'])
                if channel:
                    await channel.delete()
                    deleted += 1
            except:
                pass
        
        await self.bot.db.execute(
            "DELETE FROM queue_channels WHERE guild_id = ?",
            (interaction.guild_id,)
        )
        
        await self.bot.db.execute(
            "DELETE FROM team_queue WHERE guild_id = ?",
            (interaction.guild_id,)
        )
        
        await interaction.followup.send(
            f"{deleted} canais de fila deletados e banco limpo!",
            ephemeral=True
        )
    
    @app_commands.command(name="atualizar_filas", description="Atualiza manualmente todas as filas")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def update_queues(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        bet_types = await self.bot.queue_manager.get_all_queue_types(interaction.guild_id)
        
        if not bet_types:
            await interaction.followup.send("Nenhuma fila configurada!", ephemeral=True)
            return
        
        import asyncio
        tasks = [
            self.bot.queue_manager.update_queue_embed(interaction.guild_id, bet_type)
            for bet_type in bet_types
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        updated = sum(1 for r in results if r and not isinstance(r, Exception))
        
        await interaction.followup.send(
            f"{updated} filas foram atualizadas!",
            ephemeral=True
        )
        
    @app_commands.command(name="limpar_fila", description="Remove todos os times de uma fila específica")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(tipo="Nome completo da fila (ex: 2v2 R$ 5)")
    async def clear_queue(self, interaction: discord.Interaction, tipo: str):
        await self.bot.db.execute(
            "DELETE FROM team_queue WHERE guild_id = ? AND bet_type = ?",
            (interaction.guild_id, tipo)
        )
        
        embed_data = await self.bot.queue_manager.update_queue_embed(
            interaction.guild_id,
            tipo
        )
        
        if embed_data:
            embed, channel_id, message_id = embed_data
            try:
                channel = interaction.guild.get_channel(channel_id)
                if channel:
                    message = await channel.fetch_message(message_id)
                    await message.edit(embed=embed)
            except:
                pass
        
        await interaction.response.send_message(
            f"Fila **{tipo}** foi limpa!",
            ephemeral=True
        )
        
    @app_commands.command(name="ver_fila", description="Ver detalhes de uma fila")
    @app_commands.describe(tipo="Nome completo da fila (ex: 2v2 R$ 5)")
    async def view_queue(self, interaction: discord.Interaction, tipo: str):
        teams = await self.bot.queue_manager.get_queue(interaction.guild_id, tipo)
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        embed = discord.Embed(
            title=f"Fila - {tipo}",
            color=color
        )
        
        if not teams:
            embed.description = "Nenhum time na fila no momento."
        else:
            description = ""
            for team in teams:
                user = interaction.guild.get_member(team['player_id'])
                user_mention = user.mention if user else f"<@{team['player_id']}>"
                description += f"**{team['position']}.** {team['team_name']} - {user_mention}\n"
            embed.description = description
            
        embed.set_footer(text=f"Total: {len(teams)} times aguardando")
        
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="remover_da_fila", description="Remove um time específico da fila (Admin)")
    @app_commands.checks.has_permissions(manage_messages=True)
    @app_commands.describe(
        tipo="Nome completo da fila (ex: 2v2 R$ 5)",
        usuario="Usuário do time a remover"
    )
    async def remove_from_queue(self, interaction: discord.Interaction, 
                               tipo: str, usuario: discord.Member):
        success = await self.bot.queue_manager.leave_queue(
            interaction.guild_id,
            tipo,
            usuario.id
        )
        
        if success:
            embed_data = await self.bot.queue_manager.update_queue_embed(
                interaction.guild_id,
                tipo
            )
            
            if embed_data:
                embed, channel_id, message_id = embed_data
                try:
                    channel = interaction.guild.get_channel(channel_id)
                    if channel:
                        message = await channel.fetch_message(message_id)
                        await message.edit(embed=embed)
                except:
                    pass
                    
            await interaction.response.send_message(
                f"{usuario.mention} foi removido da fila **{tipo}**!",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"{usuario.mention} não está na fila **{tipo}**!",
                ephemeral=True
            )
            
    @app_commands.command(name="tipos_de_fila", description="Lista todos os tipos de fila configurados")
    async def list_queue_types(self, interaction: discord.Interaction):
        bet_types = await self.bot.queue_manager.get_all_queue_types(interaction.guild_id)
        
        if not bet_types:
            await interaction.response.send_message(
                "Nenhuma fila configurada! Use `/criar_filas` primeiro.",
                ephemeral=True
            )
            return
            
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        tipos_agrupados = {}
        for bt in bet_types:
            tipo_base = bt.split(" R$")[0] if " R$" in bt else bt
            if tipo_base not in tipos_agrupados:
                tipos_agrupados[tipo_base] = []
            tipos_agrupados[tipo_base].append(bt)
        
        embed = discord.Embed(
            title="Tipos de Fila Disponíveis",
            color=color
        )
        
        for tipo_base, filas in tipos_agrupados.items():
            valores = [f.split("R$ ")[1] for f in filas if "R$ " in f]
            embed.add_field(
                name=f"{tipo_base}",
                value=f"{len(filas)} filas (R$ {', '.join(valores[:5])}...)",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)

    @commands.Cog.listener()
    async def on_ready(self):
        """Registra views persistentes ao iniciar"""
        all_queues = await self.bot.db.fetch_all(
            "SELECT DISTINCT bet_type FROM queue_channels"
        )
        
        for queue in all_queues:
            from queue_manager import QueueJoinView
            view = QueueJoinView(queue['bet_type'], self.bot.queue_manager)
            self.bot.add_view(view)

async def setup(bot):
    await bot.add_cog(QueueCog(bot))