import discord
from discord import app_commands
from discord.ext import commands
from typing import Optional
from datetime import datetime

class BetCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    async def check_mediator_role(self, interaction: discord.Interaction) -> bool:
        """Verifica se o usuário tem cargo de mediador"""
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        
        if not config or not config['mediator_role_id']:
            await interaction.response.send_message(
                "❌ Cargo de mediador não configurado!",
                ephemeral=True
            )
            return False
            
        role = interaction.guild.get_role(config['mediator_role_id'])
        if role not in interaction.user.roles:
            await interaction.response.send_message(
                "❌ Você não tem permissão para usar este comando!",
                ephemeral=True
            )
            return False
            
        return True
    
    @app_commands.command(name="enviar_sala", description="Envia informações da sala criada")
    @app_commands.describe(
        canal="Canal da aposta",
        id_sala="ID da sala",
        senha="Senha da sala",
        tempo="Tempo para dar GO (3-7 minutos)"
    )
    async def send_room_info(self, interaction: discord.Interaction, 
                             canal: discord.TextChannel,
                             id_sala: str,
                             senha: str,
                             tempo: int):
        if not await self.check_mediator_role(interaction):
            return
            
        if tempo < 3 or tempo > 7:
            await interaction.response.send_message(
                "⚠️ O tempo deve ser entre 3 e 7 minutos!",
                ephemeral=True
            )
            return
            
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        embed = discord.Embed(
            title="🎮 Sala Criada!",
            description="A sala foi criada. Entrem e preparem-se!",
            color=color,
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(
            name="🆔 ID da Sala",
            value=f"`{id_sala}`",
            inline=False
        )
        
        embed.add_field(
            name="🔐 Senha",
            value=f"`{senha}`",
            inline=False
        )
        
        embed.add_field(
            name="⏰ Tempo para GO",
            value=f"**{tempo} minutos**",
            inline=False
        )
        
        embed.set_footer(text=f"Sala criada por {interaction.user.display_name}")
        
        await canal.send("@everyone", embed=embed)
        await interaction.response.send_message(
            f"✅ Informações da sala enviadas em {canal.mention}!",
            ephemeral=True
        )
            
    @app_commands.command(name="cancelar_aposta", description="Cancelar uma aposta")
    @app_commands.describe(canal="Canal da aposta a cancelar")
    async def cancel_bet(self, interaction: discord.Interaction, canal: discord.TextChannel):
        if not await self.check_mediator_role(interaction):
            return
            
        bet = await self.bot.db.fetch_one(
            "SELECT * FROM active_bets WHERE channel_id = ?",
            (canal.id,)
        )
        
        if not bet:
            await interaction.response.send_message(
                "❌ Nenhuma aposta encontrada neste canal!",
                ephemeral=True
            )
            return
            
        await self.bot.bet_manager.cancel_bet(bet['bet_id'])
        
        embed = discord.Embed(
            title="🚫 Aposta Cancelada",
            description=f"A aposta no canal {canal.mention} foi cancelada.",
            color=0xFF0000
        )
        
        await interaction.response.send_message(embed=embed)
        
        try:
            await canal.send(embed=embed)
        except:
            pass
            
        import asyncio
        await asyncio.sleep(10)
        try:
            await canal.delete(reason="Aposta cancelada")
        except:
            pass
            
    @app_commands.command(name="apostas_ativas", description="Lista todas as apostas ativas")
    async def active_bets(self, interaction: discord.Interaction):
        bets = await self.bot.db.fetch_all(
            "SELECT * FROM active_bets WHERE guild_id = ?",
            (interaction.guild_id,)
        )
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        embed = discord.Embed(
            title="📊 Apostas Ativas",
            color=color,
            timestamp=datetime.utcnow()
        )
        
        if not bets:
            embed.description = "Nenhuma aposta ativa no momento."
        else:
            import json
            for bet in bets:
                channel = interaction.guild.get_channel(bet['channel_id'])
                channel_mention = channel.mention if channel else f"Canal Deletado"
                
                # Pega os jogadores dos times
                team1_ids = json.loads(bet.get('team1_players', '[]'))
                team2_ids = json.loads(bet.get('team2_players', '[]'))
                
                team1_mentions = " ".join([f"<@{pid}>" for pid in team1_ids]) if team1_ids else "Aguardando"
                team2_mentions = " ".join([f"<@{pid}>" for pid in team2_ids]) if team2_ids else "Aguardando"
                
                # Pega mediador se houver
                mediator_text = "Aguardando"
                if bet.get('mediator_id'):
                    mediator_text = f"<@{bet['mediator_id']}>"
                
                # Status legível
                status_map = {
                    'waiting_mediator': '⏳ Aguardando Mediador',
                    'waiting_payment': '💳 Aguardando Pagamento',
                    'waiting': '⏳ Aguardando',
                    'in_progress': '▶️ Em Andamento',
                    'completed': '✅ Concluída'
                }
                status_text = status_map.get(bet.get('status', 'waiting'), bet.get('status', 'Desconhecido'))
                
                embed.add_field(
                    name=f"🎲 {bet['bet_type']} - ID: {bet['bet_id']}",
                    value=(
                        f"**Canal:** {channel_mention}\n"
                        f"**Valor:** R$ {bet['bet_value']:.2f}\n"
                        f"**Status:** {status_text}\n"
                        f"**👤 Mediador:** {mediator_text}\n"
                        f"**🔵 Time 1:** {team1_mentions}\n"
                        f"**🔴 Time 2:** {team2_mentions}"
                    ),
                    inline=False
                )
                
        embed.set_footer(text=f"Total: {len(bets)} aposta(s) ativa(s)")
        
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="historico_apostas", description="Ver histórico de apostas")
    @app_commands.describe(limite="Quantidade de apostas para mostrar (padrão: 10)")
    async def bet_history(self, interaction: discord.Interaction, limite: int = 10):
        history = await self.bot.db.fetch_all(
            """SELECT * FROM bet_history 
            WHERE guild_id = ? 
            ORDER BY completed_at DESC 
            LIMIT ?""",
            (interaction.guild_id, limite)
        )
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        embed = discord.Embed(
            title="📜 Histórico de Apostas",
            color=color,
            timestamp=datetime.utcnow()
        )
        
        if not history:
            embed.description = "Nenhuma aposta finalizada ainda."
        else:
            description = ""
            for i, bet in enumerate(history, 1):
                winner = interaction.guild.get_member(bet['winner_id'])
                winner_name = winner.display_name if winner else "Desconhecido"
                
                description += f"**{i}.** {winner_name} - R$ {bet['bet_value']:.2f}\n"
                
            embed.description = description
            
        embed.set_footer(text=f"Mostrando últimas {len(history)} apostas")
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(BetCog(bot))