import socket
import threading
import json  
from cryptography.fernet import Fernet

dns_cache = {}  
DNS_SERVER_IP = "" 
DNS_SERVER_PORT = 5007

def __send_dns_udp(data_dict):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM) 
        s.settimeout(3)
        msg = json.dumps(data_dict).encode()
        s.sendto(msg, (DNS_SERVER_IP, DNS_SERVER_PORT))
        data, _ = s.recvfrom(1024)
        s.close()
        return json.loads(data.decode())
    except Exception as e:
        print(f"[DNS ERROR] {e}")
        return None

def dns_register(domain, ip):
    print(f"[DNS] Mendaftarkan {domain} -> {ip}...")
    resp = __send_dns_udp({
        "action": "REGISTER", 
        "domain": domain, 
        "ip": ip, 
        "ttl": 300
    })
    if resp:
        print(f"[DNS REGISTER] Status: {resp.get('status')}")

def dns_deregister(domain):
    """Deregister domain dari DNS server"""
    print(f"[DNS] Deregistering {domain}...")
    resp = __send_dns_udp({
        "action": "DEREGISTER",
        "domain": domain
    })
    if resp:
        print(f"[DNS DEREGISTER] Status: {resp.get('status')}")
    return resp

def dns_lookup(domain):
    if domain in dns_cache:
        print(f"[DNS CACHE] {domain} -> {dns_cache[domain]}")
        return dns_cache[domain]
    
    resp = __send_dns_udp({"action": "QUERY", "domain": domain})
    
    if resp and resp.get("status") == "OK":
        ip = resp.get("ip")
        dns_cache[domain] = ip
        print(f"[DNS] Ditemukan: {domain} -> {ip}")
        return ip
    else:
        msg = resp.get("message") if resp else "No Response"
        print(f"[DNS] Gagal: {msg}")
        return None
        
peer_list = {}
group_list = {}

def add_peer(domain, ip, port):
    peer_list[domain] = (ip, port)
    print(f"[PEER ADDED] {domain} -> {ip}:{port}")
    return True

def get_peer_list():
    return peer_list.copy()

def remove_peer(domain):
    if domain in peer_list:
        del peer_list[domain]
        print(f"[PEER REMOVED] {domain}")
        return True
    return False

def create_group(name, creator_domain=None):
    if name in group_list:
        print(f"[ERROR] Group {name} sudah ada")
        return False
    
    initial_members = [creator_domain] if creator_domain else []
    group_list[name] = initial_members
    
    if creator_domain:
        print(f"[GROUP] {name} dibuat oleh {creator_domain} (auto-added as member)")
    else:
        print(f"[GROUP] {name} dibuat")
    return True

def get_group_list():
    return group_list.copy()

current_key = None
cipher = None

def gen_key():
    return Fernet.generate_key().decode()

def set_key(key_str):
    global current_key, cipher
    try:
        current_key = key_str
        cipher = Fernet(key_str.encode())
        print("[KEY SET] Enkripsi aktif")
    except Exception as e:
        current_key = None
        cipher = None
        print(f"[ERROR] Gagal set key: {e}")

def show_key():
    if current_key:
        print(f"[KEY] {current_key}")
    else:
        print("[KEY] Tidak ada key aktif")

def encrypt_message(msg: str) -> bytes:
    if cipher is None:
        return msg.encode()
    return cipher.encrypt(msg.encode())

def decrypt_message(data: bytes):
    if cipher is None:
        return data.decode(errors="replace")
    try:
        return cipher.decrypt(data).decode()
    except Exception:
        try:
            ctext = data.decode()
        except:
            ctext = repr(data)
        print(f"[ENCRYPTED RECEIVED] {ctext}")
        print("[ERROR] Gagal mendekripsi pesan (key mungkin salah).")
        return None

def listen_server(port):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("0.0.0.0", port))
    server.listen()
    print(f">> [LISTENING] Node berjalan di 0.0.0.0:{port}")

    while True:
        conn, addr = server.accept()
        data = conn.recv(4096)
        msg = decrypt_message(data)
        if msg is not None:
            if msg.startswith("GROUP_SYNC|"):
                handle_group_sync(msg)
            else:
                print(f"\nPesan dari {addr}: {msg}\n>> ", end="")
        conn.close()

