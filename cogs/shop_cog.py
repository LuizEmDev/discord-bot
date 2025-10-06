import discord
from discord import app_commands
from discord.ext import commands
from typing import Optional

class ShopCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="loja", description="Ver itens disponíveis na loja")
    async def shop(self, interaction: discord.Interaction):
        items = await self.bot.shop_manager.get_shop_items(interaction.guild_id)
        
        config = await self.bot.config_manager.get_config(interaction.guild_id)
        color = self.bot.config_manager.get_color(config)
        
        embed = self.bot.shop_manager.format_shop_embed(items, color)
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="comprar", description="Comprar um item da loja")
    @app_commands.describe(item_id="ID do item que deseja comprar")
    async def buy(self, interaction: discord.Interaction, item_id: int):
        is_banned, reason = await self.bot.punishment_manager.is_banned(
            interaction.user.id, interaction.guild_id
        )
        
        if is_banned:
            await interaction.response.send_message(
                f"❌ Você está banido! Motivo: {reason}",
                ephemeral=True
            )
            return
            
        success, message = await self.bot.shop_manager.buy_item(
            interaction.user.id,
            interaction.guild_id,
            item_id,
            self.bot.profile_manager
        )
        
        if success:
            config = await self.bot.config_manager.get_config(interaction.guild_id)
            color = self.bot.config_manager.get_color(config)
            
            embed = discord.Embed(
                title="✅ Compra Realizada",
                description=message,
                color=color
            )
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message(f"❌ {message}", ephemeral=True)
            
    @app_commands.command(name="adicionar_item", description="Adicionar item à loja")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(
        nome="Nome do item",
        tipo="Tipo do item",
        preco="Preço em moedas",
        descricao="Descrição do item",
        cargo="Cargo (apenas para itens do tipo cargo)",
        estoque="Estoque (-1 para ilimitado)"
    )
    @app_commands.choices(tipo=[
        app_commands.Choice(name="Cargo", value="role"),
        app_commands.Choice(name="Item Virtual", value="virtual")
    ])
    async def add_item(self, interaction: discord.Interaction, nome: str, 
                      tipo: app_commands.Choice[str], preco: int, descricao: str,
                      cargo: Optional[discord.Role] = None, estoque: int = -1):
        if preco <= 0:
            await interaction.response.send_message(
                "❌ Preço deve ser maior que 0!",
                ephemeral=True
            )
            return
            
        if tipo.value == "role" and not cargo:
            await interaction.response.send_message(
                "❌ Você deve especificar um cargo para itens do tipo 'cargo'!",
                ephemeral=True
            )
            return
            
        role_id = cargo.id if cargo else None
        
        item_id = await self.bot.shop_manager.add_item(
            interaction.guild_id,
            nome,
            tipo.value,
            preco,
            role_id,
            estoque,
            descricao
        )
        
        embed = discord.Embed(
            title="✅ Item Adicionado",
            description=f"**{nome}** foi adicionado à loja!",
            color=0x00FF00
        )
        
        embed.add_field(name="ID", value=item_id, inline=True)
        embed.add_field(name="Tipo", value=tipo.name, inline=True)
        embed.add_field(name="Preço", value=f"{preco} moedas", inline=True)
        embed.add_field(name="Estoque", value="Ilimitado" if estoque == -1 else estoque, inline=True)
        
        if cargo:
            embed.add_field(name="Cargo", value=cargo.mention, inline=True)
            
        await interaction.response.send_message(embed=embed)
        
    @app_commands.command(name="remover_item", description="Remover item da loja")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(item_id="ID do item")
    async def remove_item(self, interaction: discord.Interaction, item_id: int):
        item = await self.bot.shop_manager.get_item(item_id)
        
        if not item:
            await interaction.response.send_message(
                "❌ Item não encontrado!",
                ephemeral=True
            )
            return
            
        await self.bot.shop_manager.remove_item(item_id)
        
        embed = discord.Embed(
            title="✅ Item Removido",
            description=f"**{item['item_name']}** foi removido da loja!",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(ShopCog(bot))