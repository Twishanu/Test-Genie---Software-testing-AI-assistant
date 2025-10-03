
import os
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv
from typing import List, Dict, Any
import json
import shutil

load_dotenv()

class DBOperations:
    def __init__(self):
        self.db_params = {
            "user": os.getenv("DB_USER"),
            "password": os.getenv("DB_PASS"),
            "host": os.getenv("DB_HOST"),
            "port": os.getenv("DB_PORT"),
            "dbname": os.getenv("DB_NAME")  
        }
        self.connection = None
        self.connectDB()
        self.deleteFromChromadbs()

    def connectDB(self):
        try:
            self.connection = psycopg.connect(**self.db_params, row_factory=dict_row)
            print("Connection is successful...")
        except Exception as e:
            print(f"Error: {e} while connecting to the Postgres DB")

    def getChats(self) -> List[Dict[str, Any]]:
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT chat_id, title, created_at, updated_at FROM chats ORDER BY updated_at DESC")
                # fetchall() now returns a list of dictionaries automatically
                chats = cursor.fetchall()
                return chats
        except Exception as e:
            print(f"Error: {e} fetching chats")
            return []
    def getChatIDs(self) -> list[str]:
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT chat_id FROM chats")
                rows = cursor.fetchall()
                return [str(row["chat_id"]) for row in rows]
        except Exception as e:
            print(f"Error fetching chat IDs: {e}")
            return []
    def cleanup_chroma_dirs(self, base_dir: str, valid_chat_ids: list[str]):
        try:
            for folder_name in os.listdir(base_dir):
                folder_path = os.path.join(base_dir, folder_name)
                if os.path.isdir(folder_path) and folder_name.startswith("ChatID-"):
                    chat_id = folder_name.replace("ChatID-", "")
                    if chat_id not in valid_chat_ids:
                        try:
                            shutil.rmtree(folder_path)
                            print(f"Deleted extra Chroma folder: {folder_name}")
                        except Exception as e:
                            print(f"Error deleting {folder_name}: {e}")
        except Exception as e:
            print(f"Error scanning {base_dir}: {e}")
        
    # function to scan the db and delete chromadbs if extra exists
    def deleteFromChromadbs(self):
        chat_ids = DBOperations.getChatIDs(self)
        valid_chat_ids = [str(cid) for cid in chat_ids]
        DBOperations.cleanup_chroma_dirs(self, "chroma_dbs", valid_chat_ids)
    
    def getChatMessages(self, chat_id: str) -> List[Dict[str, str]]:
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT role, content, created_at FROM messages WHERE chat_id = %s ORDER BY created_at ASC",
                               (chat_id,))
                messages = cursor.fetchall()
                return messages  # Returns dictionaries due to row_factory
        except Exception as e:
            print(f"Error {e} while fetching messages from this chat")
            return []

    def createChats(self, title: str = "Untitled chat") -> str:
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("INSERT INTO chats (title) VALUES (%s) RETURNING chat_id",
                               (title,))
                # fetchone() now returns a dictionary, so access by key
                chat_id = cursor.fetchone()['chat_id']
                self.connection.commit()
                return chat_id
        except Exception as e:
            print(f"Error: {e} could not create a new chat")
            self.connection.rollback()
            return ""

    def update_chat_title(self, chat_id: str, new_title: str) -> bool:
        """Update the title of an existing chat"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE chats SET title = %s, updated_at = NOW() WHERE chat_id = %s",
                    (new_title, chat_id)
                )
                self.connection.commit()
                return True
        except Exception as e:
            print(f"Error updating chat title: {e}")
            self.connection.rollback()
            return False

    def addMessage(self, chat_id: str, role: str, content: str):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO messages (chat_id, role, content) VALUES (%s, %s, %s)",
                    (chat_id, role, content)
                )
                # It's better to update the chat in a single statement
                cursor.execute(
                    "UPDATE chats SET updated_at = NOW() WHERE chat_id = %s",
                    (chat_id,)
                )
                self.connection.commit()
        except Exception as e:
            print(f"Error adding message: {e}")
            self.connection.rollback()

    def delete_chat(self, chat_id: str) -> bool:
        """Delete chat and return success status for embedding cleanup"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("DELETE FROM chats WHERE chat_id = %s", (chat_id,))
                self.connection.commit()
                return True
        except Exception as e:
            print(f"Error deleting chat: {e}")
            self.connection.rollback()
            return False

bot = DBOperations()