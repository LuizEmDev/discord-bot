from typing import List, Optional, Dict, Tuple
import discord
from datetime import datetime
import json
import re

class QueueManager:
    def __init__(self, db, bot=None):
        self.db = db
        self.bot = bot
        
    async def create_queue_system(self, guild: discord.Guild, category: discord.CategoryChannel, 
                                  bet_types: List[str], config: Dict) -> Dict[str, int]:
        """Cria sistema de filas - 1 canal com múltiplas embeds de valores (ordem decrescente)"""
        created_channels = {}
        
        # Agrupa por tipo base
        tipos_agrupados = {}
        for bet_type in bet_types:
            tipo_base = bet_type.split(" R$")[0] if " R$" in bet_type else bet_type
            if tipo_base not in tipos_agrupados:
                tipos_agrupados[tipo_base] = []
            tipos_agrupados[tipo_base].append(bet_type)
        
        # Cria 1 canal por tipo base
        for tipo_base, filas in tipos_agrupados.items():
            # Verifica se já existe canal
            existing_channel = await self.db.fetch_one(
                "SELECT channel_id FROM queue_channels WHERE guild_id = ? AND bet_type LIKE ?",
                (guild.id, f"{tipo_base}%")
            )
            
            if existing_channel:
                channel = guild.get_channel(existing_channel['channel_id'])
                if channel:
                    created_channels[tipo_base] = channel.id
                    continue
            
            # Cria canal único
            channel = await guild.create_text_channel(
                name=f"fila-{tipo_base.lower().replace(' ', '-')}",
                category=category,
                topic=f"Filas de apostas {tipo_base} - Escolha seu valor"
            )
            
            await channel.set_permissions(guild.default_role, send_messages=False)
            
            color = int(config.get('theme_color', '#7289DA').replace('#', ''), 16)
            
            # ORDENA DO MAIOR PARA O MENOR (100 -> 1)
            filas_ordenadas = sorted(filas, key=lambda x: float(re.search(r'R\$\s*(\d+)', x).group(1)) if re.search(r'R\$\s*(\d+)', x) else 0, reverse=True)
            
            # Cria uma embed para CADA valor (do maior ao menor)
            for fila in filas_ordenadas:
                # Extrai valor
                match = re.search(r'R\$\s*(\d+)', fila)
                valor = int(match.group(1)) if match else 0
                
                embed = discord.Embed(
                    title=f"🎲 {fila}",
                    description="**Times aguardando partida:**\n\n*Nenhum time na fila*",
                    color=color,
                    timestamp=datetime.utcnow()
                )
                embed.add_field(name="📊 Times na Fila", value="0", inline=True)
                embed.add_field(name="💰 Valor", value=f"R$ {valor}", inline=True)
                embed.set_footer(text="Clique no botão abaixo para entrar nesta fila")
                
                view = QueueJoinView(fila, self)
                message = await channel.send(embed=embed, view=view)
                
                # Salva no banco
                await self.db.execute(
                    """INSERT OR IGNORE INTO queue_channels 
                    (guild_id, bet_type, channel_id, message_id, category_id) 
                    VALUES (?, ?, ?, ?, ?)""",
                    (guild.id, fila, channel.id, message.id, category.id)
                )
            
            created_channels[tipo_base] = channel.id
            
        return created_channels
        
    async def join_queue_as_team(self, guild_id: int, bet_type: str, 
                                 player_id: int, team_name: Optional[str] = None) -> Tuple[bool, str]:
        """Adiciona um JOGADOR à fila - PERMITE MÚLTIPLAS FILAS SIMULTÂNEAS"""
        
        # Verifica se já está NESTA fila específica
        existing = await self.db.fetch_one(
            """SELECT * FROM team_queue 
            WHERE guild_id = ? AND bet_type = ? AND player_id = ?""",
            (guild_id, bet_type, player_id)
        )
        
        if existing:
            return False, "Você já está nesta fila!"
        
        # Pega a posição NESTA fila específica
        max_pos = await self.db.fetch_one(
            """SELECT MAX(position) as max_pos FROM team_queue 
            WHERE guild_id = ? AND bet_type = ?""",
            (guild_id, bet_type)
        )
        next_position = (max_pos['max_pos'] or 0) + 1
        
        # Nome do time será o nome do jogador
        player_name = team_name or f"Jogador {next_position}"
        
        # Insere na fila EXATA (permite estar em outras filas também)
        await self.db.execute(
            """INSERT INTO team_queue 
            (guild_id, bet_type, player_id, position, team_name, joined_at)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (guild_id, bet_type, player_id, next_position, 
             player_name, datetime.utcnow())
        )
        
        # Atualiza a embed DESTA fila específica
        await self.update_queue_embed(guild_id, bet_type)
        
        # VERIFICA SE HÁ 2 TIMES NESTA FILA ESPECÍFICA E INICIA AUTOMATICAMENTE
        if next_position >= 2 and self.bot:
            await self.check_and_start_match(guild_id, bet_type)
        
        return True, f"Você entrou na fila na posição {next_position}!"
    
    async def check_and_start_match(self, guild_id: int, bet_type: str):
        """Verifica se há 2 times NA MESMA FILA EXATA e inicia automaticamente"""
        
        # BUSCA APENAS DESTA FILA ESPECÍFICA
        teams = await self.db.fetch_all(
            """SELECT * FROM team_queue 
            WHERE guild_id = ? AND bet_type = ? 
            ORDER BY position LIMIT 2""",
            (guild_id, bet_type)
        )
        
        if len(teams) < 2:
            return
        
        # Pega configuração
        config = await self.db.fetch_one(
            "SELECT * FROM guild_config WHERE guild_id = ?",
            (guild_id,)
        )
        
        if not config:
            return
        
        guild = self.bot.get_guild(guild_id)
        if not guild:
            return
        
        # Cria o chat intermediário para mediadores COM A FILA EXATA
        await self.bot.bet_manager.create_mediator_channel(guild, bet_type, teams[0], teams[1], config)
        
    async def leave_queue(self, guild_id: int, bet_type: str, player_id: int) -> bool:
        """Remove um time da fila ESPECÍFICA"""
        team = await self.db.fetch_one(
            """SELECT position FROM team_queue 
            WHERE guild_id = ? AND bet_type = ? AND player_id = ?""",
            (guild_id, bet_type, player_id)
        )
        
        if not team:
            return False
        
        # Remove da fila
        await self.db.execute(
            """DELETE FROM team_queue 
            WHERE guild_id = ? AND bet_type = ? AND player_id = ?""",
            (guild_id, bet_type, player_id)
        )
        
        # Reordena APENAS ESTA FILA
        await self.db.execute(
            """UPDATE team_queue SET position = position - 1 
            WHERE guild_id = ? AND bet_type = ? AND position > ?""",
            (guild_id, bet_type, team['position'])
        )
        
        # Atualiza embed
        await self.update_queue_embed(guild_id, bet_type)
        
        return True
        
    async def get_next_match(self, guild_id: int, bet_type: str) -> Optional[Tuple[Dict, Dict]]:
        """Pega os 2 primeiros times DA FILA ESPECÍFICA"""
        teams = await self.db.fetch_all(
            """SELECT * FROM team_queue 
            WHERE guild_id = ? AND bet_type = ? 
            ORDER BY position LIMIT 2""",
            (guild_id, bet_type)
        )
        
        if len(teams) < 2:
            return None
            
        return teams[0], teams[1]
        
    async def remove_teams_from_queue(self, guild_id: int, bet_type: str, 
                                     player1_id: int, player2_id: int):
        """Remove 2 times DA FILA ESPECÍFICA após criar partida E remove de todas as outras filas também"""
        
        # Remove os jogadores DESTA fila específica
        await self.db.execute(
            """DELETE FROM team_queue 
            WHERE guild_id = ? AND bet_type = ? AND player_id IN (?, ?)""",
            (guild_id, bet_type, player1_id, player2_id)
        )
        
        # Remove os jogadores de TODAS as outras filas também
        await self.db.execute(
            """DELETE FROM team_queue 
            WHERE guild_id = ? AND player_id IN (?, ?)""",
            (guild_id, player1_id, player2_id)
        )
        
        # Reordena ESTA fila
        remaining = await self.db.fetch_all(
            """SELECT player_id FROM team_queue 
            WHERE guild_id = ? AND bet_type = ? 
            ORDER BY position""",
            (guild_id, bet_type)
        )
        
        for idx, team in enumerate(remaining, 1):
            await self.db.execute(
                """UPDATE team_queue SET position = ? 
                WHERE guild_id = ? AND bet_type = ? AND player_id = ?""",
                (idx, guild_id, bet_type, team['player_id'])
            )
        
        # Atualiza embed DESTA fila
        await self.update_queue_embed(guild_id, bet_type)
        
        # Atualiza embeds de TODAS as outras filas que possam ter sido afetadas
        all_bet_types = await self.get_all_queue_types(guild_id)
        for other_bet_type in all_bet_types:
            if other_bet_type != bet_type:
                await self.update_queue_embed(guild_id, other_bet_type)
        
    async def update_queue_embed(self, guild_id: int, bet_type: str):
        """Atualiza a embed DA FILA ESPECÍFICA - SEMPRE ATUALIZA"""
        
        # Pega informações do canal e mensagem
        queue_info = await self.db.fetch_one(
            """SELECT channel_id, message_id FROM queue_channels 
            WHERE guild_id = ? AND bet_type = ?""",
            (guild_id, bet_type)
        )
        
        if not queue_info:
            return None
        
        # Pega APENAS os times DESTA fila específica
        teams = await self.db.fetch_all(
            """SELECT * FROM team_queue 
            WHERE guild_id = ? AND bet_type = ? 
            ORDER BY position""",
            (guild_id, bet_type)
        )
        
        # Monta descrição
        if not teams:
            description = "**Times aguardando partida:**\n\n*Nenhum time na fila*"
        else:
            description = "**Jogadores aguardando partida:**\n\n"
            for team in teams:
                description += f"**{team['position']}.** <@{team['player_id']}>\n"
        
        # Pega cor
        config = await self.db.fetch_one(
            "SELECT theme_color FROM guild_config WHERE guild_id = ?",
            (guild_id,)
        )
        color = int(config['theme_color'].replace('#', ''), 16) if config and config.get('theme_color') else 0x7289DA
        
        # Extrai valor
        match = re.search(r'R\$\s*(\d+)', bet_type)
        valor = int(match.group(1)) if match else 0
        
        # Cria embed atualizada
        embed = discord.Embed(
            title=f"🎲 {bet_type}",
            description=description,
            color=color,
            timestamp=datetime.utcnow()
        )
        embed.add_field(name="📊 Times na Fila", value=str(len(teams)), inline=True)
        embed.add_field(name="💰 Valor", value=f"R$ {valor}", inline=True)
        embed.set_footer(text="Clique no botão abaixo para entrar nesta fila")
        
        # Atualiza a mensagem
        if self.bot:
            try:
                channel = self.bot.get_channel(queue_info['channel_id'])
                if channel:
                    message = await channel.fetch_message(queue_info['message_id'])
                    view = QueueJoinView(bet_type, self)
                    await message.edit(embed=embed, view=view)
            except Exception as e:
                print(f"Erro ao atualizar embed: {e}")
        
        return embed, queue_info['channel_id'], queue_info['message_id']
        
    async def get_queue(self, guild_id: int, bet_type: str) -> List[Dict]:
        """Retorna todos os times DA FILA ESPECÍFICA"""
        return await self.db.fetch_all(
            """SELECT * FROM team_queue 
            WHERE guild_id = ? AND bet_type = ? 
            ORDER BY position""",
            (guild_id, bet_type)
        )
        
    async def get_all_queue_types(self, guild_id: int) -> List[str]:
        """Retorna todos os tipos de fila configurados"""
        result = await self.db.fetch_all(
            "SELECT DISTINCT bet_type FROM queue_channels WHERE guild_id = ?",
            (guild_id,)
        )
        return [r['bet_type'] for r in result]


class QueueJoinView(discord.ui.View):
    def __init__(self, bet_type: str, queue_manager):
        super().__init__(timeout=None)
        self.bet_type = bet_type
        self.queue_manager = queue_manager
        
    @discord.ui.button(label="🎮 Entrar na Fila", style=discord.ButtonStyle.green, custom_id="join_queue_btn")
    async def join_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Entra direto sem pedir nome
        success, message = await self.queue_manager.join_queue_as_team(
            interaction.guild_id,
            self.bet_type,
            interaction.user.id,
            None  # Sem nome de time
        )
        
        await interaction.response.send_message(
            message,
            ephemeral=True
        )
        
    @discord.ui.button(label="❌ Sair da Fila", style=discord.ButtonStyle.red, custom_id="leave_queue_btn")
    async def leave_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        success = await self.queue_manager.leave_queue(
            interaction.guild_id,
            self.bet_type,
            interaction.user.id
        )
        
        if success:
            await interaction.response.send_message(
                "Você saiu da fila!",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                "Você não está nesta fila!",
                ephemeral=True
            )