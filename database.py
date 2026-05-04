import sqlite3
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import pytz
from config import MOSCOW_TZ

class Database:
    def __init__(self, db_name="MTlogs.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.init_tables()
    
    def _now(self):
        return datetime.now(pytz.timezone(MOSCOW_TZ)).isoformat()
    
    def init_tables(self):
        # === ТАБЛИЦА ПОЛЬЗОВАТЕЛЕЙ ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                status TEXT DEFAULT 'pending',
                level INTEGER DEFAULT 0,
                level_exp INTEGER DEFAULT 0,
                join_date TEXT,
                total_profit INTEGER DEFAULT 0,
                active_balance INTEGER DEFAULT 0,
                waiting_payout INTEGER DEFAULT 0,
                profits_count INTEGER DEFAULT 0,
                community_id INTEGER,
                service_code TEXT,
                anon_enabled INTEGER DEFAULT 0,
                fake_name TEXT,
                description TEXT DEFAULT '',
                log_chat_id INTEGER,
                wallet_address TEXT,
                mentor_id INTEGER,
                blocked INTEGER DEFAULT 0,
                today_profit INTEGER DEFAULT 0,
                last_profit_date TEXT
            )
        """)
        
        # === ТАБЛИЦА АНКЕТ ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS surveys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                answer1 TEXT,
                answer2 TEXT,
                created_at TEXT,
                status TEXT DEFAULT 'pending'
            )
        """)
        
        # === ТАБЛИЦА КОМЬЮНИТИ ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS communities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                creator_id INTEGER,
                name TEXT UNIQUE,
                min_profit INTEGER DEFAULT 0,
                commission_percent INTEGER DEFAULT 0,
                created_at TEXT,
                total_profits INTEGER DEFAULT 0,
                members_count INTEGER DEFAULT 1,
                today_profit INTEGER DEFAULT 0,
                week_profit INTEGER DEFAULT 0,
                description TEXT
            )
        """)
        
        # === ЧЛЕНЫ КОМЬЮНИТИ ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS community_members (
                user_id INTEGER,
                community_id INTEGER,
                joined_at TEXT,
                status TEXT DEFAULT 'pending',
                PRIMARY KEY (user_id, community_id)
            )
        """)
        
        # === ЗАЯВКИ В КОМЬЮНИТИ ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS community_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                community_id INTEGER,
                message TEXT,
                created_at TEXT,
                status TEXT DEFAULT 'pending'
            )
        """)
        
        # === ТРАНЗАКЦИИ (ПРОФИТЫ) ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount INTEGER,
                service TEXT,
                created_at TEXT,
                community_id INTEGER,
                commission_amount INTEGER DEFAULT 0
            )
        """)
        
        # === ЗАПРОСЫ НА ВЫВОД ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS withdrawal_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount INTEGER,
                wallet_address TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT
            )
        """)
        
        # === ЗЕРКАЛА БОТОВ ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS bot_mirrors (
                user_id INTEGER PRIMARY KEY,
                token TEXT,
                created_at TEXT
            )
        """)
        
        # === ДУО-ВОРК ПАРЫ ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS duo_works (
                user_id INTEGER,
                partner_id INTEGER,
                created_at TEXT,
                status TEXT DEFAULT 'active',
                PRIMARY KEY (user_id, partner_id)
            )
        """)
        
        # === ЧЕКИ НА ПРОВЕРКУ ===
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS check_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                service TEXT,
                photo_file_id TEXT,
                created_at TEXT,
                status TEXT DEFAULT 'pending'
            )
        """)
        
        self.conn.commit()
    
    # ========== ПОЛЬЗОВАТЕЛИ ==========
    def add_user(self, user_id: int, username: str, full_name: str):
        join_date = self._now()
        service_code = str(user_id)[-6:]
        
        self.cursor.execute("""
            INSERT OR IGNORE INTO users 
            (user_id, username, full_name, join_date, service_code)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, username, full_name, join_date, service_code))
        self.conn.commit()
    
    def get_user(self, user_id: int) -> Optional[Dict]:
        self.cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = self.cursor.fetchone()
        if row:
            columns = [desc[0] for desc in self.cursor.description]
            return dict(zip(columns, row))
        return None
    
    def get_all_users(self, status: str = None) -> List[Dict]:
        if status:
            self.cursor.execute("SELECT * FROM users WHERE status = ?", (status,))
        else:
            self.cursor.execute("SELECT * FROM users")
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    
    def update_user_status(self, user_id: int, status: str):
        self.cursor.execute("UPDATE users SET status = ? WHERE user_id = ?", (status, user_id))
        self.conn.commit()
    
    def block_user(self, user_id: int):
        self.cursor.execute("UPDATE users SET blocked = 1 WHERE user_id = ?", (user_id,))
        self.conn.commit()
    
    def is_blocked(self, user_id: int) -> bool:
        self.cursor.execute("SELECT blocked FROM users WHERE user_id = ?", (user_id,))
        row = self.cursor.fetchone()
        return row and row[0] == 1
    
    # ========== АНКЕТЫ ==========
    def save_survey(self, user_id: int, answer1: str, answer2: str) -> int:
        self.cursor.execute("""
            INSERT INTO surveys (user_id, answer1, answer2, created_at)
            VALUES (?, ?, ?, ?)
        """, (user_id, answer1, answer2, self._now()))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def get_pending_survey(self, user_id: int) -> Optional[Dict]:
        self.cursor.execute("""
            SELECT * FROM surveys 
            WHERE user_id = ? AND status = 'pending'
            ORDER BY created_at DESC LIMIT 1
        """, (user_id,))
        row = self.cursor.fetchone()
        if row:
            columns = [desc[0] for desc in self.cursor.description]
            return dict(zip(columns, row))
        return None
    
    def update_survey_status(self, survey_id: int, status: str):
        self.cursor.execute("UPDATE surveys SET status = ? WHERE id = ?", (status, survey_id))
        self.conn.commit()
    
    # ========== ПРОФИТЫ ==========
    def add_profit(self, user_id: int, amount: int, service: str, commission: int = 0):
        net_amount = amount - commission
        today_start = datetime.now(pytz.timezone(MOSCOW_TZ)).replace(hour=0, minute=0, second=0).isoformat()
        
        user = self.get_user(user_id)
        if not user:
            return False
        
        self.cursor.execute("""
            UPDATE users SET 
                total_profit = total_profit + ?,
                active_balance = active_balance + ?,
                profits_count = profits_count + 1,
                today_profit = CASE 
                    WHEN last_profit_date >= ? THEN today_profit + ?
                    ELSE ?
                END,
                last_profit_date = ?
            WHERE user_id = ?
        """, (net_amount, net_amount, today_start, net_amount, net_amount, self._now(), user_id))
        
        self.cursor.execute("""
            INSERT INTO transactions (user_id, amount, service, created_at, commission_amount)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, net_amount, service, self._now(), commission))
        
        if user.get('community_id'):
            self.cursor.execute("""
                UPDATE communities SET 
                    total_profits = total_profits + ?,
                    today_profit = today_profit + ?,
                    week_profit = week_profit + ?
                WHERE id = ?
            """, (net_amount, net_amount, net_amount, user['community_id']))
        
        self.conn.commit()
        return True
    
    def delete_last_profit(self, user_id: int):
        self.cursor.execute("""
            SELECT id, amount, service FROM transactions 
            WHERE user_id = ? ORDER BY created_at DESC LIMIT 1
        """, (user_id,))
        profit = self.cursor.fetchone()
        
        if profit:
            self.cursor.execute("DELETE FROM transactions WHERE id = ?", (profit[0],))
            self.cursor.execute("""
                UPDATE users SET 
                    total_profit = total_profit - ?,
                    active_balance = active_balance - ?,
                    profits_count = profits_count - 1
                WHERE user_id = ?
            """, (profit[1], profit[1], user_id))
            self.conn.commit()
            return profit[1], profit[2]
        return None, None
    
    def get_last_profits(self, user_id: int, limit: int = 5):
        self.cursor.execute("""
            SELECT created_at, amount, service FROM transactions 
            WHERE user_id = ? ORDER BY created_at DESC LIMIT ?
        """, (user_id, limit))
        rows = self.cursor.fetchall()
        return [(row[0][:10], row[1], row[2]) for row in rows]
    
    def reset_daily_stats(self):
        self.cursor.execute("UPDATE users SET today_profit = 0")
        self.cursor.execute("UPDATE communities SET today_profit = 0")
        self.conn.commit()
    
    # ========== КОМЬЮНИТИ ==========
    def create_community(self, creator_id: int, name: str, min_profit: int, commission: int) -> int:
        self.cursor.execute("""
            INSERT INTO communities (creator_id, name, min_profit, commission_percent, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (creator_id, name, min_profit, commission, self._now()))
        self.conn.commit()
        
        community_id = self.cursor.lastrowid
        self.cursor.execute("""
            INSERT INTO community_members (user_id, community_id, joined_at, status)
            VALUES (?, ?, ?, 'approved')
        """, (creator_id, community_id, self._now()))
        self.cursor.execute("UPDATE users SET community_id = ? WHERE user_id = ?", (community_id, creator_id))
        self.conn.commit()
        return community_id
    
    def get_community(self, community_id: int) -> Optional[Dict]:
        self.cursor.execute("SELECT * FROM communities WHERE id = ?", (community_id,))
        row = self.cursor.fetchone()
        if row:
            columns = [desc[0] for desc in self.cursor.description]
            return dict(zip(columns, row))
        return None
    
    def get_community_by_name(self, name: str) -> Optional[Dict]:
        self.cursor.execute("SELECT * FROM communities WHERE name = ?", (name,))
        row = self.cursor.fetchone()
        if row:
            columns = [desc[0] for desc in self.cursor.description]
            return dict(zip(columns, row))
        return None
    
    def get_all_communities(self) -> List[Dict]:
        self.cursor.execute("SELECT * FROM communities ORDER BY total_profits DESC")
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    
    def get_top_communities(self, limit: int = 10) -> List[Dict]:
        self.cursor.execute("SELECT * FROM communities ORDER BY total_profits DESC LIMIT ?", (limit,))
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    
    def request_join_community(self, user_id: int, community_id: int, message: str):
        self.cursor.execute("""
            INSERT INTO community_requests (user_id, community_id, message, created_at)
            VALUES (?, ?, ?, ?)
        """, (user_id, community_id, message, self._now()))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def get_user_community(self, user_id: int) -> Optional[Dict]:
        user = self.get_user(user_id)
        if user and user.get('community_id'):
            return self.get_community(user['community_id'])
        return None
    
    # ========== НАСТРОЙКИ ==========
    def update_anon(self, user_id: int, enabled: int):
        self.cursor.execute("UPDATE users SET anon_enabled = ? WHERE user_id = ?", (enabled, user_id))
        self.conn.commit()
    
    def update_fake_name(self, user_id: int, fake_name: str):
        self.cursor.execute("UPDATE users SET fake_name = ? WHERE user_id = ?", (fake_name, user_id))
        self.conn.commit()
    
    def update_description(self, user_id: int, description: str):
        self.cursor.execute("UPDATE users SET description = ? WHERE user_id = ?", (description, user_id))
        self.conn.commit()
    
    def update_log_chat(self, user_id: int, chat_id: int):
        self.cursor.execute("UPDATE users SET log_chat_id = ? WHERE user_id = ?", (chat_id, user_id))
        self.conn.commit()
    
    def update_wallet(self, user_id: int, wallet: str):
        self.cursor.execute("UPDATE users SET wallet_address = ? WHERE user_id = ?", (wallet, user_id))
        self.conn.commit()
    
    def update_mentor(self, user_id: int, mentor_id: int):
        self.cursor.execute("UPDATE users SET mentor_id = ? WHERE user_id = ?", (mentor_id, user_id))
        self.conn.commit()
    
    def get_mentor(self, user_id: int) -> Optional[Dict]:
        user = self.get_user(user_id)
        if user and user.get('mentor_id'):
            return self.get_user(user['mentor_id'])
        return None
    
    # ========== ДУО-ВОРК ==========
    def add_duo_work(self, user_id: int, partner_id: int):
        self.cursor.execute("INSERT OR IGNORE INTO duo_works (user_id, partner_id, created_at) VALUES (?, ?, ?)",
                           (user_id, partner_id, self._now()))
        self.cursor.execute("INSERT OR IGNORE INTO duo_works (user_id, partner_id, created_at) VALUES (?, ?, ?)",
                           (partner_id, user_id, self._now()))
        self.conn.commit()
    
    def get_duo_partner(self, user_id: int) -> Optional[int]:
        self.cursor.execute("SELECT partner_id FROM duo_works WHERE user_id = ? AND status = 'active'", (user_id,))
        row = self.cursor.fetchone()
        return row[0] if row else None
    
    # ========== ЗЕРКАЛА ==========
    def save_mirror_token(self, user_id: int, token: str):
        self.cursor.execute("INSERT OR REPLACE INTO bot_mirrors (user_id, token, created_at) VALUES (?, ?, ?)",
                           (user_id, token, self._now()))
        self.conn.commit()
    
    # ========== ЧЕКИ ==========
    def save_check_request(self, user_id: int, service: str, photo_file_id: str):
        self.cursor.execute("""
            INSERT INTO check_requests (user_id, service, photo_file_id, created_at)
            VALUES (?, ?, ?, ?)
        """, (user_id, service, photo_file_id, self._now()))
        self.conn.commit()
        return self.cursor.lastrowid
    
    # ========== СТАТИСТИКА ДЛЯ АДМИНОВ ==========
    def get_total_users_count(self) -> int:
        self.cursor.execute("SELECT COUNT(*) FROM users WHERE status = 'approved'")
        return self.cursor.fetchone()[0] or 0
    
    def get_today_users_count(self) -> int:
        today_start = datetime.now(pytz.timezone(MOSCOW_TZ)).replace(hour=0, minute=0, second=0).isoformat()
        self.cursor.execute("""
            SELECT COUNT(DISTINCT user_id) FROM transactions 
            WHERE created_at >= ?
        """, (today_start,))
        return self.cursor.fetchone()[0] or 0
    
    def get_today_new_users(self) -> int:
        today_start = datetime.now(pytz.timezone(MOSCOW_TZ)).replace(hour=0, minute=0, second=0).isoformat()
        self.cursor.execute("""
            SELECT COUNT(*) FROM users 
            WHERE join_date >= ? AND status = 'approved'
        """, (today_start,))
        return self.cursor.fetchone()[0] or 0

db = Database()