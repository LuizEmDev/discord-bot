from typing import Optional, Dict, List
import discord

class ConfigManager:
    def __init__(self, db):
        self.db = db
        
    async def get_config(self, guild_id: int) -> Optional[Dict]:
        """Retorna a configuração do servidor"""
        return await self.db.fetch_one(
            "SELECT * FROM guild_config WHERE guild_id = ?",
            (guild_id,)
        )
        
    async def init_config(self, guild_id: int):
        """Inicializa a configuração padrão para um servidor"""
        config = await self.get_config(guild_id)
        if not config:
            await self.db.execute(
                "INSERT INTO guild_config (guild_id) VALUES (?)",
                (guild_id,)
            )
            
    async def set_bet_category(self, guild_id: int, category_id: int):
        """Define a categoria para canais de apostas"""
        await self.init_config(guild_id)
        await self.db.execute(
            "UPDATE guild_config SET bet_category_id = ? WHERE guild_id = ?",
            (category_id, guild_id)
        )
        
    async def set_log_channel(self, guild_id: int, channel_id: int):
        """Define o canal de logs"""
        await self.init_config(guild_id)
        await self.db.execute(
            "UPDATE guild_config SET log_channel_id = ? WHERE guild_id = ?",
            (channel_id, guild_id)
        )
        
    async def set_tax(self, guild_id: int, tax_value: float = 0.40):
        """Define a taxa fixa sobre apostas (padrão R$ 0,40)"""
        await self.init_config(guild_id)
        await self.db.execute(
            "UPDATE guild_config SET tax_value = ? WHERE guild_id = ?",
            (tax_value, guild_id)
        )
        
    async def set_theme_color(self, guild_id: int, color: str):
        """Define a cor tema em hexadecimal"""
        await self.init_config(guild_id)
        await self.db.execute(
            "UPDATE guild_config SET theme_color = ? WHERE guild_id = ?",
            (color, guild_id)
        )
        
    async def set_mediator_role(self, guild_id: int, role_id: int):
        """Define o cargo de mediador"""
        await self.init_config(guild_id)
        await self.db.execute(
            "UPDATE guild_config SET mediator_role_id = ? WHERE guild_id = ?",
            (role_id, guild_id)
        )
        
    async def set_queue_mode(self, guild_id: int, mode: str):
        """Define o modo da fila (rotation ou remove)"""
        await self.init_config(guild_id)
        await self.db.execute(
            "UPDATE guild_config SET queue_mode = ? WHERE guild_id = ?",
            (mode, guild_id)
        )
        
    async def set_win_coins(self, guild_id: int, coins: int):
        """Define quantas moedas o vencedor recebe"""
        await self.init_config(guild_id)
        await self.db.execute(
            "UPDATE guild_config SET win_coins = ? WHERE guild_id = ?",
            (coins, guild_id)
        )
        
    def get_color(self, config: Dict) -> int:
        """Converte cor hexadecimal para int do Discord"""
        if not config or not config.get('theme_color'):
            return 0x7289DA
        try:
            return int(config['theme_color'].replace('#', ''), 16)
        except:
            return 0x7289DA
            
    def calculate_total_with_tax(self, bet_value: float, config: Dict) -> float:
        """Calcula o valor total da aposta com taxa fixa de R$ 0,40"""
        if not config:
            return bet_value + 0.40
            
        tax_value = config.get('tax_value', 0.40)
        return bet_value + tax_value
    
    async def set_bet_types(self, guild_id: int, bet_types: List[str]):
        """Define os tipos de apostas disponíveis"""
        await self.init_config(guild_id)
        import json
        await self.db.execute(
            "UPDATE guild_config SET bet_types = ? WHERE guild_id = ?",
            (json.dumps(bet_types), guild_id)
        )
    
    async def get_bet_types(self, guild_id: int) -> List[str]:
        """Retorna os tipos de apostas configurados"""
        config = await self.get_config(guild_id)
        if not config or not config.get('bet_types'):
            return ["2v2", "3v3", "4v4", "5v5"]
        
        import json
        return json.loads(config['bet_types'])