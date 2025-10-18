import requests
import urllib3
import time
import psutil
from pypresence import Presence

CLIENT_ID = "1429186387847938159" 
REFRESH_RATE = 10
CHECK_INTERVAL = 15
LOL_PROCESS = "LeagueClientUx.exe"

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

rpc = None
connected = False

def is_game_running():
    try:
        r = requests.get("https://127.0.0.1:2999/liveclientdata/allgamedata", verify=False, timeout=2)
        return r.status_code == 200
    except requests.exceptions.RequestException:
        return False

def get_game_data():
    try:
        r = requests.get("https://127.0.0.1:2999/liveclientdata/allgamedata", verify=False, timeout=3)
        if r.status_code == 200:
            return r.json()
        return None
    except requests.exceptions.RequestException as e:
        print(f"⚠️ Błąd pobierania danych: {e}")
        return None

def connect_rpc():
    global rpc, connected
    if not connected:
        try:
            rpc = Presence(CLIENT_ID)
            rpc.connect()
            connected = True
            print("✅ Połączono z Discordem Rich Presence")
        except Exception as e:
            print(f"⚠️ Nie udało się połączyć z Discordem: {e}")
            connected = False

def disconnect_rpc():
    global rpc, connected
    if connected and rpc:
        try:
            rpc.close()
            print("🔌 Rozłączono z Discordem")
        except Exception as e:
            print(f"⚠️ Błąd przy rozłączaniu: {e}")
        connected = False
        rpc = None

def update_presence():
    if not connected or not rpc:
        print("⚠️ RPC nie jest połączone")
        return

    data = get_game_data()
    if not data:
        try:
            rpc.update(
                details="Czekanie na mecz...",
                state="W menu",
                large_image="lol_logo",
                large_text="League of Legends"
            )
            print("📊 Status: W menu")
        except Exception as e:
            print(f"⚠️ Błąd aktualizacji RPC (menu): {e}")
        return

    if "activePlayer" not in data or "allPlayers" not in data:
        try:
            rpc.update(
                details="Czekanie na mecz...",
                state="W menu",
                large_image="lol_logo"
            )
            print("📊 Status: Brak pełnych danych")
        except Exception as e:
            print(f"⚠️ Błąd aktualizacji RPC: {e}")
        return

    try:
        me = data["activePlayer"]
        name = me.get("summonerName", "Gracz")

        player = next((p for p in data["allPlayers"] if p.get("summonerName") == name), None)
        if not player:
            rpc.update(details="Czekanie na mecz...", state="W menu", large_image="lol_logo")
            print("📊 Status: Gracz nie znaleziony")
            return

        champ = player.get("championName", "Nieznany")
        k = player.get("scores", {}).get("kills", 0)
        d = player.get("scores", {}).get("deaths", 0)
        a = player.get("scores", {}).get("assists", 0)
        cs = player.get("scores", {}).get("creepScore", 0)
        level = me.get("level", 1)
        
        my_team = player.get("team", "ORDER")
        
        team_kills = 0
        enemy_kills = 0
        
        for p in data["allPlayers"]:
            player_kills = p.get("scores", {}).get("kills", 0)
            if p.get("team") == my_team:
                team_kills += player_kills
            else:
                enemy_kills += player_kills

        rpc.update(
            details=f"Lvl {level} • {k}/{d}/{a} • {cs} CS • ⚔️ {team_kills} - {enemy_kills} ",
            state=f"{champ} - {name}",
            large_image="lol_logo",
            start=int(time.time() - data.get("gameData", {}).get("gameTime", 0))
        )
        
        print(f"📊 {champ} L{level} | {k}/{d}/{a} | {cs} CS | Wynik: {team_kills}-{enemy_kills}")

    except Exception as e:
        print(f"⚠️ Błąd przy przetwarzaniu danych: {e}")
        try:
            rpc.update(details="Czekanie na mecz...", state="W menu", large_image="lol_logo")
        except Exception as e2:
            print(f"⚠️ Błąd aktualizacji RPC (fallback): {e2}")

print("🎮 Czekanie na uruchomienie meczu League of Legends...")

while True:
    try:
        if is_game_running():
            connect_rpc()
            if connected:
                print("✅ Gra wykryta, aktualizacja statusu...")
                
                try:
                    rpc.update(state="W menu", details="Czekanie na mecz...", large_image="lol_logo")
                    print("📊 Ustawiono początkowy status")
                except Exception as e:
                    print(f"⚠️ Błąd pierwszej aktualizacji: {e}")
                
                while is_game_running():
                    update_presence()
                    time.sleep(REFRESH_RATE)

                disconnect_rpc()
                print("💤 Gra zakończona, czekam na kolejny mecz...")
            else:
                print("⚠️ Nie udało się połączyć z Discord RPC, ponowna próba za 15s...")
                time.sleep(CHECK_INTERVAL)
        else:
            time.sleep(CHECK_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n⛔ Przerywanie programu...")
        disconnect_rpc()
        break
    except Exception as e:
        print(f"⚠️ Nieoczekiwany błąd w głównej pętli: {e}")
        disconnect_rpc()
        time.sleep(CHECK_INTERVAL)
