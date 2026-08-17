"""Object storage for case evidence: local dir default; S3 when configured."""
from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from db import db

LOCAL_ROOT = Path(__file__).parent / "storage"
LOCAL_ROOT.mkdir(exist_ok=True)


def storage_mode() -> str:
    return "live" if os.environ.get("S3_BUCKET") else "certified-sandbox"


async def put_bytes(data: bytes, *, filename: str, content_type: str = "application/octet-stream",
                    case_id: str | None = None, actor_email: str | None = None) -> dict:
    file_id = str(uuid.uuid4())
    digest = hashlib.sha256(data).hexdigest()
    ts = datetime.now(timezone.utc).isoformat()
    key = f"{case_id or 'misc'}/{file_id}_{filename}"
    uri = None
    if storage_mode() == "live":
        uri = await _s3_put(key, data, content_type)
    else:
        path = LOCAL_ROOT / key.replace("/", "_")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        uri = f"file://{path}"

    meta = {
        "id": file_id,
        "filename": filename,
        "content_type": content_type,
        "sha256": digest,
        "bytes": len(data),
        "uri": uri,
        "mode": storage_mode(),
        "case_id": case_id,
        "uploaded_by": actor_email,
        "ts": ts,
        "custody": [{"ts": ts, "action": "created", "by": actor_email}],
    }
    await db.attachments.insert_one(meta)
    return {k: v for k, v in meta.items() if k != "_id"}


async def append_custody(file_id: str, action: str, by: str | None) -> dict:
    ts = datetime.now(timezone.utc).isoformat()
    await db.attachments.update_one(
        {"id": file_id},
        {"$push": {"custody": {"ts": ts, "action": action, "by": by}}},
    )
    return await db.attachments.find_one({"id": file_id}, {"_id": 0})


async def _s3_put(key: str, data: bytes, content_type: str) -> str:
    bucket = os.environ["S3_BUCKET"]
    endpoint = os.environ.get("S3_ENDPOINT")
    try:
        import boto3
        kwargs = {}
        if endpoint:
            kwargs["endpoint_url"] = endpoint
        client = boto3.client(
            "s3",
            aws_access_key_id=os.environ.get("S3_ACCESS_KEY"),
            aws_secret_access_key=os.environ.get("S3_SECRET_KEY"),
            region_name=os.environ.get("S3_REGION", "ap-south-1"),
            **kwargs,
        )
        client.put_object(Bucket=bucket, Key=key, Body=data, ContentType=content_type)
        return f"s3://{bucket}/{key}"
    except Exception as e:
        # fall back to local
        path = LOCAL_ROOT / key.replace("/", "_")
        path.write_bytes(data)
        return f"file://{path}?s3_error={e}"
