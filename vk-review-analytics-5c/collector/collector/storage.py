from typing import Dict, Any, Optional
from pymongo import MongoClient
import psycopg2

class Storage:
    def __init__(self, pg_dsn: str, mongo_uri: str, mongo_db: str):
        self.pg = psycopg2.connect(pg_dsn)
        self.pg.autocommit = True
        self.mongo = MongoClient(mongo_uri)[mongo_db]

    def set_job_status(self, job_id: str, status: str):
        with self.pg.cursor() as cur:
            cur.execute("UPDATE jobs SET status=%s WHERE job_id=%s", (status, job_id))

    def save_raw_post(self, job_id: str, item: Dict[str, Any]) -> str:
        _id = f"vk_post:{item.get('owner_id')}:{item.get('id')}"
        self.mongo.vk_posts_raw.update_one(
            {"_id": _id},
            {"$set": {"job_id": job_id, "raw": item, "text": item.get("text", ""), "date": item.get("date")}},
            upsert=True
        )
        return _id

    def save_raw_comment(self, job_id: str, owner_id: int, post_id: int, c: Dict[str, Any]) -> str:
        _id = f"vk_comment:{owner_id}:{post_id}:{c.get('id')}"
        self.mongo.vk_comments_raw.update_one(
            {"_id": _id},
            {"$set": {"job_id": job_id, "raw": c, "text": c.get("text", ""), "date": c.get("date")}},
            upsert=True
        )
        return _id

    def upsert_document(
        self,
        job_id: str,
        doc_id: str,
        doc_type: str,
        owner_id: int,
        post_id: int,
        comment_id: Optional[int],
        text: str,
        vk_date_ts: Optional[int],
        mongo_id: str
    ):
        with self.pg.cursor() as cur:
            cur.execute(
                """
                INSERT INTO documents (doc_id, job_id, doc_type, owner_id, post_id, comment_id, vk_date_ts, text, mongo_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (doc_id) DO UPDATE SET text=EXCLUDED.text, mongo_id=EXCLUDED.mongo_id
                """,
                (doc_id, job_id, doc_type, owner_id, post_id, comment_id, vk_date_ts, text or "", mongo_id)
            )
