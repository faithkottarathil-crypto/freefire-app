"""
FreeFire Tournament App - Main Application File
Complete Android Tournament Management System for FreeFire
"""

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.lang import Builder
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform

from kivymd.app import MDApp
from kivymd.uix.button import MDRaisedButton, MDFlatButton, MDRectangleFlatButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.list import TwoLineListItem, ThreeLineListItem, OneLineListItem
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField
from kivymd.uix.snackbar import Snackbar
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.scrollview import MDScrollView

import hashlib
import sqlite3
from datetime import datetime, timedelta
import random
import string
import os

# Window size for desktop testing (remove for Android)
if platform == 'win' or platform == 'linux':
    Window.size = (360, 640)

# Database Helper Class
class DatabaseHelper:
    def __init__(self):
        self.db_path = 'freefire_tournament.db'
        self.conn = None
        self.cursor = None
        self.connect()
        self.create_tables()
    
    def connect(self):
        """Establish database connection"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.cursor = self.conn.cursor()
    
    def create_tables(self):
        """Create all necessary tables"""
        # Users table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                freefire_id TEXT UNIQUE NOT NULL,
                full_name TEXT,
                phone TEXT,
                balance REAL DEFAULT 0.0,
                total_wins INTEGER DEFAULT 0,
                total_played INTEGER DEFAULT 0,
                total_kills INTEGER DEFAULT 0,
                is_admin INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP
            )
        ''')
        
        # Tournaments table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS tournaments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                entry_fee REAL NOT NULL,
                prize_pool REAL NOT NULL,
                max_participants INTEGER DEFAULT 100,
                current_participants INTEGER DEFAULT 0,
                tournament_date DATE NOT NULL,
                tournament_time TIME NOT NULL,
                room_id TEXT,
                room_password TEXT,
                room_map TEXT DEFAULT 'Bermuda',
                tournament_type TEXT DEFAULT 'squad',
                status TEXT DEFAULT 'upcoming',
                created_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                winner_id INTEGER,
                winner_amount REAL DEFAULT 0,
                runnerup_id INTEGER,
                runnerup_amount REAL DEFAULT 0,
                FOREIGN KEY (created_by) REFERENCES users (id)
            )
        ''')
        
        # Participants table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS participants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tournament_id INTEGER,
                user_id INTEGER,
                payment_status TEXT DEFAULT 'pending',
                team_name TEXT,
                rank INTEGER,
                kills INTEGER DEFAULT 0,
                winning_amount REAL DEFAULT 0,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (tournament_id) REFERENCES tournaments (id),
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(tournament_id, user_id)
            )
        ''')
        
        # Transactions table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount REAL NOT NULL,
                transaction_type TEXT,
                payment_method TEXT DEFAULT 'wallet',
                description TEXT,
                status TEXT DEFAULT 'completed',
                reference_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Notifications table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT NOT NULL,
                message TEXT,
                type TEXT DEFAULT 'info',
                is_read INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Create admin user if not exists
        self.create_admin()
        
        self.conn.commit()
    
    def create_admin(self):
        """Create default admin user"""
        admin_password = hashlib.md5('admin123'.encode()).hexdigest()
        try:
            self.cursor.execute('''
                INSERT OR IGNORE INTO users 
                (username, email, password, freefire_id, full_name, is_admin, balance)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', ('admin', 'admin@freefire.com', admin_password, 'ADMIN001', 'Administrator', 1, 10000))
            self.conn.commit()
        except:
            pass
    
    # User Methods
    def register_user(self, username, email, password, freefire_id, full_name, phone):
        try:
            self.cursor.execute('''
                INSERT INTO users 
                (username, email, password, freefire_id, full_name, phone, balance)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (username, email, password, freefire_id, full_name, phone, 0))
            self.conn.commit()
            
            # Create welcome notification
            user_id = self.cursor.lastrowid
            self.add_notification(user_id, 'Welcome!', 'Welcome to FreeFire Tournament App. Start playing and win big!')
            
            return True, "Registration successful!"
        except sqlite3.IntegrityError as e:
            if 'username' in str(e):
                return False, "Username already exists"
            elif 'email' in str(e):
                return False, "Email already registered"
            elif 'freefire_id' in str(e):
                return False, "FreeFire ID already registered"
            else:
                return False, "Registration failed"
    
    def login_user(self, username, password):
        self.cursor.execute('''
            SELECT * FROM users WHERE username = ? AND password = ? AND is_active = 1
        ''', (username, password))
        user = self.cursor.fetchone()
        
        if user:
            # Update last login
            self.cursor.execute('''
                UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
            ''', (user[0],))
            self.conn.commit()
            
        return user
    
    def get_user_by_id(self, user_id):
        self.cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        return self.cursor.fetchone()
    
    def get_user_balance(self, user_id):
        self.cursor.execute('SELECT balance FROM users WHERE id = ?', (user_id,))
        result = self.cursor.fetchone()
        return result[0] if result else 0
    
    def update_user_balance(self, user_id, amount, description, transaction_type='adjustment'):
        current_balance = self.get_user_balance(user_id)
        new_balance = current_balance + amount
        
        self.cursor.execute('''
            UPDATE users SET balance = ? WHERE id = ?
        ''', (new_balance, user_id))
        
        # Record transaction
        self.cursor.execute('''
            INSERT INTO transactions (user_id, amount, transaction_type, description)
            VALUES (?, ?, ?, ?)
        ''', (user_id, amount, transaction_type, description))
        
        self.conn.commit()
        return new_balance
    
    # Tournament Methods
    def create_tournament(self, title, description, entry_fee, prize_pool, max_participants, 
                         tournament_date, tournament_time, room_map, tournament_type, created_by):
        self.cursor.execute('''
            INSERT INTO tournaments 
            (title, description, entry_fee, prize_pool, max_participants, 
             tournament_date, tournament_time, room_map, tournament_type, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (title, description, entry_fee, prize_pool, max_participants, 
              tournament_date, tournament_time, room_map, tournament_type, created_by))
        self.conn.commit()
        
        tournament_id = self.cursor.lastrowid
        
        # Notify all users about new tournament
        self.notify_all_users('New Tournament!', f'New tournament {title} with ₹{prize_pool} prize pool is now available!')
        
        return tournament_id
    
    def get_tournaments(self, status=None, limit=50):
        query = 'SELECT * FROM tournaments'
        params = []
        
        if status:
            query += ' WHERE status = ?'
            params.append(status)
        
        query += ' ORDER BY tournament_date ASC, tournament_time ASC LIMIT ?'
        params.append(limit)
        
        self.cursor.execute(query, params)
        return self.cursor.fetchall()
    
    def get_tournament_by_id(self, tournament_id):
        self.cursor.execute('SELECT * FROM tournaments WHERE id = ?', (tournament_id,))
        return self.cursor.fetchone()
    
    def update_tournament_status(self, tournament_id, status):
        self.cursor.execute('''
            UPDATE tournaments SET status = ? WHERE id = ?
        ''', (status, tournament_id))
        self.conn.commit()
    
    def join_tournament(self, tournament_id, user_id, team_name=''):
        # Check if user already joined
        self.cursor.execute('''
            SELECT * FROM participants WHERE tournament_id = ? AND user_id = ?
        ''', (tournament_id, user_id))
        
        if self.cursor.fetchone():
            return False, "Already joined this tournament"
        
        # Get tournament details
        tournament = self.get_tournament_by_id(tournament_id)
        if not tournament:
            return False, "Tournament not found"
        
        if tournament[12] != 'upcoming':  # status
            return False, "Tournament is not available for joining"
        
        if tournament[5] <= tournament[6]:  # max_participants <= current_participants
            return False, "Tournament is full"
        
        # Check balance
        balance = self.get_user_balance(user_id)
        if balance < tournament[3]:  # entry_fee
            return False, f"Insufficient balance. Need ₹{tournament[3]}"
        
        # Deduct entry fee
        self.update_user_balance(user_id, -tournament[3], f"Entry fee for tournament: {tournament[1]}", 'debit')
        
        # Add to participants
        self.cursor.execute('''
            INSERT INTO participants (tournament_id, user_id, payment_status, team_name)
            VALUES (?, ?, 'paid', ?)
        ''', (tournament_id, user_id, team_name))
        
        # Update participant count
        self.cursor.execute('''
            UPDATE tournaments SET current_participants = current_participants + 1 
            WHERE id = ?
        ''', (tournament_id,))
        
        self.conn.commit()
        
        # Send notification
        self.add_notification(user_id, 'Tournament Joined', 
                            f'You have successfully joined {tournament[1]}. Good luck!')
        
        return True, "Successfully joined tournament!"
    
    def get_participants(self, tournament_id):
        self.cursor.execute('''
            SELECT u.id, u.username, u.freefire_id, p.* FROM participants p
            JOIN users u ON p.user_id = u.id
            WHERE p.tournament_id = ?
            ORDER BY p.joined_at ASC
        ''', (tournament_id,))
        return self.cursor.fetchall()
    
    def declare_winners(self, tournament_id, winners_data):
        """
        winners_data: list of dicts with user_id, rank, kills, amount
        """
        tournament = self.get_tournament_by_id(tournament_id)
        
        for winner in winners_data:
            user_id = winner['user_id']
            rank = winner['rank']
            kills = winner.get('kills', 0)
            amount = winner['amount']
            
            # Update participant record
            self.cursor.execute('''
                UPDATE participants 
                SET rank = ?, kills = ?, winning_amount = ? 
                WHERE tournament_id = ? AND user_id = ?
            ''', (rank, kills, amount, tournament_id, user_id))
            
            # Add winning amount to user balance
            if amount > 0:
                self.update_user_balance(user_id, amount, 
                                       f"Won Rank #{rank} in {tournament[1]}", 'credit')
                
                # Send notification
                self.add_notification(user_id, 'Congratulations!', 
                                    f'You won ₹{amount} in {tournament[1]} (Rank #{rank})')
            
            # Update user stats
            self.cursor.execute('''
                UPDATE users SET total_played = total_played + 1,
                total_wins = total_wins + ?,
                total_kills = total_kills + ?
                WHERE id = ?
            ''', (1 if rank == 1 else 0, kills, user_id))
        
        # Update tournament status
        self.cursor.execute('''
            UPDATE tournaments SET status = 'completed' WHERE id = ?
        ''', (tournament_id,))
        
        self.conn.commit()
    
    # Transaction Methods
    def get_user_transactions(self, user_id, limit=20):
        self.cursor.execute('''
            SELECT * FROM transactions 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT ?
        ''', (user_id, limit))
        return self.cursor.fetchall()
    
    def add_funds(self, user_id, amount, payment_method='wallet', reference=''):
        if amount <= 0:
            return False, "Invalid amount"
        
        # Update balance
        new_balance = self.update_user_balance(user_id, amount, 
                                             f"Added funds via {payment_method}", 'credit')
        
        # Record transaction
        self.cursor.execute('''
            INSERT INTO transactions (user_id, amount, transaction_type, payment_method, reference_id)
            VALUES (?, ?, 'credit', ?, ?)
        ''', (user_id, amount, payment_method, reference))
        
        self.conn.commit()
        
        # Send notification
        self.add_notification(user_id, 'Funds Added', f'₹{amount} has been added to your wallet')
        
        return True, f"Successfully added ₹{amount}"
    
    def withdraw_funds(self, user_id, amount, payment_method='bank'):
        balance = self.get_user_balance(user_id)
        
        if amount > balance:
            return False, "Insufficient balance"
        
        if amount < 100:
            return False, "Minimum withdrawal is ₹100"
        
        # Update balance
        new_balance = self.update_user_balance(user_id, -amount, 
                                             f"Withdrawal via {payment_method}", 'debit')
        
        # Record transaction
        self.cursor.execute('''
            INSERT INTO transactions (user_id, amount, transaction_type, payment_method, status)
            VALUES (?, ?, 'debit', ?, 'pending')
        ''', (user_id, amount, payment_method))
        
        self.conn.commit()
        
        # Send notification
        self.add_notification(user_id, 'Withdrawal Request', 
                            f'Your withdrawal request for ₹{amount} has been submitted')
        
        return True, f"Withdrawal request for ₹{amount} submitted"
    
    # Notification Methods
    def add_notification(self, user_id, title, message, notif_type='info'):
        self.cursor.execute('''
            INSERT INTO notifications (user_id, title, message, type)
            VALUES (?, ?, ?, ?)
        ''', (user_id, title, message, notif_type))
        self.conn.commit()
    
    def get_user_notifications(self, user_id, unread_only=False):
        query = 'SELECT * FROM notifications WHERE user_id = ?'
        if unread_only:
            query += ' AND is_read = 0'
        query += ' ORDER BY created_at DESC LIMIT 20'
        
        self.cursor.execute(query, (user_id,))
        return self.cursor.fetchall()
    
    def mark_notification_read(self, notification_id):
        self.cursor.execute('''
            UPDATE notifications SET is_read = 1 WHERE id = ?
        ''', (notification_id,))
        self.conn.commit()
    
    def mark_all_notifications_read(self, user_id):
        self.cursor.execute('''
            UPDATE notifications SET is_read = 1 WHERE user_id = ?
        ''', (user_id,))
        self.conn.commit()
    
    def notify_all_users(self, title, message):
        self.cursor.execute('SELECT id FROM users WHERE is_active = 1')
        users = self.cursor.fetchall()
        
        for user in users:
            self.add_notification(user[0], title, message, 'announcement')
    
    # Stats Methods
    def get_user_stats(self, user_id):
        self.cursor.execute('''
            SELECT 
                COUNT(*) as total_played,
                SUM(CASE WHEN rank = 1 THEN 1 ELSE 0 END) as total_wins,
                SUM(kills) as total_kills,
                SUM(winning_amount) as total_winnings
            FROM participants 
            WHERE user_id = ? AND rank IS NOT NULL
        ''', (user_id,))
        
        stats = self.cursor.fetchone()
        
        return {
            'total_played': stats[0] or 0,
            'total_wins': stats[1] or 0,
            'total_kills': stats[2] or 0,
            'total_winnings': stats[3] or 0,
            'win_rate': (stats[1] / stats[0] * 100) if stats[0] > 0 else 0
        }
    
    def get_leaderboard(self, limit=10):
        self.cursor.execute('''
            SELECT u.username, u.freefire_id, 
                   COUNT(p.id) as total_played,
                   SUM(CASE WHEN p.rank = 1 THEN 1 ELSE 0 END) as wins,
                   SUM(p.kills) as total_kills,
                   SUM(p.winning_amount) as earnings
            FROM users u
            LEFT JOIN participants p ON u.id = p.user_id AND p.rank IS NOT NULL
            WHERE u.is_active = 1
            GROUP BY u.id
            ORDER BY earnings DESC, wins DESC
            LIMIT ?
        ''', (limit,))
        
        return self.cursor.fetchall()
    
    def close(self):
        if self.conn:
            self.conn.close()

# Login Screen
class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
    
    def on_enter(self):
        self.db = DatabaseHelper()
    
    def do_login(self):
        username = self.ids.username.text.strip()
        password = self.ids.password.text.strip()
        
        if not username or not password:
            self.show_snackbar("Please fill all fields")
            return
        
        # Hash password
        hashed_password = hashlib.md5(password.encode()).hexdigest()
        
        user = self.db.login_user(username, hashed_password)
        
        if user:
            # Store user data in app
            app = App.get_running_app()
            app.current_user = {
                'id': user[0],
                'username': user[1],
                'email': user[2],
                'freefire_id': user[4],
                'full_name': user[5],
                'balance': user[7],
                'is_admin': user[11]
            }
            
            self.manager.current = 'main'
            self.manager.get_screen('main').load_user_data()
            self.manager.get_screen('main').load_tournaments()
        else:
            self.show_snackbar("Invalid username or password")
    
    def show_register(self):
        self.manager.current = 'register'
    
    def show_snackbar(self, text):
        Snackbar(text=text).open()
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Register Screen
class RegisterScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
    
    def on_enter(self):
        self.db = DatabaseHelper()
    
    def do_register(self):
        username = self.ids.username.text.strip()
        email = self.ids.email.text.strip()
        password = self.ids.password.text.strip()
        confirm = self.ids.confirm_password.text.strip()
        freefire_id = self.ids.freefire_id.text.strip()
        full_name = self.ids.full_name.text.strip()
        phone = self.ids.phone.text.strip()
        
        # Validation
        if not all([username, email, password, confirm, freefire_id, full_name, phone]):
            self.show_snackbar("Please fill all fields")
            return
        
        if password != confirm:
            self.show_snackbar("Passwords do not match")
            return
        
        if len(password) < 6:
            self.show_snackbar("Password must be at least 6 characters")
            return
        
        if len(phone) != 10 or not phone.isdigit():
            self.show_snackbar("Enter valid 10-digit phone number")
            return
        
        # Hash password
        hashed_password = hashlib.md5(password.encode()).hexdigest()
        
        success, message = self.db.register_user(username, email, hashed_password, 
                                                freefire_id, full_name, phone)
        
        if success:
            self.show_snackbar("Registration successful! Please login.")
            self.manager.current = 'login'
            self.clear_fields()
        else:
            self.show_snackbar(message)
    
    def clear_fields(self):
        self.ids.username.text = ''
        self.ids.email.text = ''
        self.ids.password.text = ''
        self.ids.confirm_password.text = ''
        self.ids.freefire_id.text = ''
        self.ids.full_name.text = ''
        self.ids.phone.text = ''
    
    def go_back(self):
        self.manager.current = 'login'
    
    def show_snackbar(self, text):
        Snackbar(text=text).open()
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Main Screen
class MainScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
        self.user_data = None
    
    def on_enter(self):
        self.db = DatabaseHelper()
        self.load_user_data()
        self.load_tournaments()
        self.check_notifications()
    
    def load_user_data(self):
        app = App.get_running_app()
        if hasattr(app, 'current_user'):
            self.user_data = app.current_user
            self.ids.user_label.text = f"Welcome, {self.user_data['full_name'] or self.user_data['username']}"
            self.ids.balance_label.text = f"₹{self.user_data['balance']:.2f}"
            
            # Show/hide admin button
            if self.user_data['is_admin']:
                self.ids.admin_button.opacity = 1
                self.ids.admin_button.disabled = False
            else:
                self.ids.admin_button.opacity = 0
                self.ids.admin_button.disabled = True
    
    def load_tournaments(self, filter_type='upcoming'):
        # Clear existing list
        self.ids.tournaments_list.clear_widgets()
        
        # Load tournaments
        tournaments = self.db.get_tournaments(filter_type)
        
        if not tournaments:
            no_data = OneLineListItem(text="No tournaments available")
            self.ids.tournaments_list.add_widget(no_data)
            return
        
        for tournament in tournaments:
            # Create tournament card
            item = TwoLineListItem(
                text=f"[b]{tournament[1]}[/b] - Prize: ₹{tournament[4]:,.0f}",
                secondary_text=f"Entry: ₹{tournament[3]} | {tournament[7]} {tournament[8]} | "
                              f"Players: {tournament[6]}/{tournament[5]} | Status: {tournament[12]}",
                on_release=lambda x, t=tournament: self.show_tournament_details(t)
            )
            self.ids.tournaments_list.add_widget(item)
    
    def show_tournament_details(self, tournament):
        details_screen = self.manager.get_screen('tournament_details')
        details_screen.set_tournament(tournament)
        self.manager.current = 'tournament_details'
    
    def check_notifications(self):
        # Check unread notifications
        notifications = self.db.get_user_notifications(self.user_data['id'], unread_only=True)
        if notifications:
            self.ids.notification_badge.text = str(len(notifications))
            self.ids.notification_badge.opacity = 1
        else:
            self.ids.notification_badge.opacity = 0
    
    def open_notifications(self):
        self.manager.current = 'notifications'
        self.manager.get_screen('notifications').load_notifications()
    
    def open_admin(self):
        self.manager.current = 'admin'
        self.manager.get_screen('admin').load_data()
    
    def open_wallet(self):
        self.manager.current = 'wallet'
        self.manager.get_screen('wallet').load_data()
    
    def open_profile(self):
        self.manager.current = 'profile'
        self.manager.get_screen('profile').load_data()
    
    def open_leaderboard(self):
        self.manager.current = 'leaderboard'
        self.manager.get_screen('leaderboard').load_data()
    
    def refresh(self):
        self.load_user_data()
        self.load_tournaments()
        self.check_notifications()
        self.show_snackbar("Refreshed!")
    
    def logout(self):
        app = App.get_running_app()
        app.current_user = None
        self.manager.current = 'login'
    
    def show_snackbar(self, text):
        Snackbar(text=text).open()
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Tournament Details Screen
class TournamentDetailsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
        self.tournament = None
        self.user_id = None
    
    def on_enter(self):
        self.db = DatabaseHelper()
        app = App.get_running_app()
        if hasattr(app, 'current_user'):
            self.user_id = app.current_user['id']
    
    def set_tournament(self, tournament):
        self.tournament = tournament
        self.display_details()
        self.check_join_status()
        self.load_participants()
    
    def display_details(self):
        self.ids.title.text = self.tournament[1]
        self.ids.description.text = self.tournament[2] or "No description"
        self.ids.entry_fee.text = f"Entry Fee: ₹{self.tournament[3]}"
        self.ids.prize_pool.text = f"Prize Pool: ₹{self.tournament[4]:,.0f}"
        self.ids.date_time.text = f"Date: {self.tournament[7]} at {self.tournament[8]}"
        self.ids.map_type.text = f"Map: {self.tournament[10]} | Type: {self.tournament[11]}"
        self.ids.participants.text = f"Participants: {self.tournament[6]}/{self.tournament[5]}"
        
        if self.tournament[9]:  # room_id
            self.ids.room_info.text = f"Room ID: {self.tournament[9]} | Pass: {self.tournament[10]}"
        else:
            self.ids.room_info.text = "Room details will be shared before tournament"
    
    def check_join_status(self):
        if not self.user_id or not self.tournament:
            return
        
        # Check if already joined
        participants = self.db.get_participants(self.tournament[0])
        for p in participants:
            if p[0] == self.user_id:  # user_id
                self.ids.join_button.text = "Already Joined"
                self.ids.join_button.disabled = True
                return
        
        # Check if tournament is joinable
        if self.tournament[12] != 'upcoming':
            self.ids.join_button.text = "Not Available"
            self.ids.join_button.disabled = True
        elif self.tournament[6] >= self.tournament[5]:
            self.ids.join_button.text = "Tournament Full"
            self.ids.join_button.disabled = True
        else:
            self.ids.join_button.text = f"Join for ₹{self.tournament[3]}"
            self.ids.join_button.disabled = False
    
    def load_participants(self):
        self.ids.participants_list.clear_widgets()
        
        participants = self.db.get_participants(self.tournament[0])
        
        if not participants:
            no_data = OneLineListItem(text="No participants yet")
            self.ids.participants_list.add_widget(no_data)
            return
        
        for i, participant in enumerate(participants, 1):
            item = TwoLineListItem(
                text=f"{i}. {participant[1]} (ID: {participant[2]})",
                secondary_text=f"Team: {participant[6] or 'No team'} | Joined: {participant[8][:10]}"
            )
            self.ids.participants_list.add_widget(item)
    
    def join_tournament(self):
        if not self.user_id or not self.tournament:
            return
        
        # Show team name dialog
        self.show_team_name_dialog()
    
    def show_team_name_dialog(self):
        content = MDBoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None, height=dp(120))
        team_name = MDTextField(hint_text="Team Name (optional)")
        content.add_widget(team_name)
        
        dialog = MDDialog(
            title="Join Tournament",
            type="custom",
            content_cls=content,
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(text="JOIN", on_release=lambda x: self.process_join(team_name.text, dialog))
            ]
        )
        dialog.open()
    
    def process_join(self, team_name, dialog):
        dialog.dismiss()
        
        success, message = self.db.join_tournament(self.tournament[0], self.user_id, team_name)
        
        if success:
            # Update user balance in app
            app = App.get_running_app()
            new_balance = self.db.get_user_balance(self.user_id)
            app.current_user['balance'] = new_balance
            
            self.show_snackbar(message)
            self.check_join_status()
            self.load_participants()
        else:
            self.show_snackbar(message)
    
    def go_back(self):
        self.manager.current = 'main'
    
    def show_snackbar(self, text):
        Snackbar(text=text).open()
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Wallet Screen
class WalletScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
        self.user_id = None
    
    def on_enter(self):
        self.db = DatabaseHelper()
        app = App.get_running_app()
        if hasattr(app, 'current_user'):
            self.user_id = app.current_user['id']
            self.load_data()
    
    def load_data(self):
        # Load balance
        balance = self.db.get_user_balance(self.user_id)
        self.ids.balance_label.text = f"₹{balance:.2f}"
        
        # Load transactions
        self.ids.transactions_list.clear_widgets()
        transactions = self.db.get_user_transactions(self.user_id)
        
        if not transactions:
            no_data = OneLineListItem(text="No transactions yet")
            self.ids.transactions_list.add_widget(no_data)
            return
        
        for t in transactions:
            color = [0,1,0,1] if t[3] == 'credit' else [1,0,0,1]
            sign = '+' if t[3] == 'credit' else '-'
            
            item = TwoLineListItem(
                text=f"{sign}₹{abs(t[2]):.2f} - {t[5]}",
                secondary_text=f"{t[8][:10]} | {t[4]}",
                theme_text_color='Custom',
                text_color=color
            )
            self.ids.transactions_list.add_widget(item)
    
    def show_add_funds(self):
        self.manager.current = 'add_funds'
    
    def show_withdraw(self):
        content = MDBoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None, height=dp(200))
        
        amount = MDTextField(hint_text="Amount (Min ₹100)")
        method = MDTextField(hint_text="Payment Method (bank/upi)")
        details = MDTextField(hint_text="Account/UPI Details")
        
        content.add_widget(amount)
        content.add_widget(method)
        content.add_widget(details)
        
        dialog = MDDialog(
            title="Withdraw Funds",
            type="custom",
            content_cls=content,
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(text="WITHDRAW", on_release=lambda x: self.process_withdraw(
                    amount.text, method.text, details.text, dialog
                ))
            ]
        )
        dialog.open()
    
    def process_withdraw(self, amount_str, method, details, dialog):
        dialog.dismiss()
        
        try:
            amount = float(amount_str)
        except:
            self.show_snackbar("Invalid amount")
            return
        
        if not method or not details:
            self.show_snackbar("Please fill all fields")
            return
        
        success, message = self.db.withdraw_funds(self.user_id, amount, method)
        
        if success:
            # Update user balance
            app = App.get_running_app()
            new_balance = self.db.get_user_balance(self.user_id)
            app.current_user['balance'] = new_balance
            
            self.load_data()
        
        self.show_snackbar(message)
    
    def go_back(self):
        self.manager.current = 'main'
    
    def show_snackbar(self, text):
        Snackbar(text=text).open()
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Add Funds Screen
class AddFundsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
        self.user_id = None
    
    def on_enter(self):
        self.db = DatabaseHelper()
        app = App.get_running_app()
        if hasattr(app, 'current_user'):
            self.user_id = app.current_user['id']
    
    def add_funds(self, amount):
        if amount <= 0:
            self.show_snackbar("Please enter valid amount")
            return
        
        # Simulate payment (in real app, integrate with payment gateway)
        success, message = self.db.add_funds(self.user_id, amount, 'simulated', f'REF{random.randint(1000,9999)}')
        
        if success:
            # Update user balance
            app = App.get_running_app()
            new_balance = self.db.get_user_balance(self.user_id)
            app.current_user['balance'] = new_balance
            
            self.manager.current = 'wallet'
            self.manager.get_screen('wallet').load_data()
        
        self.show_snackbar(message)
    
    def process_payment(self):
        try:
            amount = float(self.ids.amount.text)
            self.add_funds(amount)
        except:
            self.show_snackbar("Please enter valid amount")
    
    def go_back(self):
        self.manager.current = 'wallet'
    
    def show_snackbar(self, text):
        Snackbar(text=text).open()
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Notifications Screen
class NotificationsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
        self.user_id = None
    
    def on_enter(self):
        self.db = DatabaseHelper()
        app = App.get_running_app()
        if hasattr(app, 'current_user'):
            self.user_id = app.current_user['id']
            self.load_notifications()
    
    def load_notifications(self):
        self.ids.notifications_list.clear_widgets()
        
        notifications = self.db.get_user_notifications(self.user_id)
        
        if not notifications:
            no_data = OneLineListItem(text="No notifications")
            self.ids.notifications_list.add_widget(no_data)
            return
        
        for n in notifications:
            # Mark as read when viewed
            if not n[5]:  # is_read
                self.db.mark_notification_read(n[0])
            
            item = ThreeLineListItem(
                text=f"[b]{n[2]}[/b]",
                secondary_text=n[3],
                tertiary_text=n[6][:16]
            )
            self.ids.notifications_list.add_widget(item)
        
        # Clear badge in main screen
        main_screen = self.manager.get_screen('main')
        main_screen.ids.notification_badge.opacity = 0
    
    def mark_all_read(self):
        self.db.mark_all_notifications_read(self.user_id)
        self.load_notifications()
        self.show_snackbar("All marked as read")
    
    def go_back(self):
        self.manager.current = 'main'
    
    def show_snackbar(self, text):
        Snackbar(text=text).open()
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Profile Screen
class ProfileScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
        self.user_id = None
    
    def on_enter(self):
        self.db = DatabaseHelper()
        app = App.get_running_app()
        if hasattr(app, 'current_user'):
            self.user_id = app.current_user['id']
            self.load_data()
    
    def load_data(self):
        user = self.db.get_user_by_id(self.user_id)
        stats = self.db.get_user_stats(self.user_id)
        
        if user:
            self.ids.username.text = f"Username: {user[1]}"
            self.ids.email.text = f"Email: {user[2]}"
            self.ids.freefire_id.text = f"FreeFire ID: {user[4]}"
            self.ids.full_name.text = f"Name: {user[5] or 'Not set'}"
            self.ids.phone.text = f"Phone: {user[6] or 'Not set'}"
            self.ids.member_since.text = f"Member since: {user[13][:10]}"
        
        self.ids.stats_played.text = f"Total Played: {stats['total_played']}"
        self.ids.stats_wins.text = f"Total Wins: {stats['total_wins']}"
        self.ids.stats_kills.text = f"Total Kills: {stats['total_kills']}"
        self.ids.stats_winnings.text = f"Total Winnings: ₹{stats['total_winnings']:.2f}"
        self.ids.stats_winrate.text = f"Win Rate: {stats['win_rate']:.1f}%"
    
    def go_back(self):
        self.manager.current = 'main'
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Leaderboard Screen
class LeaderboardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
    
    def on_enter(self):
        self.db = DatabaseHelper()
        self.load_data()
    
    def load_data(self):
        self.ids.leaderboard_list.clear_widgets()
        
        leaders = self.db.get_leaderboard()
        
        if not leaders:
            no_data = OneLineListItem(text="No data available")
            self.ids.leaderboard_list.add_widget(no_data)
            return
        
        for i, leader in enumerate(leaders, 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            
            item = ThreeLineListItem(
                text=f"{medal} {leader[0]} (ID: {leader[1]})",
                secondary_text=f"Wins: {leader[3]} | Kills: {leader[4]}",
                tertiary_text=f"Earnings: ₹{leader[5]:.2f}"
            )
            self.ids.leaderboard_list.add_widget(item)
    
    def go_back(self):
        self.manager.current = 'main'
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Admin Panel (will be in admin.py)
from admin import AdminPanel

# Main App Class
class FreeFireTournamentApp(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_user = None
    
    def build(self):
        self.theme_cls.primary_palette = "Orange"
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.material_style = "M3"
        
        # Create screen manager
        sm = ScreenManager(transition=SlideTransition())
        
        # Add all screens
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(RegisterScreen(name='register'))
        sm.add_widget(MainScreen(name='main'))
        sm.add_widget(TournamentDetailsScreen(name='tournament_details'))
        sm.add_widget(WalletScreen(name='wallet'))
        sm.add_widget(AddFundsScreen(name='add_funds'))
        sm.add_widget(NotificationsScreen(name='notifications'))
        sm.add_widget(ProfileScreen(name='profile'))
        sm.add_widget(LeaderboardScreen(name='leaderboard'))
        sm.add_widget(AdminPanel(name='admin'))
        
        return sm
    
    def on_start(self):
        # Initialize database on start
        db = DatabaseHelper()
        db.close()

if __name__ == '__main__':
    FreeFireTournamentApp().run()
