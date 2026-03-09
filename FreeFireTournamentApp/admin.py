"""
FreeFire Tournament App - Admin Panel
Complete Admin Management System
"""

from kivy.uix.screenmanager import Screen
from kivy.metrics import dp
from kivy.clock import Clock

from kivymd.uix.button import MDRaisedButton, MDFlatButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.list import TwoLineListItem, ThreeLineListItem, OneLineListItem
from kivymd.uix.textfield import MDTextField
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.snackbar import Snackbar
from kivymd.uix.pickers import MDDatePicker, MDTimePicker

from datetime import datetime
import hashlib

class AdminPanel(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
        self.current_user = None
        self.dialog = None
    
    def on_enter(self):
        from main import DatabaseHelper
        self.db = DatabaseHelper()
        app = App.get_running_app()
        if hasattr(app, 'current_user'):
            self.current_user = app.current_user
            self.load_data()
    
    def load_data(self, section='tournaments'):
        self.ids.admin_content.clear_widgets()
        
        if section == 'tournaments':
            self.load_tournaments()
        elif section == 'users':
            self.load_users()
        elif section == 'transactions':
            self.load_transactions()
        elif section == 'stats':
            self.load_stats()
    
    def load_tournaments(self):
        tournaments = self.db.get_tournaments()
        
        if not tournaments:
            no_data = OneLineListItem(text="No tournaments found")
            self.ids.admin_content.add_widget(no_data)
            return
        
        for tournament in tournaments:
            # Create tournament item
            item = ThreeLineListItem(
                text=f"[b]{tournament[1]}[/b] - Prize: ₹{tournament[4]:,.0f}",
                secondary_text=f"Entry: ₹{tournament[3]} | Players: {tournament[6]}/{tournament[5]}",
                tertiary_text=f"Date: {tournament[7]} {tournament[8]} | Status: {tournament[12]}",
                on_release=lambda x, t=tournament: self.show_tournament_options(t)
            )
            self.ids.admin_content.add_widget(item)
    
    def load_users(self):
        self.db.cursor.execute('''
            SELECT id, username, email, freefire_id, balance, total_wins, 
                   total_played, is_admin, created_at 
            FROM users ORDER BY id DESC LIMIT 50
        ''')
        users = self.db.cursor.fetchall()
        
        if not users:
            no_data = OneLineListItem(text="No users found")
            self.ids.admin_content.add_widget(no_data)
            return
        
        for user in users:
            admin_tag = "[ADMIN] " if user[7] else ""
            item = ThreeLineListItem(
                text=f"{admin_tag}{user[1]} (ID: {user[3]})",
                secondary_text=f"Email: {user[2]} | Balance: ₹{user[4]}",
                tertiary_text=f"Wins: {user[5]} | Played: {user[6]} | Joined: {user[8][:10]}",
                on_release=lambda x, u=user: self.show_user_options(u)
            )
            self.ids.admin_content.add_widget(item)
    
    def load_transactions(self):
        self.db.cursor.execute('''
            SELECT t.*, u.username FROM transactions t
            JOIN users u ON t.user_id = u.id
            ORDER BY t.created_at DESC LIMIT 50
        ''')
        transactions = self.db.cursor.fetchall()
        
        if not transactions:
            no_data = OneLineListItem(text="No transactions found")
            self.ids.admin_content.add_widget(no_data)
            return
        
        for trans in transactions:
            color = [0,1,0,1] if trans[3] == 'credit' else [1,0,0,1]
            sign = '+' if trans[3] == 'credit' else '-'
            
            item = TwoLineListItem(
                text=f"{trans[10]} - {sign}₹{abs(trans[2])} - {trans[5]}",
                secondary_text=f"{trans[8][:16]} | {trans[4]} | Status: {trans[6]}",
                theme_text_color='Custom',
                text_color=color
            )
            self.ids.admin_content.add_widget(item)
    
    def load_stats(self):
        # Get overall stats
        self.db.cursor.execute('SELECT COUNT(*) FROM users')
        total_users = self.db.cursor.fetchone()[0]
        
        self.db.cursor.execute('SELECT COUNT(*) FROM tournaments')
        total_tournaments = self.db.cursor.fetchone()[0]
        
        self.db.cursor.execute('SELECT COUNT(*) FROM tournaments WHERE status="completed"')
        completed_tournaments = self.db.cursor.fetchone()[0]
        
        self.db.cursor.execute('SELECT SUM(amount) FROM transactions WHERE transaction_type="credit"')
        total_deposits = self.db.cursor.fetchone()[0] or 0
        
        self.db.cursor.execute('SELECT SUM(amount) FROM transactions WHERE transaction_type="debit"')
        total_withdrawals = self.db.cursor.fetchone()[0] or 0
        
        self.db.cursor.execute('SELECT SUM(prize_pool) FROM tournaments WHERE status="completed"')
        total_prizes = self.db.cursor.fetchone()[0] or 0
        
        # Create stats display
        stats_layout = MDGridLayout(cols=2, spacing=dp(10), padding=dp(10), size_hint_y=None)
        stats_layout.bind(minimum_height=stats_layout.setter('height'))
        
        stats = [
            ("Total Users", str(total_users)),
            ("Total Tournaments", str(total_tournaments)),
            ("Completed Tournaments", str(completed_tournaments)),
            ("Total Deposits", f"₹{total_deposits:.2f}"),
            ("Total Withdrawals", f"₹{total_withdrawals:.2f}"),
            ("Total Prizes", f"₹{total_prizes:.2f}"),
            ("Net Revenue", f"₹{total_deposits - total_withdrawals:.2f}")
        ]
        
        for label, value in stats:
            card = MDBoxLayout(orientation='vertical', padding=dp(10), size_hint_y=None, height=dp(80))
            card.add_widget(MDLabel(text=label, halign='center', theme_text_color='Secondary'))
            card.add_widget(MDLabel(text=value, halign='center', font_style='H5'))
            stats_layout.add_widget(card)
        
        self.ids.admin_content.add_widget(stats_layout)
    
    def show_tournament_options(self, tournament):
        content = MDBoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        # Tournament info
        content.add_widget(MDLabel(text=f"Title: {tournament[1]}", size_hint_y=None, height=dp(30)))
        content.add_widget(MDLabel(text=f"Status: {tournament[12]}", size_hint_y=None, height=dp(30)))
        content.add_widget(MDLabel(text=f"Players: {tournament[6]}/{tournament[5]}", size_hint_y=None, height=dp(30)))
        
        # Action buttons based on status
        if tournament[12] == 'upcoming':
            btn_start = MDRaisedButton(
                text="START TOURNAMENT",
                size_hint_y=None,
                height=dp(40),
                on_release=lambda x: self.start_tournament(tournament[0])
            )
            content.add_widget(btn_start)
        
        elif tournament[12] == 'ongoing':
            btn_declare = MDRaisedButton(
                text="DECLARE WINNERS",
                size_hint_y=None,
                height=dp(40),
                on_release=lambda x: self.show_declare_winners(tournament)
            )
            content.add_widget(btn_declare)
        
        # Common buttons
        btn_participants = MDRaisedButton(
            text="VIEW PARTICIPANTS",
            size_hint_y=None,
            height=dp(40),
            on_release=lambda x: self.show_participants(tournament[0])
        )
        content.add_widget(btn_participants)
        
        btn_edit = MDRaisedButton(
            text="EDIT TOURNAMENT",
            size_hint_y=None,
            height=dp(40),
            on_release=lambda x: self.edit_tournament(tournament)
        )
        content.add_widget(btn_edit)
        
        btn_delete = MDRaisedButton(
            text="DELETE TOURNAMENT",
            size_hint_y=None,
            height=dp(40),
            on_release=lambda x: self.delete_tournament(tournament[0])
        )
        content.add_widget(btn_delete)
        
        btn_close = MDFlatButton(
            text="CLOSE",
            size_hint_y=None,
            height=dp(40),
            on_release=lambda x: self.dialog.dismiss()
        )
        content.add_widget(btn_close)
        
        self.dialog = MDDialog(
            title=f"Tournament #{tournament[0]}",
            type="custom",
            content_cls=content,
            size_hint=(0.9, None)
        )
        self.dialog.open()
    
    def show_create_tournament(self):
        content = MDBoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        # Form fields
        title = MDTextField(hint_text="Tournament Title", size_hint_y=None, height=dp(50))
        description = MDTextField(hint_text="Description", multiline=True, size_hint_y=None, height=dp(80))
        entry_fee = MDTextField(hint_text="Entry Fee (₹)", input_filter="float", size_hint_y=None, height=dp(50))
        prize_pool = MDTextField(hint_text="Prize Pool (₹)", input_filter="float", size_hint_y=None, height=dp(50))
        max_participants = MDTextField(hint_text="Max Participants", input_filter="int", size_hint_y=None, height=dp(50))
        
        # Date and Time
        date_layout = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(50))
        date_btn = MDRaisedButton(text="Select Date", size_hint_x=0.5)
        date_label = MDLabel(text="Not set", halign='center', size_hint_x=0.5)
        date_layout.add_widget(date_btn)
        date_layout.add_widget(date_label)
        
        time_layout = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(50))
        time_btn = MDRaisedButton(text="Select Time", size_hint_x=0.5)
        time_label = MDLabel(text="Not set", halign='center', size_hint_x=0.5)
        time_layout.add_widget(time_btn)
        time_layout.add_widget(time_label)
        
        # Map and Type
        map_field = MDTextField(hint_text="Map (Bermuda/Purgatorio/Kalahari)", size_hint_y=None, height=dp(50))
        type_field = MDTextField(hint_text="Type (solo/duo/squad)", size_hint_y=None, height=dp(50))
        
        # Room details
        room_id = MDTextField(hint_text="Room ID", size_hint_y=None, height=dp(50))
        room_pass = MDTextField(hint_text="Room Password", size_hint_y=None, height=dp(50))
        
        # Add all to content
        content.add_widget(title)
        content.add_widget(description)
        content.add_widget(entry_fee)
        content.add_widget(prize_pool)
        content.add_widget(max_participants)
        content.add_widget(date_layout)
        content.add_widget(time_layout)
        content.add_widget(map_field)
        content.add_widget(type_field)
        content.add_widget(room_id)
        content.add_widget(room_pass)
        
        # Date picker
        def on_date_selected(date):
            date_label.text = date.strftime("%Y-%m-%d")
        
        date_btn.on_release = lambda: MDDatePicker(on_save=on_date_selected).open()
        
        # Time picker
        def on_time_selected(time):
            time_label.text = time.strftime("%H:%M")
        
        time_btn.on_release = lambda: MDTimePicker(on_save=on_time_selected).open()
        
        def save_tournament(inst):
            # Validate
            if not all([title.text, entry_fee.text, prize_pool.text, 
                       max_participants.text, date_label.text != "Not set", 
                       time_label.text != "Not set"]):
                Snackbar(text="Please fill all required fields").open()
                return
            
            try:
                tournament_id = self.db.create_tournament(
                    title.text,
                    description.text,
                    float(entry_fee.text),
                    float(prize_pool.text),
                    int(max_participants.text),
                    date_label.text,
                    time_label.text,
                    map_field.text or "Bermuda",
                    type_field.text or "squad",
                    self.current_user['id']
                )
                
                # Add room details if provided
                if room_id.text and room_pass.text:
                    self.db.cursor.execute('''
                        UPDATE tournaments SET room_id=?, room_password=?
                        WHERE id=?
                    ''', (room_id.text, room_pass.text, tournament_id))
                    self.db.conn.commit()
                
                self.dialog.dismiss()
                self.load_data('tournaments')
                Snackbar(text="Tournament created successfully!").open()
                
            except Exception as e:
                Snackbar(text=f"Error: {str(e)}").open()
        
        # Dialog buttons
        btn_save = MDRaisedButton(text="CREATE", on_release=save_tournament)
        btn_cancel = MDFlatButton(text="CANCEL", on_release=lambda x: self.dialog.dismiss())
        
        self.dialog = MDDialog(
            title="Create New Tournament",
            type="custom",
            content_cls=content,
            buttons=[btn_cancel, btn_save],
            size_hint=(0.9, 0.8)
        )
        self.dialog.open()
    
    def show_declare_winners(self, tournament):
        participants = self.db.get_participants(tournament[0])
        
        if not participants:
            Snackbar(text="No participants in this tournament").open()
            return
        
        content = MDBoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        # Prize distribution
        prize_pool = tournament[4]  # prize_pool
        winner_prize = prize_pool * 0.6  # 60% to winner
        runner_prize = prize_pool * 0.3  # 30% to runner-up
        third_prize = prize_pool * 0.1   # 10% to third
        
        content.add_widget(MDLabel(
            text=f"Prize Pool: ₹{prize_pool:,.0f}\n"
                 f"1st: ₹{winner_prize:,.0f} | 2nd: ₹{runner_prize:,.0f} | 3rd: ₹{third_prize:,.0f}",
            size_hint_y=None,
            height=dp(80)
        ))
        
        # Participant selection
        winners_data = []
        
        for i, participant in enumerate(participants[:10]):  # Show top 10
            user_id = participant[0]
            username = participant[1]
            
            # Layout for each participant
            part_layout = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(50))
            
            part_layout.add_widget(MDLabel(text=f"{i+1}. {username}", size_hint_x=0.4))
            
            # Rank dropdown
            rank_input = MDTextField(
                hint_text="Rank",
                input_filter="int",
                size_hint_x=0.2,
                text=""
            )
            
            # Kills input
            kills_input = MDTextField(
                hint_text="Kills",
                input_filter="int",
                size_hint_x=0.2,
                text="0"
            )
            
            part_layout.add_widget(rank_input)
            part_layout.add_widget(kills_input)
            
            content.add_widget(part_layout)
            
            # Store reference
            winners_data.append({
                'user_id': user_id,
                'username': username,
                'rank_input': rank_input,
                'kills_input': kills_input
            })
        
        def save_winners(inst):
            winners_list = []
            
            for w in winners_data:
                if w['rank_input'].text:
                    try:
                        rank = int(w['rank_input'].text)
                        kills = int(w['kills_input'].text or 0)
                        
                        # Calculate prize based on rank
                        if rank == 1:
                            amount = winner_prize
                        elif rank == 2:
                            amount = runner_prize
                        elif rank == 3:
                            amount = third_prize
                        else:
                            amount = 0
                        
                        winners_list.append({
                            'user_id': w['user_id'],
                            'rank': rank,
                            'kills': kills,
                            'amount': amount
                        })
                    except:
                        pass
            
            if not winners_list:
                Snackbar(text="Please enter at least one winner").open()
                return
            
            # Declare winners
            self.db.declare_winners(tournament[0], winners_list)
            
            self.dialog.dismiss()
            self.load_data('tournaments')
            Snackbar(text="Winners declared successfully!").open()
        
        btn_save = MDRaisedButton(text="DECLARE WINNERS", on_release=save_winners)
        btn_cancel = MDFlatButton(text="CANCEL", on_release=lambda x: self.dialog.dismiss())
        
        # Create scrollable content
        scroll_content = MDScrollView(size_hint=(1, None), height=dp(400))
        scroll_content.add_widget(content)
        
        self.dialog = MDDialog(
            title="Declare Tournament Winners",
            type="custom",
            content_cls=scroll_content,
            buttons=[btn_cancel, btn_save],
            size_hint=(0.9, 0.8)
        )
        self.dialog.open()
    
    def show_participants(self, tournament_id):
        participants = self.db.get_participants(tournament_id)
        
        content = MDBoxLayout(orientation='vertical', spacing=dp(5), size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        if not participants:
            content.add_widget(MDLabel(text="No participants yet", halign='center'))
        else:
            for i, p in enumerate(participants, 1):
                content.add_widget(MDLabel(
                    text=f"{i}. {p[1]} (ID: {p[2]}) - Team: {p[6] or 'No team'}",
                    size_hint_y=None,
                    height=dp(30)
                ))
        
        scroll_content = MDScrollView(size_hint=(1, None), height=dp(400))
        scroll_content.add_widget(content)
        
        self.dialog = MDDialog(
            title=f"Participants ({len(participants)})",
            type="custom",
            content_cls=scroll_content,
            buttons=[MDFlatButton(text="CLOSE", on_release=lambda x: self.dialog.dismiss())],
            size_hint=(0.9, 0.8)
        )
        self.dialog.open()
    
    def show_user_options(self, user):
        content = MDBoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        # User info
        content.add_widget(MDLabel(text=f"Username: {user[1]}", size_hint_y=None, height=dp(30)))
        content.add_widget(MDLabel(text=f"Email: {user[2]}", size_hint_y=None, height=dp(30)))
        content.add_widget(MDLabel(text=f"Balance: ₹{user[4]}", size_hint_y=None, height=dp(30)))
        content.add_widget(MDLabel(text=f"Admin: {'Yes' if user[7] else 'No'}", size_hint_y=None, height=dp(30)))
        
        # Action buttons
        btn_add_balance = MDRaisedButton(
            text="ADD BALANCE",
            size_hint_y=None,
            height=dp(40),
            on_release=lambda x: self.show_add_balance(user)
        )
        content.add_widget(btn_add_balance)
        
        if not user[7]:
            btn_make_admin = MDRaisedButton(
                text="MAKE ADMIN",
                size_hint_y=None,
                height=dp(40),
                on_release=lambda x: self.toggle_admin(user[0], True)
            )
            content.add_widget(btn_make_admin)
        else:
            btn_remove_admin = MDRaisedButton(
                text="REMOVE ADMIN",
                size_hint_y=None,
                height=dp(40),
                on_release=lambda x: self.toggle_admin(user[0], False)
            )
            content.add_widget(btn_remove_admin)
        
        btn_view_trans = MDRaisedButton(
            text="VIEW TRANSACTIONS",
            size_hint_y=None,
            height=dp(40),
            on_release=lambda x: self.show_user_transactions(user[0])
        )
        content.add_widget(btn_view_trans)
        
        btn_close = MDFlatButton(
            text="CLOSE",
            size_hint_y=None,
            height=dp(40),
            on_release=lambda x: self.dialog.dismiss()
        )
        content.add_widget(btn_close)
        
        self.dialog = MDDialog(
            title=f"User: {user[1]}",
            type="custom",
            content_cls=content,
            size_hint=(0.9, None)
        )
        self.dialog.open()
    
    def show_add_balance(self, user):
        content = MDBoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None, height=dp(150))
        
        amount = MDTextField(hint_text="Amount (₹)", input_filter="float")
        reason = MDTextField(hint_text="Reason")
        
        content.add_widget(amount)
        content.add_widget(reason)
        
        def add_balance(inst):
            try:
                amt = float(amount.text)
                if amt <= 0:
                    Snackbar(text="Invalid amount").open()
                    return
                
                self.db.update_user_balance(
                    user[0], 
                    amt, 
                    reason.text or "Admin adjustment",
                    'admin_credit'
                )
                
                self.dialog.dismiss()
                Snackbar(text=f"Added ₹{amt} to {user[1]}").open()
                
            except:
                Snackbar(text="Invalid amount").open()
        
        btn_add = MDRaisedButton(text="ADD", on_release=add_balance)
        btn_cancel = MDFlatButton(text="CANCEL", on_release=lambda x: self.dialog.dismiss())
        
        self.dialog = MDDialog(
            title=f"Add Balance to {user[1]}",
            type="custom",
            content_cls=content,
            buttons=[btn_cancel, btn_add]
        )
        self.dialog.open()
    
    def show_user_transactions(self, user_id):
        self.db.cursor.execute('''
            SELECT * FROM transactions WHERE user_id = ? ORDER BY created_at DESC LIMIT 20
        ''', (user_id,))
        transactions = self.db.cursor.fetchall()
        
        content = MDBoxLayout(orientation='vertical', spacing=dp(5), size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        if not transactions:
            content.add_widget(MDLabel(text="No transactions found", halign='center'))
        else:
            for t in transactions:
                sign = '+' if t[3] == 'credit' else '-'
                content.add_widget(MDLabel(
                    text=f"{t[8][:10]} - {sign}₹{abs(t[2])} - {t[5]}",
                    size_hint_y=None,
                    height=dp(25)
                ))
        
        scroll_content = MDScrollView(size_hint=(1, None), height=dp(400))
        scroll_content.add_widget(content)
        
        self.dialog = MDDialog(
            title="User Transactions",
            type="custom",
            content_cls=scroll_content,
            buttons=[MDFlatButton(text="CLOSE", on_release=lambda x: self.dialog.dismiss())],
            size_hint=(0.9, 0.8)
        )
        self.dialog.open()
    
    def toggle_admin(self, user_id, make_admin):
        self.db.cursor.execute('UPDATE users SET is_admin = ? WHERE id = ?', (1 if make_admin else 0, user_id))
        self.db.conn.commit()
        
        self.dialog.dismiss()
        self.load_data('users')
        Snackbar(text=f"User {'made' if make_admin else 'removed as'} admin").open()
    
    def start_tournament(self, tournament_id):
        self.db.update_tournament_status(tournament_id, 'ongoing')
        self.dialog.dismiss()
        self.load_data('tournaments')
        Snackbar(text="Tournament started!").open()
    
    def edit_tournament(self, tournament):
        # Similar to create but pre-filled
        self.dialog.dismiss()
        Snackbar(text="Edit feature coming soon").open()
    
    def delete_tournament(self, tournament_id):
        # Confirm delete
        content = MDBoxLayout(orientation='vertical', spacing=dp(10))
        content.add_widget(MDLabel(text="Are you sure you want to delete this tournament?"))
        content.add_widget(MDLabel(text="This action cannot be undone!", theme_text_color="Error"))
        
        def confirm_delete(inst):
            self.db.cursor.execute('DELETE FROM tournaments WHERE id = ?', (tournament_id,))
            self.db.conn.commit()
            self.dialog.dismiss()
            self.load_data('tournaments')
            Snackbar(text="Tournament deleted").open()
        
        self.dialog = MDDialog(
            title="Confirm Delete",
            type="custom",
            content_cls=content,
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: self.dialog.dismiss()),
                MDRaisedButton(text="DELETE", on_release=confirm_delete)
            ]
        )
        self.dialog.open()
    
    def go_back(self):
        self.manager.current = 'main'
    
    def on_leave(self):
        if self.db:
            self.db.close()

# Import at the end to avoid circular imports
from kivy.app import App
