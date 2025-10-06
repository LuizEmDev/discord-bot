import discord
from typing import List, Optional, Dict
from datetime import datetime

class ShopManager:
    def __init__(self, db, bot):
        self.db = db
        self.bot = bot
        
    async def add_item(self, guild_id: int, name: str, item_type: str, 
                      price: int, role_id: Optional[int] = None, 
                      stock: int = -1, description: str = "") -> int:
        """Adiciona um item à loja"""
        item_id = await self.db.execute(
            """INSERT INTO shop_items 
            (guild_id, item_name, item_type, price, role_id, stock, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (guild_id, name, item_type, price, role_id, stock, description)
        )
        return item_id
        
    async def remove_item(self, item_id: int):
        """Remove um item da loja"""
        await self.db.execute(
            "DELETE FROM shop_items WHERE item_id = ?",
            (item_id,)
        )
        
    async def get_item(self, item_id: int) -> Optional[Dict]:
        """Retorna informações de um item"""
        return await self.db.fetch_one(
            "SELECT * FROM shop_items WHERE item_id = ?",
            (item_id,)
        )
        
    async def get_shop_items(self, guild_id: int) -> List[Dict]:
        """Retorna todos os itens da loja"""
        return await self.db.fetch_all(
            "SELECT * FROM shop_items WHERE guild_id = ? ORDER BY price",
            (guild_id,)
        )
        
    async def buy_item(self, user_id: int, guild_id: int, item_id: int, 
                      profile_manager) -> tuple[bool, str]:
        """Processa a compra de um item"""
        item = await self.get_item(item_id)
        
        if not item:
            return False, "Item não encontrado!"
            
        if item['stock'] == 0:
            return False, "Item sem estoque!"
            
        profile = await profile_manager.get_profile(user_id, guild_id)
        
        if profile['coins'] < item['price']:
            return False, f"Você precisa de {item['price'] - profile['coins']} moedas a mais!"
            
        success = await profile_manager.remove_coins(user_id, guild_id, item['price'])
        
        if not success:
            return False, "Erro ao processar pagamento!"
            
        if item['stock'] > 0:
            await self.db.execute(
                "UPDATE shop_items SET stock = stock - 1 WHERE item_id = ?",
                (item_id,)
            )
            
        if item['item_type'] == 'role' and item['role_id']:
            guild = self.bot.get_guild(guild_id)
            if guild:
                member = guild.get_member(user_id)
                role = guild.get_role(item['role_id'])
                if member and role:
                    try:
                        await member.add_roles(role)
                    except:
                        pass
                        
        await self.db.execute(
            """INSERT INTO transactions_log 
            (guild_id, user_id, transaction_type, amount, description)
            VALUES (?, ?, 'purchase', ?, ?)""",
            (guild_id, user_id, item['price'], f"Comprou: {item['item_name']}")
        )
        
        return True, f"Você comprou **{item['item_name']}** por {item['price']} moedas!"
        
    def format_shop_embed(self, items: List[Dict], color: int) -> discord.Embed:
        """Formata um embed com os itens da loja"""
        embed = discord.Embed(
            title="🛒 Loja de Itens",
            description="Use `/comprar <id>` para comprar um item",
            color=color,
            timestamp=datetime.utcnow()
        )
        
        if not items:
            embed.add_field(
                name="Loja Vazia",
                value="Nenhum item disponível no momento.",
                inline=False
            )
        else:
            for item in items:
                stock_text = f"Estoque: {item['stock']}" if item['stock'] > 0 else "Estoque: ∞"
                if item['stock'] == 0:
                    stock_text = "**ESGOTADO**"
                    
                type_emoji = "👑" if item['item_type'] == 'role' else "🎁"
                
                embed.add_field(
                    name=f"{type_emoji} {item['item_name']} (ID: {item['item_id']})",
                    value=f"{item['description']}\n💰 Preço: `{item['price']}` moedas\n{stock_text}",
                    inline=False
                )
                
        return embed