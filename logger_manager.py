import discord
from datetime import datetime
from typing import Optional

class LoggerManager:
    def __init__(self, bot):
        self.bot = bot
        
    async def log_action(self, guild_id: int, log_channel_id: Optional[int], 
                        title: str, description: str, color: int, 
                        fields: list = None, user: discord.Member = None):
        """Registra uma ação no canal de logs"""
        if not log_channel_id:
            return
            
        channel = self.bot.get_channel(log_channel_id)
        if not channel:
            return
            
        embed = discord.Embed(
            title=title,
            description=description,
            color=color,
            timestamp=datetime.utcnow()
        )
        
        if user:
            embed.set_author(name=user.display_name, icon_url=user.display_avatar.url)
            
        if fields:
            for field in fields:
                embed.add_field(
                    name=field.get('name', 'Campo'),
                    value=field.get('value', 'Sem valor'),
                    inline=field.get('inline', True)
                )
                
        try:
            await channel.send(embed=embed)
        except:
            pass
            
    async def log_bet_created(self, guild_id: int, log_channel_id: Optional[int],
                             bet_type: str, value: float, mediator: discord.Member, 
                             color: int):
        """Registra criação de aposta"""
        await self.log_action(
            guild_id=guild_id,
            log_channel_id=log_channel_id,
            title="🎲 Nova Aposta Criada",
            description=f"Tipo: {bet_type}",
            color=color,
            fields=[
                {"name": "Valor", "value": f"R$ {value:.2f}", "inline": True},
                {"name": "Mediador", "value": mediator.mention, "inline": True}
            ],
            user=mediator
        )
        
    async def log_bet_finished(self, guild_id: int, log_channel_id: Optional[int],
                              winner: discord.Member, loser: discord.Member,
                              value: float, color: int):
        """Registra finalização de aposta"""
        await self.log_action(
            guild_id=guild_id,
            log_channel_id=log_channel_id,
            title="✅ Aposta Finalizada",
            description="Uma aposta foi concluída",
            color=color,
            fields=[
                {"name": "Vencedor", "value": winner.mention, "inline": True},
                {"name": "Perdedor", "value": loser.mention, "inline": True},
                {"name": "Valor", "value": f"R$ {value:.2f}", "inline": True}
            ]
        )
        
    async def log_queue_action(self, guild_id: int, log_channel_id: Optional[int],
                              user: discord.Member, action: str, color: int):
        """Registra ações na fila"""
        actions_text = {
            'join': '➕ Entrou na Fila',
            'leave': '➖ Saiu da Fila',
            'called': '📢 Foi Chamado'
        }
        
        await self.log_action(
            guild_id=guild_id,
            log_channel_id=log_channel_id,
            title=actions_text.get(action, 'Ação na Fila'),
            description=f"{user.mention} {action}",
            color=color,
            user=user
        )
        
    async def log_punishment(self, guild_id: int, log_channel_id: Optional[int],
                           punished: discord.Member, punisher: discord.Member,
                           action: str, reason: str, color: int):
        """Registra punições"""
        await self.log_action(
            guild_id=guild_id,
            log_channel_id=log_channel_id,
            title=f"⚠️ Punição: {action}",
            description=f"{punished.mention} foi punido",
            color=0xFF0000,
            fields=[
                {"name": "Punido por", "value": punisher.mention, "inline": True},
                {"name": "Motivo", "value": reason, "inline": False}
            ],
            user=punished
        )
        
    async def log_transaction(self, guild_id: int, log_channel_id: Optional[int],
                             user: discord.Member, transaction_type: str,
                             amount: int, description: str, color: int):
        """Registra transações de moedas"""
        emoji = "➕" if transaction_type == "add" else "➖"
        
        await self.log_action(
            guild_id=guild_id,
            log_channel_id=log_channel_id,
            title=f"{emoji} Transação de Moedas",
            description=description,
            color=color,
            fields=[
                {"name": "Usuário", "value": user.mention, "inline": True},
                {"name": "Quantidade", "value": f"{amount} moedas", "inline": True},
                {"name": "Tipo", "value": transaction_type, "inline": True}
            ],
            user=user
        )