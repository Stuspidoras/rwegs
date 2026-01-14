import os
import csv
import asyncio
import aiohttp

from collector.vk_client import VKClient
from collector.storage import Storage

MAX_GROUPS_DEFAULT = 1000
MAX_POSTS_PER_GROUP_DEFAULT = 20
MAX_COMMENTS_PER_POST_DEFAULT = 50

def load_group_ids(csv_path: str, limit: int) -> list[int]:
    group_ids: list[int] = []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if "group_id" not in (reader.fieldnames or []):
            raise RuntimeError(f"CSV must have header 'group_id'. Got: {reader.fieldnames}")
        for row in reader:
            if limit and len(group_ids) >= limit:
                break
            v = (row.get("group_id") or "").strip()
            if not v:
                continue
            if not v.isdigit():
                raise RuntimeError(f"Non-numeric group_id in CSV: '{v}'")
            group_ids.append(int(v))
    if not group_ids:
        raise RuntimeError("No group_id loaded from catalog CSV")
    return group_ids

async def run():
    job_id = os.environ["JOB_ID"]
    query = os.environ["QUERY"]

    catalog_path = os.environ.get("CATALOG_PATH", "catalog/groups.csv")
    groups_limit = int(os.environ.get("GROUPS_LIMIT", str(MAX_GROUPS_DEFAULT)))

    max_posts_per_group = int(os.environ.get("MAX_POSTS_PER_GROUP", str(MAX_POSTS_PER_GROUP_DEFAULT)))
    max_comments_per_post = int(os.environ.get("MAX_COMMENTS_PER_POST", str(MAX_COMMENTS_PER_POST_DEFAULT)))

    st = Storage(os.environ["PG_DSN"], os.environ["MONGO_URI"], os.environ.get("MONGO_DB", "vk"))
    st.set_job_status(job_id, "COLLECTING")

    vk = VKClient(
        service_token=os.environ["VK_SERVICE_TOKEN"],
        api_version=os.environ.get("VK_API_VERSION", "5.199"),
        concurrency=int(os.environ.get("VK_CONCURRENCY", "2")),
        min_delay_s=float(os.environ.get("VK_MIN_DELAY_S", "0.40"))
    )

    group_ids = load_group_ids(catalog_path, groups_limit)

    async with aiohttp.ClientSession() as session:
        for gid in group_ids:
            owner_id = -gid  # wall owner_id for groups

            fetched_posts = 0
            offset = 0
            while fetched_posts < max_posts_per_group:
                wr = await vk.wall_search(session, owner_id=owner_id, query=query, count=100, offset=offset)
                posts = wr.get("items") or []
                if not posts:
                    break

                for item in posts:
                    if fetched_posts >= max_posts_per_group:
                        break

                    post_owner_id = int(item["owner_id"])
                    post_id = int(item["id"])
                    text = item.get("text", "") or ""

                    mongo_id = st.save_raw_post(job_id, item)
                    st.upsert_document(job_id, mongo_id, "post", post_owner_id, post_id, None, text, item.get("date"), mongo_id)

                    fetched_comments = 0
                    coffset = 0
                    while fetched_comments < max_comments_per_post:
                        cr = await vk.get_comments(session, post_owner_id, post_id, count=100, offset=coffset)
                        comments = cr.get("items") or []
                        if not comments:
                            break

                        for c in comments:
                            ctext = c.get("text", "") or ""
                            cmongo = st.save_raw_comment(job_id, post_owner_id, post_id, c)
                            st.upsert_document(job_id, cmongo, "comment", post_owner_id, post_id, int(c.get("id")), ctext, c.get("date"), cmongo)

                        fetched_comments += len(comments)
                        coffset += len(comments)
                        if len(comments) < 100:
                            break

                    fetched_posts += 1

                offset += len(posts)
                if len(posts) < 100:
                    break

    st.set_job_status(job_id, "COLLECTED")

def main():
    asyncio.run(run())

if __name__ == "__main__":
    main()