def send_direct(peer, message):
    if peer not in peer_list:
        print("[ERROR] Peer tidak ditemukan")
        return False
    ip, port = peer_list[peer]
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((ip, port))
        data = encrypt_message(message)
        s.sendall(data)
        s.close()
        return True
    except Exception as e:
        print(f"[ERROR] Tidak dapat mengirim pesan ke peer: {e}")
        return False

def broadcast(message):
    for peer in peer_list:
        send_direct(peer, message)

def create_group(name, creator_domain=None):
    if name in group_list:
        print(f"[ERROR] Group {name} sudah ada")
        return False
    
    initial_members = [creator_domain] if creator_domain else []
    group_list[name] = initial_members
    
    if creator_domain:
        print(f"[GROUP] {name} dibuat oleh {creator_domain} (auto-member)")
    else:
        print(f"[GROUP] {name} dibuat")
    
    return True

def sync_group_to_peer(peer, group_name):
    """Kirim info group ke peer supaya mereka tau group exists"""
    if peer not in peer_list:
        return False
    
    members = group_list.get(group_name, [])
    sync_msg = f"GROUP_SYNC|{group_name}|{','.join(members)}"
    
    try:
        send_direct(peer, sync_msg)
        print(f"[GROUP SYNC] Sent group info '{group_name}' to {peer}")
        return True
    except Exception as e:
        print(f"[GROUP SYNC ERROR] Failed to sync to {peer}: {e}")
        return False

def add_group_member(group, peer):
    if group not in group_list:
        print("[ERROR] Grup tidak ditemukan")
        return False
    if peer not in peer_list:
        print("[ERROR] Peer tidak ditemukan di peer list. Tambahkan peer terlebih dahulu!")
        return False
    if peer in group_list[group]:
        print(f"[WARNING] {peer} sudah ada di {group}")
        return False

    group_list[group].append(peer)
    print(f"[GROUP] {peer} ditambahkan ke {group}")
    
    sync_success = sync_group_to_peer(peer, group)
    
    if sync_success:
        print(f"[GROUP SYNC] Successfully synced to {peer}")
        for member in group_list[group]:
            if member != peer and member in peer_list:  
                sync_group_to_peer(member, group)
    else:
        print(f"[GROUP SYNC WARNING] Could not sync to {peer}.")
        print(f"[GROUP SYNC WARNING] Peer {peer} might not have you in their peer list yet.")
        print(f"[GROUP SYNC WARNING] They won't see the group until they add you back.")
    
    return True

def handle_group_sync(sync_data, sender_domain=None):
    """Handle GROUP_SYNC message dari peer lain"""
    try:
        parts = sync_data.split('|')
        if len(parts) < 3:
            return
        
        group_name = parts[1]
        members_str = parts[2]
        members = members_str.split(',') if members_str else []
        
        if sender_domain and sender_domain not in peer_list:
            print(f"[GROUP SYNC REJECTED] Unknown sender: {sender_domain}")
            print(f"[GROUP SYNC REJECTED] Add {sender_domain} to peer list first!")
            return
        
        group_list[group_name] = members
        print(f"[GROUP SYNC RECEIVED] Group '{group_name}' updated with members: {members}")
        
        if sender_domain and sender_domain in members and sender_domain not in peer_list:
            print(f"[GROUP SYNC WARNING] You are in group '{group_name}' but haven't added all members yet.")
            print(f"[GROUP SYNC WARNING] Add {sender_domain} to fully participate.")
            
    except Exception as e:
        print(f"[GROUP SYNC ERROR] Failed to process sync: {e}")

def send_group(group, message, sender_domain=None):
    """
    Send message to all group members
    
    Args:
        group: Group name
        message: Message to send
        sender_domain: Domain of sender (to skip sending to self)
    """
    if group not in group_list:
        print("[ERROR] Grup tidak ditemukan")
        return
    
    members = group_list[group]
    if not members:
        print("[WARNING] Group has no members")
        return
    
    sent_count = 0
    failed_peers = []
    
    for peer in members:
        if sender_domain and peer == sender_domain:
            continue
            
        if peer not in peer_list:
            print(f"[WARNING] Skipping {peer} - not in peer list (they haven't added you)")
            failed_peers.append(peer)
            continue
        
        success = send_direct(peer, f"[GROUP:{group}] {message}")
        if success:
            sent_count += 1
        else:
            failed_peers.append(peer)
    
    if sent_count > 0:
        print(f"[GROUP SEND] Message sent to {sent_count}/{len(members)} members")
    
    if failed_peers:
        print(f"[GROUP SEND WARNING] Failed to send to: {', '.join(failed_peers)}")
        print(f"[GROUP SEND WARNING] Make sure these peers have added you to their peer list")

