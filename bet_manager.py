import discord
from discord import ui
from typing import List, Optional, Dict
import json
from datetime import datetime
import re

class BetManager:
    def __init__(self, db, bot):
        self.db = db
        self.bot = bot
        
    def extract_bet_value_from_name(self, bet_type: str) -> float:
        """Extrai o valor da aposta do nome da fila"""
        match = re.search(r'R\$\s*(\d+(?:[,\.]\d+)?)', bet_type)
        if match:
            return float(match.group(1).replace(',', '.'))
        return 0.0
    
    async def create_mediator_channel(self, guild: discord.Guild, bet_type: str, 
                                     team1: Dict, team2: Dict, config: Dict) -> Optional[discord.TextChannel]:
        """Cria canal intermediário para mediadores aceitarem a aposta"""
        
        bet_value = self.extract_bet_value_from_name(bet_type)
        
        if bet_value <= 0:
            return None
        
        mediator_role_id = config.get('mediator_role_id')
        category_id = config.get('bet_category_id')
        
        if not category_id:
            return None
            
        category = guild.get_channel(category_id)
        if not category:
            return None
        
        # Cria canal de mediação
        channel_name = f"mediacao-{bet_type.lower()}-{team1['team_name'][:10]}-vs-{team2['team_name'][:10]}"
        channel_name = channel_name.replace(' ', '-').replace('$', '')
        
        channel = await guild.create_text_channel(
            name=channel_name,
            category=category
        )
        
        # Permissões: jogadores e mediadores podem ver
        await channel.set_permissions(guild.default_role, view_channel=False)
        
        player1 = guild.get_member(team1['player_id'])
        player2 = guild.get_member(team2['player_id'])
        
        if player1:
            await channel.set_permissions(player1, view_channel=True, send_messages=True)
        if player2:
            await channel.set_permissions(player2, view_channel=True, send_messages=True)
            
        if mediator_role_id:
            mediator_role = guild.get_role(mediator_role_id)
            if mediator_role:
                await channel.set_permissions(mediator_role, view_channel=True, send_messages=True)
        
        color = int(config.get('theme_color', '#7289DA').replace('#', ''), 16)
        tax = config.get('tax_value', 0.40)
        total_value = bet_value + tax
        
        # Embed para mediadores
        embed = discord.Embed(
            title="⚔️ Nova Aposta Aguardando Mediador",
            description=f"**{team1['team_name']}** vs **{team2['team_name']}**\n\nUm mediador precisa aceitar essa partida!",
            color=color,
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(name="💰 Valor", value=f"R$ {bet_value:.2f}", inline=True)
        embed.add_field(name="💵 Taxa", value=f"R$ {tax:.2f}", inline=True)
        embed.add_field(name="💳 Total", value=f"**R$ {total_value:.2f}**", inline=True)
        
        embed.add_field(
            name=f"🔵 Jogador 1", 
            value=f"<@{team1['player_id']}>",
            inline=True
        )
        
        embed.add_field(
            name=f"🔴 Jogador 2", 
            value=f"<@{team2['player_id']}>",
            inline=True
        )
        
        embed.add_field(name="🎲 Tipo", value=bet_type, inline=True)
        
        embed.set_footer(text="⏳ Aguardando mediador aceitar...")
        
        # Salva no banco temporariamente
        bet_id = await self.db.execute(
            """INSERT INTO active_bets 
            (guild_id, channel_id, bet_type, bet_value, team1_players, team2_players, status)
            VALUES (?, ?, ?, ?, ?, ?, 'waiting_mediator')""",
            (guild.id, channel.id, bet_type, bet_value, 
             json.dumps([team1['player_id']]), json.dumps([team2['player_id']]))
        )
        
        # View com botões para mediadores
        view = MediatorAcceptView(bet_id, bet_type, team1, team2, config, self, guild.id)
        
        mediator_mention = f"<@&{mediator_role_id}>" if mediator_role_id else "@MEDIADOR"
        await channel.send(
            f"{mediator_mention} {player1.mention} {player2.mention}",
            embed=embed,
            view=view
        )
        
        # Remove os jogadores da fila
        await self.bot.queue_manager.remove_teams_from_queue(
            guild.id, bet_type, team1['player_id'], team2['player_id']
        )
        
        return channel
        
    async def create_bet_channel(self, guild: discord.Guild, bet_type: str, 
                                team1: Dict, team2: Dict, config: Dict, 
                                mediator_id: int, mediation_channel_id: int) -> Optional[discord.TextChannel]:
        """Cria o canal final da aposta após mediador aceitar"""
        
        bet_value = self.extract_bet_value_from_name(bet_type)
        
        if bet_value <= 0:
            return None
        
        category_id = config.get('bet_category_id')
        if not category_id:
            return None
            
        category = guild.get_channel(category_id)
        if not category:
            return None
        
        # Cria canal da aposta
        channel_name = f"aposta-{bet_type.lower()}-{team1['team_name'][:10]}-vs-{team2['team_name'][:10]}"
        channel_name = channel_name.replace(' ', '-').replace('$', '')
        
        channel = await guild.create_text_channel(
            name=channel_name,
            category=category
        )
        
        await channel.set_permissions(guild.default_role, view_channel=False)
        
        player1 = guild.get_member(team1['player_id'])
        player2 = guild.get_member(team2['player_id'])
        mediator = guild.get_member(mediator_id)
        
        if player1:
            await channel.set_permissions(player1, view_channel=True, send_messages=True)
        if player2:
            await channel.set_permissions(player2, view_channel=True, send_messages=True)
        if mediator:
            await channel.set_permissions(mediator, view_channel=True, send_messages=True)
        
        color = int(config.get('theme_color', '#7289DA').replace('#', ''), 16)
        tax = config.get('tax_value', 0.40)
        total_value = bet_value + tax
        
        embed = discord.Embed(
            title=f"⚔️ Aposta {bet_type}",
            description=f"**{team1['team_name']}** vs **{team2['team_name']}**",
            color=color,
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(name="💰 Valor da Aposta", value=f"R$ {bet_value:.2f}", inline=True)
        embed.add_field(name="💵 Taxa", value=f"R$ {tax:.2f}", inline=True)
        embed.add_field(name="💳 Total a Pagar", value=f"**R$ {total_value:.2f}**", inline=True)
        
        embed.add_field(
            name=f"🔵 Jogador 1", 
            value=player1.mention if player1 else "Desconhecido",
            inline=True
        )
        
        embed.add_field(
            name=f"🔴 Jogador 2", 
            value=player2.mention if player2 else "Desconhecido",
            inline=True
        )
        
        embed.add_field(
            name="👤 Mediador", 
            value=mediator.mention if mediator else "Desconhecido",
            inline=True
        )
        
        embed.set_footer(text="Aguardando confirmação de pagamentos...")
        
        # Atualiza no banco
        bet_id = await self.db.fetch_one(
            "SELECT bet_id FROM active_bets WHERE channel_id = ?",
            (mediation_channel_id,)
        )
        
        if bet_id:
            await self.db.execute(
                """UPDATE active_bets 
                SET channel_id = ?, status = 'waiting_payment', mediator_id = ?
                WHERE bet_id = ?""",
                (channel.id, mediator_id, bet_id['bet_id'])
            )
            
            view = BetControlView(bet_id['bet_id'], config, self, guild.id, team1['player_id'], team2['player_id'])
            await channel.send(embed=embed, view=view)
        
        # Deleta o canal de mediação
        try:
            mediation_channel = guild.get_channel(mediation_channel_id)
            if mediation_channel:
                await mediation_channel.delete(reason="Aposta iniciada")
        except:
            pass
        
        return channel
        
    async def finalize_bet(self, bet_id: int, winner_team: int, config: Dict):
        """Finaliza uma aposta e distribui recompensas"""
        bet = await self.db.fetch_one(
            "SELECT * FROM active_bets WHERE bet_id = ?",
            (bet_id,)
        )
        
        if not bet:
            return False
            
        winners = json.loads(bet[f'team{winner_team}_players'] or "[]")
        losers_team = 2 if winner_team == 1 else 1
        losers = json.loads(bet[f'team{losers_team}_players'] or "[]")
        
        win_coins = config.get('win_coins', 100)
        
        for winner_id in winners:
            await self.db.execute(
                """INSERT INTO user_profiles (user_id, guild_id, coins, wins, total_bets)
                VALUES (?, ?, ?, 1, 1)
                ON CONFLICT(user_id, guild_id) DO UPDATE SET
                coins = coins + ?, wins = wins + 1, total_bets = total_bets + 1""",
                (winner_id, bet['guild_id'], win_coins, win_coins)
            )
            
            await self.db.execute(
                "INSERT INTO bet_history (bet_id, guild_id, winner_id, bet_value) VALUES (?, ?, ?, ?)",
                (bet_id, bet['guild_id'], winner_id, bet['bet_value'])
            )
            
        for loser_id in losers:
            await self.db.execute(
                """INSERT INTO user_profiles (user_id, guild_id, losses, total_bets)
                VALUES (?, ?, 1, 1)
                ON CONFLICT(user_id, guild_id) DO UPDATE SET
                losses = losses + 1, total_bets = total_bets + 1""",
                (loser_id, bet['guild_id'])
            )
            
        await self.db.execute(
            "DELETE FROM active_bets WHERE bet_id = ?",
            (bet_id,)
        )
        
        return True
        
    async def cancel_bet(self, bet_id: int):
        """Cancela uma aposta"""
        await self.db.execute(
            "DELETE FROM active_bets WHERE bet_id = ?",
            (bet_id,)
        )


class MediatorAcceptView(ui.View):
    """View para mediadores aceitarem a aposta"""
    def __init__(self, bet_id: int, bet_type: str, team1: Dict, team2: Dict, 
                 config: Dict, manager, guild_id: int):
        super().__init__(timeout=None)
        self.bet_id = bet_id
        self.bet_type = bet_type
        self.team1 = team1
        self.team2 = team2
        self.config = config
        self.manager = manager
        self.guild_id = guild_id
        self.mediator_role_id = config.get('mediator_role_id')
        self.accepted_mediator = None
        
    async def check_mediator(self, interaction: discord.Interaction) -> bool:
        """Verifica se o usuário é mediador"""
        if not self.mediator_role_id:
            await interaction.response.send_message(
                "❌ Cargo de mediador não configurado!",
                ephemeral=True
            )
            return False
            
        role = interaction.guild.get_role(self.mediator_role_id)
        if role not in interaction.user.roles:
            await interaction.response.send_message(
                "❌ Apenas mediadores podem aceitar apostas!",
                ephemeral=True
            )
            return False
        return True
        
    @ui.button(label="✅ Aceitar Mediar", style=discord.ButtonStyle.green, custom_id="accept_mediate")
    async def accept_mediate(self, interaction: discord.Interaction, button: ui.Button):
        if not await self.check_mediator(interaction):
            return
        
        if self.accepted_mediator:
            await interaction.response.send_message(
                f"❌ Esta aposta já foi aceita por <@{self.accepted_mediator}>!",
                ephemeral=True
            )
            return
        
        self.accepted_mediator = interaction.user.id
        
        # Desabilita o botão de aceitar e habilita o de iniciar
        button.disabled = True
        for item in self.children:
            if isinstance(item, ui.Button) and item.custom_id == "start_bet":
                item.disabled = False
        
        await interaction.response.edit_message(view=self)
        await interaction.followup.send(
            f"✅ {interaction.user.mention} aceitou mediar esta aposta! Clique em **Iniciar Aposta** quando estiver pronto.",
            ephemeral=False
        )
        
    @ui.button(label="🚀 Iniciar Aposta", style=discord.ButtonStyle.primary, custom_id="start_bet", disabled=True)
    async def start_bet(self, interaction: discord.Interaction, button: ui.Button):
        if not await self.check_mediator(interaction):
            return
        
        if interaction.user.id != self.accepted_mediator:
            await interaction.response.send_message(
                f"❌ Apenas <@{self.accepted_mediator}> pode iniciar esta aposta!",
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Cria o canal final da aposta
        channel = await self.manager.create_bet_channel(
            interaction.guild,
            self.bet_type,
            self.team1,
            self.team2,
            self.config,
            self.accepted_mediator,
            interaction.channel_id
        )
        
        if channel:
            await interaction.followup.send(
                f"🎮 Aposta iniciada em {channel.mention}!",
                ephemeral=False
            )
        else:
            await interaction.followup.send(
                "❌ Erro ao criar canal da aposta!",
                ephemeral=True
            )


class BetControlView(ui.View):
    """View para controlar a aposta - APENAS MEDIADORES"""
    def __init__(self, bet_id: int, config: Dict, manager, guild_id: int, player1_id: int, player2_id: int):
        super().__init__(timeout=None)
        self.bet_id = bet_id
        self.config = config
        self.manager = manager
        self.guild_id = guild_id
        self.player1_id = player1_id
        self.player2_id = player2_id
        self.mediator_role_id = config.get('mediator_role_id')
        self.winner_team = None
        
    async def check_mediator(self, interaction: discord.Interaction) -> bool:
        """Verifica se o usuário é mediador"""
        if not self.mediator_role_id:
            await interaction.response.send_message(
                "❌ Cargo de mediador não configurado!",
                ephemeral=True
            )
            return False
            
        role = interaction.guild.get_role(self.mediator_role_id)
        if role not in interaction.user.roles:
            await interaction.response.send_message(
                "❌ Apenas mediadores podem usar estes botões!",
                ephemeral=True
            )
            return False
        return True
        
    @ui.button(label="🔵 Jogador 1 Venceu", style=discord.ButtonStyle.primary, custom_id="winner_player1")
    async def declare_winner_1(self, interaction: discord.Interaction, button: ui.Button):
        if not await self.check_mediator(interaction):
            return
        
        self.winner_team = 1
        
        # Desabilita ambos botões de vencedor
        for item in self.children:
            if item.custom_id in ["winner_player1", "winner_player2"]:
                item.disabled = True
            if item.custom_id == "finalize_bet":
                item.disabled = False
        
        player1 = interaction.guild.get_member(self.player1_id)
        
        await interaction.response.edit_message(view=self)
        await interaction.followup.send(
            f"🏆 {player1.mention if player1 else 'Jogador 1'} declarado vencedor por {interaction.user.mention}!\nClique em **Finalizar Aposta** para entregar as moedas.",
            ephemeral=False
        )
        
    @ui.button(label="🔴 Jogador 2 Venceu", style=discord.ButtonStyle.primary, custom_id="winner_player2")
    async def declare_winner_2(self, interaction: discord.Interaction, button: ui.Button):
        if not await self.check_mediator(interaction):
            return
        
        self.winner_team = 2
        
        # Desabilita ambos botões de vencedor
        for item in self.children:
            if item.custom_id in ["winner_player1", "winner_player2"]:
                item.disabled = True
            if item.custom_id == "finalize_bet":
                item.disabled = False
        
        player2 = interaction.guild.get_member(self.player2_id)
        
        await interaction.response.edit_message(view=self)
        await interaction.followup.send(
            f"🏆 {player2.mention if player2 else 'Jogador 2'} declarado vencedor por {interaction.user.mention}!\nClique em **Finalizar Aposta** para entregar as moedas.",
            ephemeral=False
        )
        
    @ui.button(label="✅ Finalizar Aposta", style=discord.ButtonStyle.success, custom_id="finalize_bet", disabled=True)
    async def finalize_bet_button(self, interaction: discord.Interaction, button: ui.Button):
        if not await self.check_mediator(interaction):
            return
        
        if not self.winner_team:
            await interaction.response.send_message(
                "❌ Declare um vencedor primeiro!",
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Finaliza a aposta e entrega as moedas
        success = await self.manager.finalize_bet(
            self.bet_id,
            self.winner_team,
            self.config
        )
        
        if success:
            winner_id = self.player1_id if self.winner_team == 1 else self.player2_id
            loser_id = self.player2_id if self.winner_team == 1 else self.player1_id
            
            winner = interaction.guild.get_member(winner_id)
            loser = interaction.guild.get_member(loser_id)
            
            bet = await self.manager.db.fetch_one(
                "SELECT * FROM bet_history WHERE bet_id = ? ORDER BY id DESC LIMIT 1",
                (self.bet_id,)
            )
            
            color = int(self.config.get('theme_color', '#7289DA').replace('#', ''), 16)
            
            embed = discord.Embed(
                title="🏆 Aposta Finalizada",
                description=f"**Jogador {self.winner_team}** venceu!",
                color=color
            )
            
            embed.add_field(
                name="✅ Vencedor",
                value=winner.mention if winner else "Desconhecido",
                inline=False
            )
            
            embed.add_field(
                name="❌ Perdedor",
                value=loser.mention if loser else "Desconhecido",
                inline=False
            )
            
            embed.add_field(
                name="💰 Prêmio Entregue",
                value=f"{self.config.get('win_coins', 100)} moedas",
                inline=True
            )
            
            await interaction.followup.send(embed=embed)
            
            # Deleta o canal após 30 segundos
            import asyncio
            await asyncio.sleep(30)
            try:
                await interaction.channel.delete(reason="Aposta finalizada")
            except:
                pass
        else:
            await interaction.followup.send(
                "❌ Erro ao finalizar aposta!",
                ephemeral=True
            )