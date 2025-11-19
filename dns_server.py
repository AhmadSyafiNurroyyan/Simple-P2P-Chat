import socket
import json
import time
import os

HOST = '0.0.0.0'  
PORT = 5007
STORAGE_FILE = 'dns_records.json'
BUFFER_SIZE = 1024

def load_records():
    if not os.path.exists(STORAGE_FILE):
        return {}
    try:
        with open(STORAGE_FILE, 'r') as f:
            return json.load(f)
    except:
        return {}

def save_records(records):
    with open(STORAGE_FILE, 'w') as f:
        json.dump(records, f, indent=2)

def handle_register(domain, ip, records):
    if not domain or not ip:
        return {"status": "ERROR", "message": "Domain atau IP hilang."}
    
    ttl = 500 
    
    records[domain] = {
        "ip": ip,
        "timestamp": time.time(), 
        "ttl": ttl
    }
    
    print(f"[REGISTER] {domain} -> {ip} (TTL: {ttl}s) [OK]")
    return {"status": "OK", "message": "Registrasi berhasil"}

def handle_query(domain, records):
    record = records.get(domain)
    
    if not record:
        return {"status": "NOT_FOUND", "message": "Domain tidak terdaftar"}

    current_time = time.time()
    sisa_ttl = int(record['timestamp'] + record['ttl'] - current_time)
    
    if sisa_ttl > 0:
        print(f"[QUERY] {domain} -> {record['ip']} (sisa TTL: {sisa_ttl}s)")
        return {
            "status": "OK",
            "ip": record['ip'],
            "ttl": sisa_ttl,
            "message": "Domain ditemukan"
        }
    else:
        del records[domain]
        save_records(records) 
        print(f"[QUERY] {domain} sudah expired, dihapus.")
        return {"status": "EXPIRED", "message": "Domain kedaluwarsa"}

def handle_deregister(domain, records):
    if domain in records:
        del records[domain]
        print(f"[DEREGISTER] {domain} berhasil dihapus [OK]")
        return {"status": "OK", "message": "Domain berhasil dihapus"}
    else:
        return {"status": "NOT_FOUND", "message": "Domain tidak ditemukan"}

def start_server():
    print("=" * 50)
    print("DNS SERVER")
    print("=" * 50)
    
    records = load_records()
    
    try:
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        server_socket.bind((HOST, PORT))
        print(f"[INFO] Server berjalan di {HOST}:{PORT}")
        print("=" * 50)
    except Exception as e:
        print(f"[ERROR] Gagal start server: {e}")
        return
    
    while True:
        try:
            data, client_address = server_socket.recvfrom(BUFFER_SIZE)
        
            try:
                request = json.loads(data.decode('utf-8'))
                action = request.get('action')
                domain = request.get('domain')
                
                print(f"\n[REQUEST] dari {client_address[0]}:{client_address[1]}")
                print(f"Action: {action}, Domain: {domain}")
                
                if action == "REGISTER":
                    ip = request.get('ip')
                    response = handle_register(domain, ip, records)
                    if response['status'] == 'OK':
                        save_records(records) 
                
                elif action == "QUERY":
                    response = handle_query(domain, records)
                    if response['status'] == 'EXPIRED':
                        save_records(records)
                
                elif action == "DEREGISTER":
                    response = handle_deregister(domain, records)
                    if response['status'] == 'OK':
                        save_records(records) 
                
                else:
                    response = {"status": "ERROR", "message": "Aksi tidak dikenal."}
                
            except json.JSONDecodeError:
                response = {"status": "ERROR", "message": "Format JSON tidak valid"}
            except Exception as e:
                response = {"status": "ERROR", "message": f"Server error: {str(e)}"}
            
            server_socket.sendto(json.dumps(response).encode('utf-8'), client_address)
            print(f"[RESPONSE] Status: {response['status']}")
        
        except KeyboardInterrupt:
            print("\n" + "=" * 50)
            print("[INFO] Server dihentikan oleh user")
            save_records(records) 
            print("=" * 50)
            break
        
        except Exception as e:
            print(f"[ERROR] {e}")

if __name__ == "__main__":
    start_server()