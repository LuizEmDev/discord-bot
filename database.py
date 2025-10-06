import aiosqlite
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any

class Database:
    def __init__(self, db_path: str = "betting_bot.db"):
        self.db_path = db_path
        self.conn = None
        
    async def initialize(self):
        """Inicializa o banco de dados e cria todas as tabelas necessárias"""
        self.conn = await aiosqlite.connect(self.db_path)
        self.conn.row_factory = aiosqlite.Row
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS guild_config (
                guild_id INTEGER PRIMARY KEY,
                bet_category_id INTEGER,
                log_channel_id INTEGER,
                tax_type TEXT DEFAULT 'fixed',
                tax_value REAL DEFAULT 0,
                theme_color TEXT DEFAULT '#7289DA',
                mediator_role_id INTEGER,
                queue_mode TEXT DEFAULT 'rotation',
                win_coins INTEGER DEFAULT 100,
                bet_types TEXT
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS queue_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                bet_type TEXT,
                channel_id INTEGER,
                message_id INTEGER,
                category_id INTEGER,
                UNIQUE(guild_id, bet_type)
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS team_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                bet_type TEXT,
                player_id INTEGER,
                team_name TEXT,
                position INTEGER,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guild_id, bet_type, player_id)
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                user_id INTEGER,
                guild_id INTEGER,
                coins INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                total_bets INTEGER DEFAULT 0,
                PRIMARY KEY (user_id, guild_id)
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS active_bets (
                bet_id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                channel_id INTEGER,
                bet_type TEXT,
                players_per_team INTEGER,
                bet_value REAL,
                gif_url TEXT,
                mediator_id INTEGER,
                team1_players TEXT,
                team2_players TEXT,
                status TEXT DEFAULT 'waiting',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS shop_items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                item_name TEXT,
                item_type TEXT,
                price INTEGER,
                role_id INTEGER,
                stock INTEGER DEFAULT -1,
                description TEXT
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS punishments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                user_id INTEGER,
                warnings INTEGER DEFAULT 0,
                banned_until TIMESTAMP,
                reason TEXT,
                banned_by INTEGER
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                user_id INTEGER,
                transaction_type TEXT,
                amount INTEGER,
                description TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS bet_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bet_id INTEGER,
                guild_id INTEGER,
                winner_id INTEGER,
                loser_id INTEGER,
                bet_value REAL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await self.conn.commit()
        
    async def execute(self, query: str, params: tuple = ()):
        """Executa uma query de escrita"""
        async with self.conn.execute(query, params) as cursor:
            await self.conn.commit()
            return cursor.lastrowid
            
    async def fetch_one(self, query: str, params: tuple = ()) -> Optional[Dict]:
        """Retorna um único resultado"""
        async with self.conn.execute(query, params) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None
            
    async def fetch_all(self, query: str, params: tuple = ()) -> List[Dict]:
        """Retorna todos os resultados"""
        async with self.conn.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
            
    async def close(self):
        """Fecha a conexão com o banco"""
        if self.conn:
            await self.conn.close()