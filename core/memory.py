import sqlite3
import json
import uuid
from datetime import datetime

try:
    import chromadb
except ImportError:
    chromadb = None

class CoreMemory:
    def __init__(self):
        # Conversations (SQLite)
        self.sql = sqlite3.connect("friday_os_state.db")
        self.sql.execute("CREATE TABLE IF NOT EXISTS conversation (id INTEGER PRIMARY KEY, role TEXT, text TEXT)")
        self.sql.execute("CREATE TABLE IF NOT EXISTS rl_policy (id INTEGER PRIMARY KEY, intent TEXT, seq TEXT, score REAL)")
        self.sql.commit()
        
        # Deep Embeddings (Chroma)
        if chromadb:
            self.chroma = chromadb.PersistentClient(path="./friday_embedding_store")
            self.vector_store = self.chroma.get_or_create_collection(name="friday_memory")
        else:
            self.vector_store = None

    # --- Phase 3: Conversational & Long Term ---
    def retrieve_deep_memory(self, string_query):
        if not self.vector_store: return []
        res = self.vector_store.query(query_texts=[string_query], n_results=1)
        if res and res["documents"] and len(res["documents"][0]) > 0:
            return res["documents"][0]
        return []

    # --- Phase 5: Deep Q-Learning Policy Store ---
    def get_rl_policy(self, current_intent):
        cursor = self.sql.cursor()
        cursor.execute("SELECT intent, seq, score FROM rl_policy")
        guidance = []
        user_words = set(current_intent.lower().split())
        
        for intent_db, seq, score in cursor.fetchall():
            db_words = set(intent_db.split())
            if len(user_words & db_words) >= 2: # Overlap threshold
                clean_seq = json.loads(seq)
                if score >= 1.0: guidance.append(f"SUCCESSFUL EXPERIENCED PIPELINE: For '{intent_db}', use Tool Array -> {clean_seq}.")
                elif score <= -1.0: guidance.append(f"FAILED EXPERIENCED LOOP: Avoid routing Tool Array {clean_seq} for '{intent_db}'.")
        return "\n".join(guidance)

    def apply_rl_reward(self, intent, tool_array, val_y_n):
        if not tool_array: return
        reward = 1.0 if val_y_n == 'y' else -1.0 if val_y_n == 'n' else 0.0
        seq = json.dumps(tool_array)
        
        c = self.sql.cursor()
        c.execute("SELECT id, score FROM rl_policy WHERE intent=? AND seq=?", (intent, seq))
        row = c.fetchone()
        
        if row: c.execute("UPDATE rl_policy SET score=? WHERE id=?", (row[1]+reward, row[0]))
        else: c.execute("INSERT INTO rl_policy (intent, seq, score) VALUES (?, ?, ?)", (intent, seq, float(reward)))
        self.sql.commit()
