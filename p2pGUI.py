import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from datetime import datetime
import threading
import socket

from p2pChat import (
    dns_register, dns_lookup, dns_deregister,
    encrypt_message, decrypt_message, gen_key, show_key,
    add_peer, get_peer_list, remove_peer, send_direct,
    broadcast, create_group, add_group_member,
    send_group, get_group_list, set_key, handle_group_sync
)

class p2pGUI:
    """Class untuk UI Chat Application"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("P2P Chat Application")
        self.root.geometry("400x600")
        self.root.configure(bg="#F0F0F0")
        
        self.my_domain = None
        self.my_port = None
        self.my_ip = None
        self.current_chat = None
        self.server_thread = None
        self.group_windows = {}  
        
        self.setup_main_ui()
        self.show_setup_dialog()
        
    def setup_main_ui(self):
        self.create_header()
        self.create_chat_area()
        self.create_input_area()
    
    def create_header(self):
        header_frame = tk.Frame(self.root, bg="#3F51B5", height=70)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        title_frame = tk.Frame(header_frame, bg="#3F51B5")
        title_frame.pack(side=tk.LEFT, padx=15, pady=10)
        
        self.chat_title = tk.Label(title_frame, text="Chat - P2P", 
                                   font=("Arial", 16, "bold"), 
                                   bg="#3F51B5", fg="white")
        self.chat_title.pack(anchor=tk.W)
        
        self.status_label = tk.Label(title_frame, text="Server is active...", 
                                     font=("Arial", 9), 
                                     bg="#3F51B5", fg="#B0BEC5")
        self.status_label.pack(anchor=tk.W)
        
        settings_btn = tk.Button(header_frame, text="⚙", font=("Arial", 20),
                                bg="#3F51B5", fg="white", bd=0,
                                cursor="hand2",
                                command=self.show_settings)
        settings_btn.pack(side=tk.RIGHT, padx=15)
    
    def create_chat_area(self):
        """Buat area untuk menampilkan chat"""
        chat_frame = tk.Frame(self.root, bg="#ECE5DD")
        chat_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        self.chat_display = scrolledtext.ScrolledText(chat_frame, 
                                                      wrap=tk.WORD,
                                                      bg="#ECE5DD",
                                                      font=("Arial", 11),
                                                      bd=0,
                                                      padx=15,
                                                      pady=15,
                                                      highlightthickness=0)
        self.chat_display.pack(fill=tk.BOTH, expand=True)
        self.chat_display.config(state=tk.DISABLED)
    
    def create_input_area(self):
        """Buat area input pesan"""
        input_frame = tk.Frame(self.root, bg="white", height=60)
        input_frame.pack(fill=tk.X, side=tk.BOTTOM)
        input_frame.pack_propagate(False)
        
        self.message_entry = tk.Entry(input_frame, 
                                      font=("Arial", 12),
                                      bg="white",
                                      fg="#999",
                                      bd=0,
                                      insertbackground="#3F51B5")
        self.message_entry.pack(side=tk.LEFT, fill=tk.BOTH, 
                               expand=True, padx=15, pady=15)
        self.message_entry.insert(0, "Enter message")
        self.message_entry.bind("<FocusIn>", self.clear_placeholder)
        self.message_entry.bind("<FocusOut>", self.add_placeholder)
        self.message_entry.bind("<Return>", lambda e: self.send_message())
        
        send_btn = tk.Button(input_frame, text="SEND",
                           font=("Arial", 10, "bold"),
                           bg="#3F51B5", fg="white",
                           bd=0, padx=20,
                           cursor="hand2",
                           command=self.send_message)
        send_btn.pack(side=tk.RIGHT, padx=10)
    
    def show_setup_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Registrasi Domain")
        dialog.geometry("550x420")
        dialog.transient(self.root)
        dialog.grab_set()
        
        def on_dialog_close():
            response = messagebox.askyesno(
                "Keluar", 
                "Anda belum setup node. Keluar dari aplikasi?",
                parent=dialog
            )
            if response:
                self.root.destroy()
        
        dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)
        
        tk.Label(dialog, text="Regristrasi Domain", 
                font=("Arial", 18, "bold")).pack(pady=25)
        
        form_frame = tk.Frame(dialog)
        form_frame.pack(pady=10)
        
        tk.Label(form_frame, text="Domain Name:", font=("Arial", 11)).grid(row=0, column=0, sticky=tk.W, padx=40, pady=8)
        domain_entry = tk.Entry(form_frame, font=("Arial", 12), width=30, bd=2, relief=tk.GROOVE)
        domain_entry.grid(row=1, column=0, padx=40, pady=5)
        
        tk.Label(form_frame, text="Port:", font=("Arial", 11)).grid(row=2, column=0, sticky=tk.W, padx=40, pady=8)
        port_entry = tk.Entry(form_frame, font=("Arial", 12), width=30, bd=2, relief=tk.GROOVE)
        port_entry.grid(row=3, column=0, padx=40, pady=5)
        
        tk.Label(form_frame, text="IP Address:", font=("Arial", 11)).grid(row=4, column=0, sticky=tk.W, padx=40, pady=8)
        ip_entry = tk.Entry(form_frame, font=("Arial", 12), width=30, bd=2, relief=tk.GROOVE)
        ip_entry.grid(row=5, column=0, padx=40, pady=5)
        
        def start_node():
            domain = domain_entry.get().strip()
            port = port_entry.get().strip()
            ip = ip_entry.get().strip()
            
            if not domain or not port:
                messagebox.showerror("Error", "Please fill all fields!", parent=dialog)
                return
            
            try:
                self.my_port = int(port)
                self.my_domain = domain
                self.my_ip = ip

                self.server_thread = threading.Thread(
                    target=self.listen_server, 
                    args=(self.my_port,), 
                    daemon=True
                )
                self.server_thread.start()
                
                try:
                    from p2pChat import DNS_SERVER_IP
                    if DNS_SERVER_IP:
                        dns_register(domain, ip)
                except:
                    pass  
                
                self.chat_title.config(text=f"Chat - {domain}")
                self.add_system_message(f"Node started on port {port}")
                self.add_system_message(f"Waiting for friend to connect...")
                
                dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
                dialog.destroy()
                
            except ValueError:
                messagebox.showerror("Error", "Port must be a number!", parent=dialog)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to start node: {e}", parent=dialog)
        
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=20)
        
        reg_btn = tk.Button(btn_frame, text="REGISTRASI", 
                 bg="#3F51B5", fg="white",
                 font=("Arial", 12, "bold"),
                 padx=40, pady=8,
                 cursor="hand2",
                 command=start_node)
        reg_btn.pack()
        
        domain_entry.bind("<Return>", lambda e: start_node())
        port_entry.bind("<Return>", lambda e: start_node())
        ip_entry.bind("<Return>", lambda e: start_node())

    def show_settings(self):
        """Menu settings untuk add peer, select chat, dll"""
        menu = tk.Toplevel(self.root)
        menu.title("Settings")
        menu.geometry("450x600")
        menu.transient(self.root)
        menu.configure(bg="#F5F5F5")
        
        header_frame = tk.Frame(menu, bg="#3F51B5", height=60)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        tk.Label(header_frame, text="⚙ Settings", 
                font=("Arial", 16, "bold"),
                bg="#3F51B5", fg="white").pack(pady=15)
        
        canvas = tk.Canvas(menu, bg="#F5F5F5", highlightthickness=0)
        scrollbar = tk.Scrollbar(menu, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#F5F5F5")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        self.create_add_peer_section(scrollable_frame)
        self.create_separator(scrollable_frame)
        
        self.create_select_chat_section(scrollable_frame)
        self.create_separator(scrollable_frame)
        
        self.create_group_management_section(scrollable_frame)
        self.create_separator(scrollable_frame)

        actions_frame = tk.LabelFrame(scrollable_frame, text="Quick Actions", 
                                     font=("Arial", 11, "bold"),
                                     bg="white", padx=15, pady=15)
        actions_frame.pack(fill=tk.X, padx=15, pady=10)
        
        btn_configs = [
            ("👥 View All Peers", "#FF9800", self.show_peers),
            ("🔐 Set Encryption Key", "#F44336", self.show_set_key_dialog),
            ("📢 Broadcast Message", "#9C27B0", self.show_broadcast_dialog),
            ("👨‍👩‍👧‍👦 View All Groups", "#607D8B", self.show_groups),
        ]
        
        for i, (text, color, command) in enumerate(btn_configs):
            tk.Button(actions_frame, text=text,
                     bg=color, fg="white",
                     font=("Arial", 10, "bold"),
                     cursor="hand2", width=20, pady=8,
                     relief=tk.FLAT,
                     command=command).grid(row=i//2, column=i%2, padx=8, pady=8)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def create_separator(self, parent):
        """Buat separator line"""
        separator = tk.Frame(parent, height=1, bg="#E0E0E0")
        separator.pack(fill=tk.X, padx=15, pady=5)
    
    def create_add_peer_section(self, parent):
        """Section untuk add peer di settings"""
        peer_frame = tk.LabelFrame(parent, text="➕ Add New Peer", 
                                  font=("Arial", 11, "bold"),
                                  bg="white", padx=15, pady=15)
        peer_frame.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(peer_frame, text="Domain:", bg="white", 
                font=("Arial", 10)).grid(row=0, column=0, sticky=tk.W, pady=8)
        peer_domain = tk.Entry(peer_frame, width=28, font=("Arial", 10), 
                              bd=1, relief=tk.SOLID)
        peer_domain.grid(row=0, column=1, padx=10, pady=8)
        
        tk.Label(peer_frame, text="Port:", bg="white",
                font=("Arial", 10)).grid(row=1, column=0, sticky=tk.W, pady=8)
        peer_port = tk.Entry(peer_frame, width=28, font=("Arial", 10),
                            bd=1, relief=tk.SOLID)
        peer_port.grid(row=1, column=1, padx=10, pady=8)
        
        def add_peer_action():
            domain = peer_domain.get().strip()
            port_str = peer_port.get().strip()
            
            if not domain or not port_str:
                messagebox.showerror("Error", "Fill all fields!", parent=parent)
                return
            
            try:
                port = int(port_str)
                
                if not domain.replace(".", "").isdigit():
                    ip = dns_lookup(domain)
                    if ip is None:
                        messagebox.showerror("Error", "Domain not found!", parent=parent)
                        return
                else:
                    ip = domain
                
                add_peer(domain, ip, port)
                self.add_system_message(f"Peer added: {domain} ({ip}:{port})")
                messagebox.showinfo("Success", f"✅ {domain} berhasil ditambahkan!", parent=parent)
                peer_domain.delete(0, tk.END)
                peer_port.delete(0, tk.END)
                
            except ValueError:
                messagebox.showerror("Error", "Port must be a number!", parent=parent)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add peer: {e}", parent=parent)
        
        tk.Button(peer_frame, text="Add Peer", 
                 bg="#4CAF50", fg="white",
                 font=("Arial", 10, "bold"),
                 cursor="hand2", width=15, pady=8,
                 relief=tk.FLAT,
                 command=add_peer_action).grid(row=2, column=0, columnspan=2, pady=15)
    
    def create_select_chat_section(self, parent):
        """Section untuk select chat partner"""
        chat_frame = tk.LabelFrame(parent, text="💬 Select Chat Partner", 
                                  font=("Arial", 11, "bold"),
                                  bg="white", padx=15, pady=15)
        chat_frame.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(chat_frame, text="Chat with:", bg="white",
                font=("Arial", 10)).pack(anchor=tk.W, pady=(0, 5))
        
        peer_list = get_peer_list()
        peer_names = list(peer_list.keys()) if peer_list else []
        
        chat_select = ttk.Combobox(chat_frame, values=peer_names, 
                                   state="readonly", width=30,
                                   font=("Arial", 10))
        chat_select.pack(fill=tk.X, pady=(0, 10))
        
        if peer_names:
            chat_select.current(0)
        
        def refresh_peer_list():
            """Refresh dropdown dengan peer list terbaru"""
            updated_peer_list = get_peer_list()
            updated_peer_names = list(updated_peer_list.keys()) if updated_peer_list else []
            chat_select['values'] = updated_peer_names
            if updated_peer_names:
                chat_select.current(0)
            else:
                chat_select.set('')
        
        def select_chat():
            selected = chat_select.get()
            if selected:
                self.current_chat = selected
                self.chat_title.config(text=f"Chat - {selected}")
                self.add_system_message(f"Chatting with {selected}")
                parent.destroy()
            else:
                messagebox.showwarning("Warning", "Please select a peer!", parent=parent)
        
        def remove_selected_peer():
            selected = chat_select.get()
            if selected:
                if messagebox.askyesno("Confirm", f"Remove peer {selected}?", parent=parent):
                    if remove_peer(selected):
                        self.add_system_message(f"Peer {selected} removed")
                        messagebox.showinfo("Success", f"✅ {selected} berhasil dihapus!", parent=parent)
                        refresh_peer_list() 
            else:
                messagebox.showwarning("Warning", "Please select a peer!", parent=parent)
        
        btn_frame = tk.Frame(chat_frame, bg="white")
        btn_frame.pack(pady=10)
        
        btn_configs = [
            ("🔄 Refresh", "#FF9800", refresh_peer_list, 0),
            ("✅ Select", "#2196F3", select_chat, 1),
            ("❌ Remove", "#F44336", remove_selected_peer, 2)
        ]
        
        for text, color, cmd, col in btn_configs:
            tk.Button(btn_frame, text=text,
                     bg=color, fg="white",
                     font=("Arial", 9, "bold"),
                     cursor="hand2", width=10, pady=6,
                     relief=tk.FLAT,
                     command=cmd).grid(row=0, column=col, padx=4)
    
    def show_peers(self):
        """Tampilkan daftar semua peer dengan tampilan card"""
        peers_win = tk.Toplevel(self.root)
        peers_win.title("Peer List")
        peers_win.geometry("400x450")
        peers_win.transient(self.root)
        peers_win.configure(bg="#F5F5F5")

        header_frame = tk.Frame(peers_win, bg="#3F51B5", height=60)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        tk.Label(header_frame, text="📱 Connected Peers", 
                font=("Arial", 14, "bold"),
                bg="#3F51B5", fg="white").pack(pady=15)
        
        canvas = tk.Canvas(peers_win, bg="#F5F5F5")
        scrollbar = tk.Scrollbar(peers_win, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#F5F5F5")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        peer_list = get_peer_list()
        if not peer_list:
            tk.Label(scrollable_frame, text="No peers added yet.",
                    font=("Arial", 11), fg="#999",
                    bg="#F5F5F5").pack(pady=50)
        else:
            for domain, (ip, port) in peer_list.items():
                card = tk.Frame(scrollable_frame, bg="white", 
                               relief=tk.RAISED, borderwidth=1)
                card.pack(fill=tk.X, padx=15, pady=8)
                
                tk.Label(card, text=f"👤 {domain}",
                        font=("Arial", 12, "bold"),
                        bg="white", fg="#3F51B5").pack(anchor=tk.W, padx=15, pady=(10, 5))
                
                tk.Label(card, text=f"🌐 IP: {ip}",
                        font=("Arial", 10),
                        bg="white", fg="#666").pack(anchor=tk.W, padx=15, pady=2)
                
                tk.Label(card, text=f"🔌 Port: {port}",
                        font=("Arial", 10),
                        bg="white", fg="#666").pack(anchor=tk.W, padx=15, pady=(2, 10))
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=0, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def create_group_management_section(self, parent):
        """Section untuk group management"""
        group_frame = tk.LabelFrame(parent, text="👥 Group Management", 
                                   font=("Arial", 11, "bold"),
                                   bg="white", padx=15, pady=15)
        group_frame.pack(fill=tk.X, padx=15, pady=10)
    
        tk.Label(group_frame, text="Create Group:", bg="white",
                font=("Arial", 10)).grid(row=0, column=0, sticky=tk.W, pady=8)
        group_name_entry = tk.Entry(group_frame, width=20, font=("Arial", 10),
                                   bd=1, relief=tk.SOLID)
        group_name_entry.grid(row=0, column=1, padx=10, pady=8)
        
        tk.Button(group_frame, text="Create", 
                 bg="#4CAF50", fg="white",
                 font=("Arial", 9, "bold"),
                 cursor="hand2", width=10,
                 relief=tk.FLAT,
                 command=lambda: create_group_action()).grid(row=0, column=2, padx=5)

        tk.Label(group_frame, text="Add to Group:", bg="white",
                font=("Arial", 10)).grid(row=1, column=0, sticky=tk.W, pady=8)

        group_dropdown_frame = tk.Frame(group_frame, bg="white")
        group_dropdown_frame.grid(row=1, column=1, padx=10, pady=8)
        
        select_group = [None] 
        
        def create_group_dropdown():
            """Buat ulang dropdown group"""
            for widget in group_dropdown_frame.winfo_children():
                widget.destroy()
            
            group_list = get_group_list()
            group_names = list(group_list.keys()) if group_list else ["No Groups"]
            select_group[0] = ttk.Combobox(group_dropdown_frame, values=group_names, 
                                        state="readonly", width=17,
                                        font=("Arial", 10))
            select_group[0].pack()
            if group_names and group_names[0] != "No Groups":
                select_group[0].current(0)
        
        create_group_dropdown() 
        
        tk.Label(group_frame, text="Select Peer:", bg="white",
                font=("Arial", 10)).grid(row=2, column=0, sticky=tk.W, pady=8)
        
        peer_list_dict = get_peer_list()
        peer_names = list(peer_list_dict.keys()) if peer_list_dict else ["No Peers"]
        select_peer = ttk.Combobox(group_frame, values=peer_names, 
                                   state="readonly", width=17,
                                   font=("Arial", 10))
        select_peer.grid(row=2, column=1, padx=10, pady=8)
        if peer_names and peer_names[0] != "No Peers":
            select_peer.current(0)
        
        def refresh_group_dropdown():
            """Refresh dropdown group list dengan recreate"""
            create_group_dropdown()
        
        def create_group_action():
            group_name = group_name_entry.get().strip()
            if not group_name:
                messagebox.showerror("Error", "Enter group name!", parent=parent)
                return
            
            result = create_group(group_name, creator_domain=self.my_domain)
            if result:
                self.add_system_message(f"[GROUP] {group_name} dibuat!")
                messagebox.showinfo("Success", f"✅ Group {group_name} berhasil dibuat!", parent=parent)
                group_name_entry.delete(0, tk.END)
                refresh_group_dropdown()
            else:
                messagebox.showerror("Error", f"Group {group_name} sudah ada!", parent=parent)
        
        def add_member_action():
            group = select_group[0].get()
            peer = select_peer.get()
            if not group or group == "No Groups":
                messagebox.showerror("Error", "Select a group!", parent=parent)
                return
            if not peer or peer == "No Peers":
                messagebox.showerror("Error", "Select a peer!", parent=parent)
                return
            
            result = add_group_member(group, peer)
            if result:
                self.add_system_message(f"Added {peer} to {group}")
                
                info_msg = f"✅ {peer} berhasil ditambahkan ke {group}!\n\n"
                
                messagebox.showinfo("Success", info_msg, parent=parent)
            else:
                messagebox.showerror("Error", f"Gagal menambahkan {peer} ke {group}!\n\nPastikan peer sudah ditambahkan terlebih dahulu di 'Add Peer'.", parent=parent)
        
        tk.Button(group_frame, text="Add Member", 
                 bg="#2196F3", fg="white",
                 font=("Arial", 9, "bold"),
                 cursor="hand2", width=10,
                 relief=tk.FLAT,
                 command=add_member_action).grid(row=2, column=2, padx=5)
        
        action_frame = tk.Frame(group_frame, bg="white")
        action_frame.grid(row=3, column=0, columnspan=3, pady=15)
        
        tk.Button(action_frame, text="💬 Send Group Message", 
                 bg="#FF5722", fg="white",
                 font=("Arial", 9, "bold"),
                 cursor="hand2", width=20, pady=6,
                 relief=tk.FLAT,
                 command=self.show_group_message_dialog).pack(pady=3)
        
        tk.Button(action_frame, text="❌ Remove Member", 
                 bg="#E91E63", fg="white",
                 font=("Arial", 9, "bold"),
                 cursor="hand2", width=20, pady=6,
                 relief=tk.FLAT,
                 command=self.show_remove_group_member_dialog).pack(pady=3)
    
    def show_groups(self):
        """Tampilkan daftar semua group dengan tampilan card"""
        groups_win = tk.Toplevel(self.root)
        groups_win.title("Group List")
        groups_win.geometry("450x500")
        groups_win.transient(self.root)
        groups_win.configure(bg="#F5F5F5")
        
        header_frame = tk.Frame(groups_win, bg="#FF5722", height=60)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        tk.Label(header_frame, text="👥 All Groups", 
                font=("Arial", 14, "bold"),
                bg="#FF5722", fg="white").pack(pady=15)
        
        canvas = tk.Canvas(groups_win, bg="#F5F5F5")
        scrollbar = tk.Scrollbar(groups_win, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#F5F5F5")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        group_list = get_group_list()
        if not group_list:
            tk.Label(scrollable_frame, text="No groups created yet.",
                    font=("Arial", 11), fg="#999",
                    bg="#F5F5F5").pack(pady=50)
        else:
            for group_name, members in group_list.items():
                card = tk.Frame(scrollable_frame, bg="white", 
                               relief=tk.RAISED, borderwidth=1)
                card.pack(fill=tk.X, padx=15, pady=8)
                
                tk.Label(card, text=f"📁 {group_name}",
                        font=("Arial", 12, "bold"),
                        bg="white", fg="#FF5722").pack(anchor=tk.W, padx=15, pady=(10, 5))
                
                members_frame = tk.Frame(card, bg="white")
                members_frame.pack(fill=tk.X, padx=15, pady=(5, 10))
                
                if members:
                    tk.Label(members_frame, text=f"👤 Members ({len(members)}):",
                            font=("Arial", 10, "bold"),
                            bg="white", fg="#666").pack(anchor=tk.W)
                    for member in members:
                        tk.Label(members_frame, text=f"   • {member}",
                                font=("Arial", 9),
                                bg="white", fg="#666").pack(anchor=tk.W, pady=1)
                else:
                    tk.Label(members_frame, text="(no members yet)",
                            font=("Arial", 9, "italic"),
                            bg="white", fg="#999").pack(anchor=tk.W)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=0, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def show_group_message_dialog(self):
        """Dialog untuk pilih group dan buka window group chat terpisah"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Select Group Chat")
        dialog.geometry("400x280")
        dialog.transient(self.root)
        
        tk.Label(dialog, text="Select Group to Chat", 
                font=("Arial", 12, "bold")).pack(pady=15)
        
        tk.Label(dialog, text="Select Group:").pack()
        group_list = get_group_list()
        group_names = list(group_list.keys()) if group_list else ["No Groups"]
        group_select = ttk.Combobox(dialog, values=group_names, 
                                    state="readonly", width=35)
        group_select.pack(pady=10)
        if group_names and group_names[0] != "No Groups":
            group_select.current(0)
        
        info_label = tk.Label(dialog, text="", 
                             font=("Arial", 9),
                             fg="#666",
                             wraplength=350)
        info_label.pack(pady=10)
        
        def update_group_info():
            """Update info tentang group yang dipilih"""
            selected_group = group_select.get()
            if selected_group and selected_group != "No Groups":
                members = group_list.get(selected_group, [])
                member_count = len(members)
                member_list = ", ".join(members) if members else "No members yet"
                
                is_member = self.my_domain in members if self.my_domain else False
                membership_status = "✓ You are a member" if is_member else "ℹ You are not a member (you can still view)"
                
                info_text = f"{membership_status}\n{member_count} member(s): {member_list}"
                info_label.config(text=info_text)
            else:
                info_label.config(text="")
        
        group_select.bind("<<ComboboxSelected>>", lambda e: update_group_info())
        update_group_info()  
        
        def open_group_chat():
            group = group_select.get()
            
            if not group or group == "No Groups":
                messagebox.showerror("Error", "Select a group!", parent=dialog)
                return
            
            self.create_group_chat_window(group)
            dialog.destroy()
        
        tk.Button(dialog, text="OPEN GROUP CHAT", 
                 bg="#FF5722", fg="white",
                 font=("Arial", 11, "bold"),
                 padx=30, pady=10,
                 cursor="hand2",
                 command=open_group_chat).pack(pady=15)
    
    def create_group_chat_window(self, group_name):
        """Buat window chat terpisah untuk group"""
        group_win = tk.Toplevel(self.root)
        group_win.title(f"Group Chat - {group_name}")
        group_win.geometry("400x600")
        group_win.configure(bg="#F0F0F0")
        
        header_frame = tk.Frame(group_win, bg="#FF5722", height=90)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        title_frame = tk.Frame(header_frame, bg="#FF5722")
        title_frame.pack(side=tk.LEFT, padx=15, pady=10)
        
        tk.Label(title_frame, text=f"Group - {group_name}", 
                font=("Arial", 16, "bold"), 
                bg="#FF5722", fg="white").pack(anchor=tk.W)
        
        members = get_group_list().get(group_name, [])
        member_text = f"{len(members)} members" if members else "No members"
        tk.Label(title_frame, text=member_text, 
                font=("Arial", 9), 
                bg="#FF5722", fg="#FFE0B2").pack(anchor=tk.W)
        
        is_member = self.my_domain in members if self.my_domain else False
        status_text = "✓ You are a member" if is_member else "ℹ Viewing only (not a member)"
        tk.Label(title_frame, text=status_text, 
                font=("Arial", 8), 
                bg="#FF5722", fg="#FFE0B2").pack(anchor=tk.W)
        
        chat_frame = tk.Frame(group_win, bg="#FFE0B2")
        chat_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        chat_display = scrolledtext.ScrolledText(chat_frame, 
                                                 wrap=tk.WORD,
                                                 bg="#FFE0B2",
                                                 font=("Arial", 11),
                                                 bd=0,
                                                 padx=10,
                                                 pady=10)
        chat_display.pack(fill=tk.BOTH, expand=True)
        chat_display.config(state=tk.DISABLED)
        
        input_frame = tk.Frame(group_win, bg="white", height=60)
        input_frame.pack(fill=tk.X, side=tk.BOTTOM)
        input_frame.pack_propagate(False)
        
        message_entry = tk.Entry(input_frame, 
                                font=("Arial", 12),
                                bg="white",
                                fg="#999",
                                bd=0,
                                insertbackground="#FF5722")
        message_entry.pack(side=tk.LEFT, fill=tk.BOTH, 
                          expand=True, padx=15, pady=15)
        message_entry.insert(0, "Enter group message")
        
        def clear_placeholder(event):
            if message_entry.get() == "Enter group message":
                message_entry.delete(0, tk.END)
                message_entry.config(fg="#333")
        
        def add_placeholder(event):
            if not message_entry.get():
                message_entry.insert(0, "Enter group message")
                message_entry.config(fg="#999")
        
        message_entry.bind("<FocusIn>", clear_placeholder)
        message_entry.bind("<FocusOut>", add_placeholder)
        
        def add_group_message(message, is_sent=True):
            """Tampilkan pesan di group chat dengan styling yang sama seperti main chat"""
            chat_display.config(state=tk.NORMAL)
            time_str = datetime.now().strftime("%H:%M")
            
            chat_display.insert(tk.END, "\n")
            if is_sent:
                chat_display.insert(tk.END, f"                               {time_str}  \n", "right_info")
                chat_display.insert(tk.END, f"   {message}   \n", "sent")
            else:
                try:
                    if message.startswith("[") and "]" in message:
                        sender_part = message.split("]")[0] + "]"
                        actual_message = message[len(sender_part):].strip()
                        sender_name = sender_part.strip("[]")
                    else:
                        sender_name = "Unknown"
                        actual_message = message
                except:
                    sender_name = "Unknown"
                    actual_message = message
                
                chat_display.insert(tk.END, f"~ {sender_name}\n", "sender")
                chat_display.insert(tk.END, f"{actual_message}\n", "received")
                chat_display.insert(tk.END, f"  {time_str}\n", "left_info")
            chat_display.insert(tk.END, "\n")
  
            chat_display.tag_config("sent", 
                                   background="#DCF8C6",  
                                   foreground="#000",
                                   justify="right",
                                   relief=tk.SOLID,
                                   borderwidth=1,
                                   spacing1=5,
                                   spacing3=5,
                                   lmargin1=80,
                                   lmargin2=80,
                                   rmargin=10)
            chat_display.tag_config("right_info",
                                   foreground="#667781",
                                   font=("Arial", 8),
                                   justify="right")
            chat_display.tag_config("sender",
                                   foreground="#667781",
                                   font=("Arial", 9, "bold"),
                                   lmargin1=10)
            chat_display.tag_config("received",
                                   background="white",
                                   foreground="#000",
                                   relief=tk.SOLID,
                                   borderwidth=1,
                                   spacing1=5,
                                   spacing3=5,
                                   lmargin1=10,
                                   lmargin2=10,
                                   rmargin=80)
            chat_display.tag_config("left_info",
                                   foreground="#667781",
                                   font=("Arial", 8),
                                   lmargin1=10)
            
            chat_display.see(tk.END)
            chat_display.config(state=tk.DISABLED)
        
        def send_group_message():
            message = message_entry.get().strip()
            
            if not message or message == "Enter group message":
                return
            
            members = get_group_list().get(group_name, [])
            is_member = self.my_domain in members if self.my_domain else False
            
            if not is_member:
                response = messagebox.askyesno(
                    "Not a Member",
                    f"You are not a member of '{group_name}'.\n\nDo you want to send anyway?\n(Message will be sent to all members)",
                    parent=group_win
                )
                if not response:
                    return
            
            try:
                sender_name = self.my_domain if self.my_domain else "Unknown"
                formatted_message = f"[{sender_name}] {message}"
                
                send_group(group_name, formatted_message, sender_domain=self.my_domain)
                add_group_message(message, is_sent=True)
                message_entry.delete(0, tk.END)
                add_placeholder(None)
            
                status_msg = f"Message sent to group {group_name} ({len(members)} members)"
                self.add_system_message(status_msg)
                
                chat_display.config(state=tk.NORMAL)
                chat_display.insert(tk.END, f"\n[SENT TO GROUP] {len(members)} members\n", "system")
                chat_display.see(tk.END)
                chat_display.config(state=tk.DISABLED)
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to send: {e}", parent=group_win)
        
        message_entry.bind("<Return>", lambda e: send_group_message())
        
        send_btn = tk.Button(input_frame, text="SEND",
                            font=("Arial", 10, "bold"),
                            bg="#FF5722", fg="white",
                            bd=0, padx=20,
                            cursor="hand2",
                            command=send_group_message)
        send_btn.pack(side=tk.RIGHT, padx=10)
        
        chat_display.config(state=tk.NORMAL)
        chat_display.insert(tk.END, f"\n{'='*50}\n", "system")
        chat_display.insert(tk.END, f"[SYSTEM] Welcome to group: {group_name}\n", "system")
        chat_display.insert(tk.END, f"[SYSTEM] Members ({len(members)}): {', '.join(members) if members else 'No members yet'}\n", "system")
        
        chat_display.insert(tk.END, f"{'='*50}\n\n", "system")
        chat_display.tag_config("system",
                               foreground="#999",
                               font=("Arial", 9, "italic"),
                               justify="center")
        chat_display.config(state=tk.DISABLED)
        
        self.group_windows[group_name] = (group_win, chat_display, add_group_message)
      
        def on_group_window_close():
            if group_name in self.group_windows:
                del self.group_windows[group_name]
                print(f"[GROUP WINDOW] Closed {group_name}")
            group_win.destroy()
        
        group_win.protocol("WM_DELETE_WINDOW", on_group_window_close)
    
    def show_broadcast_dialog(self):
        """Dialog untuk broadcast message ke semua peer"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Broadcast Message")
        dialog.geometry("350x200")
        dialog.transient(self.root)
        
        tk.Label(dialog, text="Broadcast to All Peers", 
                font=("Arial", 12, "bold")).pack(pady=15)
        
        tk.Label(dialog, text="Message:").pack()
        msg_entry = tk.Entry(dialog, width=35, font=("Arial", 11))
        msg_entry.pack(pady=10)
        
        def send_broadcast():
            message = msg_entry.get().strip()
            if not message:
                messagebox.showerror("Error", "Enter a message!", parent=dialog)
                return
            
            try:
                broadcast(message)
                self.add_system_message(f"Broadcast sent to all peers")
                self.add_sent_message(f"[BROADCAST] {message}")
                messagebox.showinfo("Success", "Broadcast sent!", parent=dialog)
                dialog.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to broadcast: {e}", parent=dialog)
        
        tk.Button(dialog, text="BROADCAST", 
                 bg="#9C27B0", fg="white",
                 font=("Arial", 11, "bold"),
                 padx=40, pady=10,
                 cursor="hand2",
                 command=send_broadcast).pack(pady=20)
    
    def show_set_key_dialog(self):
        """Dialog untuk set encryption key"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Set Encryption Key")
        dialog.geometry("500x240")
        dialog.transient(self.root)
        
        tk.Label(dialog, text="Set Encryption Key", 
                font=("Arial", 12, "bold")).pack(pady=15)
        
        tk.Label(dialog, text="Enter Fernet Key (44 characters):", 
                font=("Arial", 9)).pack()
        key_entry = tk.Entry(dialog, width=50, font=("Arial", 10))
        key_entry.pack(pady=10)
        
        def generate_new_key():
            """Generate key baru dan masukkan ke entry"""
            new_key = gen_key()
            key_entry.delete(0, tk.END)
            key_entry.insert(0, new_key)
            messagebox.showinfo("Generated", f"New key generated:\\n{new_key[:20]}...", parent=dialog)
        
        def apply_key():
            key = key_entry.get().strip()
            if not key:
                messagebox.showerror("Error", "Enter a key!", parent=dialog)
                return
            if len(key) != 44:
                messagebox.showerror("Error", "Key must be 44 characters!", parent=dialog)
                return
            
            try:
                set_key(key)
                self.add_system_message("Encryption key set successfully")
                messagebox.showinfo("Success", "Encryption key activated!", parent=dialog)
                dialog.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"Invalid key: {e}", parent=dialog)
        
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=15)
        
        tk.Button(btn_frame, text="🔑 GENERATE KEY", 
                 bg="#FF9800", fg="white",
                 font=("Arial", 10, "bold"),
                 padx=20, pady=10,
                 cursor="hand2",
                 command=generate_new_key).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="✓ SET KEY", 
                 bg="#F44336", fg="white",
                 font=("Arial", 10, "bold"),
                 padx=30, pady=10,
                 cursor="hand2",
                 command=apply_key).pack(side=tk.LEFT, padx=5)
    
    def show_remove_group_member_dialog(self):
        """Dialog untuk remove member dari group"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Remove Group Member")
        dialog.geometry("350x250")
        dialog.transient(self.root)
        
        tk.Label(dialog, text="Remove Member from Group", 
                font=("Arial", 12, "bold")).pack(pady=15)
        
        tk.Label(dialog, text="Select Group:").pack()
        group_list = get_group_list()
        group_names = list(group_list.keys()) if group_list else ["No Groups"]
        group_select = ttk.Combobox(dialog, values=group_names, 
                                    state="readonly", width=30)
        group_select.pack(pady=5)
        if group_names and group_names[0] != "No Groups":
            group_select.current(0)
        
        tk.Label(dialog, text="Select Member to Remove:").pack(pady=(10, 0))
        member_select = ttk.Combobox(dialog, values=[], 
                                     state="readonly", width=30)
        member_select.pack(pady=5)
        
        def update_members():
            """Update member list based on selected group"""
            selected_group = group_select.get()
            if selected_group and selected_group != "No Groups":
                members = group_list.get(selected_group, [])
                member_select['values'] = members if members else ["No Members"]
                if members:
                    member_select.current(0)
                else:
                    member_select.set("No Members")
        
        group_select.bind("<<ComboboxSelected>>", lambda e: update_members())
        update_members()
        
        def remove_member():
            group = group_select.get()
            member = member_select.get()
            
            if not group or group == "No Groups":
                messagebox.showerror("Error", "Select a group!", parent=dialog)
                return
            if not member or member == "No Members":
                messagebox.showerror("Error", "Select a member!", parent=dialog)
                return
            
            try:
                if group in group_list and member in group_list[group]:
                    group_list[group].remove(member)
                    self.add_system_message(f"Removed {member} from {group}")
                    messagebox.showinfo("Success", f"{member} removed from {group}!", parent=dialog)
                    update_members()  
                else:
                    messagebox.showerror("Error", f"{member} not in {group}!", parent=dialog)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to remove: {e}", parent=dialog)
        
        tk.Button(dialog, text="REMOVE", 
                 bg="#E91E63", fg="white",
                 font=("Arial", 11, "bold"),
                 padx=40, pady=10,
                 cursor="hand2",
                 command=remove_member).pack(pady=20)
    
    def send_message(self):
        """Kirim pesan ke peer yang sedang di-chat"""
        message = self.message_entry.get().strip()
        
        if not message or message == "Enter message":
            return
        
        if not self.current_chat:
            messagebox.showwarning("Warning", "Please select a chat first!")
            return
        
        try:
            if send_direct(self.current_chat, message):
                self.add_sent_message(message)
                self.message_entry.delete(0, tk.END)
                self.add_placeholder(None)
            else:
                messagebox.showerror("Error", "Failed to send message!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to send message: {e}")
    
    def listen_server(self, port):
        """Server untuk listen incoming messages"""
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("0.0.0.0", port))
            server.listen(5)
            print(f"[LISTENING] Node running on 0.0.0.0:{port}")
            
            while True:
                conn, addr = server.accept()
                threading.Thread(target=self.handle_client, 
                               args=(conn, addr), 
                               daemon=True).start()
        except Exception as e:
            print(f"[SERVER ERROR] {e}")
            self.add_system_message(f"Server error: {e}")
    
    def handle_client(self, conn, addr):
        """Handle incoming connection"""
        try:
            data = conn.recv(4096)
            if data:
                msg = decrypt_message(data)
                if msg is not None:
                    if msg.startswith("GROUP_SYNC|"):
                        handle_group_sync(msg)
                        self.add_system_message("Group information updated")
                    elif msg.startswith("[GROUP:"):
                        try:
                            group_part = msg.split(']')[0] + ']'  
                            group_name = group_part.split(':')[1].rstrip(']')

                            rest = msg[len(group_part):].strip()
                            
                            print(f"[GROUP MSG RECEIVED] {msg}")

                            if group_name in self.group_windows:
                                window_data = self.group_windows[group_name]
                                if window_data and len(window_data) >= 3:
                                    add_message_func = window_data[2]
                                    add_message_func(rest, is_sent=False)
                            else:
                                print(f"[GROUP MSG] Group window '{group_name}' not open")
                        except Exception as parse_error:
                            print(f"[GROUP MSG PARSE ERROR] {parse_error}")
                    else:
                        self.add_received_message(msg, addr[0])
        except Exception as e:
            print(f"[HANDLE ERROR] {e}")
        finally:
            conn.close()
    
    def add_sent_message(self, message):
        """Tampilkan pesan yang dikirim"""
        self.chat_display.config(state=tk.NORMAL)
        time_str = datetime.now().strftime("%H:%M")
        
        self.chat_display.insert(tk.END, "\n")
        self.chat_display.insert(tk.END, f"                               {time_str}  \n", "right_info")
        self.chat_display.insert(tk.END, f"   {message}   \n", "sent")
        self.chat_display.insert(tk.END, "\n")
        
        self.chat_display.tag_config("sent", 
                                    background="#DCF8C6", 
                                    foreground="#000",
                                    justify="right",
                                    relief=tk.SOLID,
                                    borderwidth=1,
                                    spacing1=5,
                                    spacing3=5,
                                    lmargin1=80,
                                    lmargin2=80,
                                    rmargin=10)
        self.chat_display.tag_config("right_info",
                                    foreground="#667781",
                                    font=("Arial", 8),
                                    justify="right")
        
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
    
    def add_received_message(self, message, sender_ip):
        """Tampilkan pesan yang diterima"""
        self.chat_display.config(state=tk.NORMAL)
        time_str = datetime.now().strftime("%H:%M")
        
        sender_name = None
        peer_list = get_peer_list()
        for domain, (ip, _) in peer_list.items():
            if ip == sender_ip:
                sender_name = domain
                break
        
        if not sender_name:
            sender_name = sender_ip
        
        self.chat_display.insert(tk.END, "\n")
        self.chat_display.insert(tk.END, f"~ {sender_name}\n", "sender")
        self.chat_display.insert(tk.END, f"{message}\n", "received")
        self.chat_display.insert(tk.END, f"  {time_str}\n", "left_info")
        self.chat_display.insert(tk.END, "\n")
        
        self.chat_display.tag_config("sender",
                                    foreground="#667781",
                                    font=("Arial", 9, "bold"),
                                    lmargin1=10)
        self.chat_display.tag_config("received",
                                    background="white",
                                    foreground="#000",
                                    relief=tk.SOLID,
                                    borderwidth=1,
                                    spacing1=5,
                                    spacing3=5,
                                    lmargin1=10,
                                    lmargin2=10,
                                    rmargin=80)
        self.chat_display.tag_config("left_info",
                                    foreground="#667781",
                                    font=("Arial", 8),
                                    lmargin1=10)
        
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
    
    def add_system_message(self, message):
        """Tampilkan system message"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"\n[SYSTEM] {message}\n", "system")
        self.chat_display.tag_config("system",
                                    foreground="#667781",
                                    background="#FFF4C6",
                                    font=("Arial", 9, "italic"),
                                    justify="center",
                                    spacing1=3,
                                    spacing3=3)
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
    
    def clear_placeholder(self, event):
        """Clear placeholder text saat focus"""
        if self.message_entry.get() == "Enter message":
            self.message_entry.delete(0, tk.END)
            self.message_entry.config(fg="#333")
    
    def add_placeholder(self, event):
        """Tambah placeholder text saat unfocus"""
        if not self.message_entry.get():
            self.message_entry.insert(0, "Enter message")
            self.message_entry.config(fg="#999")
    
    def on_closing(self):
        """Handler saat aplikasi ditutup"""
        if messagebox.askyesno("Exit", "Are you sure you want to exit?"):
            if self.my_domain:
                try:
                    dns_deregister(self.my_domain)
                    print(f"[EXIT] Domain {self.my_domain} deregistered")
                except Exception as e:
                    print(f"[EXIT ERROR] Failed to deregister: {e}")
            
            self.root.destroy()


def main():
    """Fungsi utama untuk menjalankan aplikasi"""
    print("=" * 50)
    print("P2P Chat Application")
    print("=" * 50)
    print("Starting GUI...")
    
    root = tk.Tk()
    app = p2pGUI(root)
    
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    root.mainloop()
    
    print("\nApplication closed. Goodbye!")

if __name__ == "__main__":
    main()