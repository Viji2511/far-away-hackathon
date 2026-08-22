import os
import threading
from datetime import datetime
from typing import Dict, List, Any, Optional
from tinydb import TinyDB, Query

class HandoffDatabase:
    _db_instance: Optional[TinyDB] = None
    _db_path: str = ""
    _lock = threading.Lock()

    @classmethod
    def initialize(cls, db_path: Optional[str] = None) -> TinyDB:
        with cls._lock:
            if not cls._db_instance:
                if not db_path:
                    # Find root project directory
                    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                    data_dir = os.path.join(base_dir, "data")
                    os.makedirs(data_dir, exist_ok=True)
                    cls._db_path = os.path.join(data_dir, "handoff_notes_db.json")
                else:
                    cls._db_path = db_path
                    os.makedirs(os.path.dirname(cls._db_path), exist_ok=True)

                cls._db_instance = TinyDB(cls._db_path)
                print(f"[HandoffDatabase] Initialized TinyDB database at {cls._db_path}")
            return cls._db_instance

    @classmethod
    def get_db(cls) -> TinyDB:
        return cls.initialize()

    @classmethod
    def save_note(
        cls,
        incident_id: str,
        category: str,
        note_text: str,
        service_name: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Saves a generated handoff note to TinyDB.
        
        Categories:
          - 'clean_closure'
          - 'on_ground_help'
          - 'dept_handoff'
          - 'unresolved_followup'
        """
        with cls._lock:
            try:
                db = cls.initialize() # Safe initialized retrieve
                record = {
                    "incident_id": incident_id,
                    "category": category,
                    "note_text": note_text,
                    "service_name": service_name,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "metadata": metadata or {}
                }
                doc_id = db.insert(record)
                print(f"[HandoffDatabase] Successfully saved '{category}' note for incident {incident_id} (doc_id={doc_id})")
                return doc_id
            except Exception as e:
                print(f"[HandoffDatabase] Error saving note: {e}")
                return -1

    @classmethod
    def get_notes_by_category(cls, category: str) -> List[Dict[str, Any]]:
        try:
            db = cls.initialize()
            Note = Query()
            return db.search(Note.category == category)
        except Exception as e:
            print(f"[HandoffDatabase] Error searching by category: {e}")
            try:
                return [doc for doc in cls.get_all_notes() if isinstance(doc, dict) and doc.get("category") == category]
            except Exception:
                return []

    @classmethod
    def get_notes_by_incident(cls, incident_id: str) -> List[Dict[str, Any]]:
        try:
            db = cls.initialize()
            Note = Query()
            return db.search(Note.incident_id == incident_id)
        except Exception as e:
            print(f"[HandoffDatabase] Error searching by incident: {e}")
            try:
                return [doc for doc in cls.get_all_notes() if isinstance(doc, dict) and doc.get("incident_id") == incident_id]
            except Exception:
                return []

    @classmethod
    def get_all_notes(cls) -> List[Dict[str, Any]]:
        try:
            db = cls.initialize()
            return db.all()
        except Exception as e:
            print(f"[HandoffDatabase] Error getting all notes: {e}")
            return []

    @classmethod
    def clear_all(cls) -> None:
        with cls._lock:
            try:
                db = cls.initialize()
                db.truncate()
                print("[HandoffDatabase] All database records truncated.")
            except Exception as e:
                print(f"[HandoffDatabase] Error truncating database: {e}")
