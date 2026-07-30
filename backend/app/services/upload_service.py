"""
File upload handling for evidence (screenshots, attachments) and RE
artifacts (binaries/firmware collected from lab targets).

Security notes:
  - Filenames from the client are never used as-is for the on-disk path;
    we generate a UUID-based filename and keep the original name only as
    metadata, which avoids path traversal via a crafted filename.
  - Upload size is capped by `settings.MAX_UPLOAD_SIZE_MB`, checked while
    streaming rather than after fully buffering an arbitrarily large body.
  - SHA-256 is computed server-side and returned to the caller so RE
    artifact intake can verify the client-supplied hash matches.
"""
import hashlib
import os
import uuid

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

settings = get_settings()

CHUNK_SIZE = 1024 * 1024  # 1 MB


async def save_upload(upload: UploadFile, subdir: str) -> tuple[str, str, int]:
    """
    Streams an UploadFile to disk under EVIDENCE_STORAGE_DIR/<subdir>/,
    enforcing the configured size limit. Returns (storage_path, sha256_hex, size_bytes).
    """
    target_dir = os.path.join(settings.EVIDENCE_STORAGE_DIR, subdir)
    os.makedirs(target_dir, exist_ok=True)

    safe_name = f"{uuid.uuid4()}_{os.path.basename(upload.filename or 'upload.bin')}"
    target_path = os.path.join(target_dir, safe_name)

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    hasher = hashlib.sha256()
    total_bytes = 0

    try:
        with open(target_path, "wb") as out_file:
            while True:
                chunk = await upload.read(CHUNK_SIZE)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    out_file.close()
                    os.remove(target_path)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"Upload exceeds the {settings.MAX_UPLOAD_SIZE_MB}MB limit.",
                    )
                hasher.update(chunk)
                out_file.write(chunk)
    finally:
        await upload.close()

    return target_path, hasher.hexdigest(), total_bytes