def debug_print_state():
    print("\n" + "="*60)
    print("DEBUG STATE - P2P CHAT")
    print("="*60)
    
    print("\n[DNS CACHE]")
    if dns_cache:
        for domain, ip in dns_cache.items():
            print(f"  {domain} -> {ip}")
    else:
        print("  (empty)")
    
    print("\n[PEER LIST]")
    if peer_list:
        for domain, (ip, port) in peer_list.items():
            print(f"  {domain} -> {ip}:{port}")
    else:
        print("  (empty)")
    
    print("\n[GROUP LIST]")
    if group_list:
        for group_name, members in group_list.items():
            print(f"  {group_name}:")
            if members:
                for member in members:
                    print(f"    - {member}")
            else:
                print("    (no members)")
    else:
        print("  (empty)")
    
    print("\n[ENCRYPTION]")
    if cipher is not None:
        print(f"  Status: ACTIVE")
        print(f"  Key: {current_key[:10]}...{current_key[-10:] if current_key else ''}")
    else:
        print("  Status: DISABLED")
    
    print("\n[DNS SERVER]")
    print(f"  IP: {DNS_SERVER_IP}")
    print(f"  Port: {DNS_SERVER_PORT}")
    
    print("="*60 + "\n")

def start_cli():
    print("="*60)
    print("P2P CHAT - DEBUG MODE")
    print("="*60)
    
    my_domain = input("Masukkan domain untuk node ini: ").strip()
    port = int(input("Masukkan port untuk node ini: "))
    threading.Thread(target=listen_server, args=(port,), daemon=True).start()

    print("\n>> DEBUGGING COMMANDS:")
    print("  /debug                    # Print semua state (peer, group, encryption)")
    print("  /genkey                   # Generate encryption key baru")
    print("  /setkey KEY               # Set encryption key")
    print("  /showkey                  # Tampilkan encryption key aktif")
    print("  /register domain ip       # Register domain ke DNS server")
    print("  /lookup domain            # Lookup domain dari DNS server")
    print("  /add domain port          # Tambah peer ke list")
    print("  /remove domain            # Hapus peer dari list")
    print("  /peers                    # Lihat semua peer")
    print("  /msg domain pesan         # Kirim pesan ke peer")
    print("  /broadcast pesan          # Kirim pesan ke semua peer")
    print("  /group create nama        # Buat group baru")
    print("  /group add namaGroup peer # Tambah peer ke group")
    print("  /group send namaGroup msg # Kirim pesan ke group")
    print("  /group remove namaGroup peer # Hapus peer dari group")
    print("  /groups                   # Lihat semua group")
    print("  /exit                     # Keluar program\n")

    while True:
        try:
            cmd = input(">> ").strip().split()
            if not cmd:
                continue

            if cmd[0] == "/debug":
                debug_print_state()

            elif cmd[0] == "/genkey":
                new_key = gen_key()
                print(f"[DEBUG] Generated new key: {new_key}")
                print("[DEBUG] Use /setkey <key> to activate it")

            elif cmd[0] == "/setkey":
                if len(cmd) < 2:
                    print("[ERROR] Usage: /setkey <key>")
                    continue
                set_key(cmd[1])
                print(f"[DEBUG] Encryption key set: {cmd[1][:10]}...{cmd[1][-10:]}")

            elif cmd[0] == "/showkey":
                show_key()

            elif cmd[0] == "/register":
                if len(cmd) < 3:
                    print("[ERROR] Usage: /register <domain> <ip>")
                    continue
                dns_register(cmd[1], cmd[2])
                print(f"[DEBUG] Registered: {cmd[1]} -> {cmd[2]}")

            elif cmd[0] == "/lookup":
                if len(cmd) < 2:
                    print("[ERROR] Usage: /lookup <domain>")
                    continue
                result = dns_lookup(cmd[1])
                print(f"[DEBUG] Lookup result: {result}")

            elif cmd[0] == "/add":
                if len(cmd) < 3:
                    print("[ERROR] Usage: /add <domain> <port>")
                    continue
                    
                host = cmd[1] 
                portx = int(cmd[2])

                if not host.replace(".", "").isdigit():
                    ip = dns_lookup(host)
                    if ip is None: 
                        print(f"[DEBUG] DNS lookup failed for {host}")
                        continue 
                else:
                    ip = host 
                
                add_peer(host, ip, portx)
                print(f"[DEBUG] Peer added to list: {host} -> {ip}:{portx}")
                print(f"[DEBUG] Total peers: {len(peer_list)}")

            elif cmd[0] == "/remove":
                if len(cmd) < 2:
                    print("[ERROR] Usage: /remove <domain>")
                    continue
                success = remove_peer(cmd[1])
                if success:
                    print(f"[DEBUG] Peer removed: {cmd[1]}")
                    print(f"[DEBUG] Total peers: {len(peer_list)}")
                else:
                    print(f"[DEBUG] Peer not found: {cmd[1]}")

            elif cmd[0] == "/msg":
                if len(cmd) < 3:
                    print("[ERROR] Usage: /msg <domain> <message>")
                    continue
                message = " ".join(cmd[2:])
                print(f"[DEBUG] Sending to {cmd[1]}: {message}")
                send_direct(cmd[1], message)

            elif cmd[0] == "/broadcast":
                if len(cmd) < 2:
                    print("[ERROR] Usage: /broadcast <message>")
                    continue
                message = " ".join(cmd[1:])
                print(f"[DEBUG] Broadcasting to {len(peer_list)} peers: {message}")
                broadcast(message)

            elif cmd[0] == "/group":
                if len(cmd) < 2:
                    print("[ERROR] Usage: /group <create|add|send|remove> ...")
                    continue
                    
                if cmd[1] == "create":
                    if len(cmd) < 3:
                        print("[ERROR] Usage: /group create <groupName>")
                        continue
                    create_group(cmd[2], creator_domain=my_domain)
                    print(f"[DEBUG] Group created: {cmd[2]}")
                    print(f"[DEBUG] You ({my_domain}) are auto-member")
                    print(f"[DEBUG] Total groups: {len(group_list)}")
                    
                elif cmd[1] == "add":
                    if len(cmd) < 4:
                        print("[ERROR] Usage: /group add <groupName> <peer>")
                        continue
                    success = add_group_member(cmd[2], cmd[3])
                    if success:
                        print(f"[DEBUG] Added {cmd[3]} to group {cmd[2]}")
                        print(f"[DEBUG] Group {cmd[2]} members: {group_list.get(cmd[2], [])}")
                    else:
                        print(f"[DEBUG] Group not found: {cmd[2]}")
                        
                elif cmd[1] == "send":
                    if len(cmd) < 4:
                        print("[ERROR] Usage: /group send <groupName> <message>")
                        continue
                    message = " ".join(cmd[3:])
                    group_name = cmd[2]
                    if group_name in group_list:
                        print(f"[DEBUG] Sending to group {group_name} ({len(group_list[group_name])} members): {message}")
                    send_group(group_name, message)
                    
                elif cmd[1] == "remove":
                    if len(cmd) < 4:
                        print("[ERROR] Usage: /group remove <groupName> <peer>")
                        continue
                    group_name = cmd[2]
                    peer = cmd[3]
                    if group_name in group_list and peer in group_list[group_name]:
                        group_list[group_name].remove(peer)
                        print(f"[DEBUG] Removed {peer} from group {group_name}")
                        print(f"[DEBUG] Group {group_name} members: {group_list[group_name]}")
                    else:
                        print(f"[DEBUG] Peer {peer} not in group {group_name}")

            elif cmd[0] == "/groups":
                print("\n[DEBUG] All Groups:")
                if group_list:
                    for group_name, members in group_list.items():
                        print(f"  {group_name}: {members}")
                else:
                    print("  (no groups)")
                print()

            elif cmd[0] == "/peers":
                print("\n[DEBUG] All Peers:")
                if peer_list:
                    for domain, (ip, port) in peer_list.items():
                        print(f"  {domain} -> {ip}:{port}")
                else:
                    print("  (no peers)")
                print()

            elif cmd[0] == "/exit":
                print("[DEBUG] Exiting...")
                break
            
            else:
                print(f"[ERROR] Unknown command: {cmd[0]}")
                print("Type /debug to see current state")
                
        except ValueError as e:
            print(f"[ERROR] Invalid value: {e}")
            
        except Exception as e:
            print(f"[ERROR] {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            
        except KeyboardInterrupt:
            print("\n[DEBUG] Interrupted. Exiting...")
            break
    
    print("[DEBUG] CLI closed")

if __name__ == "__main__":
    start_cli()
