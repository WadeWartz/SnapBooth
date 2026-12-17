"""Transient, bounded photo-download and ZIP-operation coordination."""

import asyncio
import io
import logging
import re
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Awaitable, Callable, Optional

import httpx
from PIL import Image, UnidentifiedImageError

from app.services.cloudinary_service import (
    DownloadedMedia,
    MediaCapacityError,
    MediaFetchError,
    fetch_original_media,
)

logger = logging.getLogger(__name__)

_MIME_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
_FORMAT_MEDIA_TYPES = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
_RANGE_PATTERN = re.compile(r"^bytes=(\d*)-(\d*)$")


@dataclass(frozen=True)
class DownloadLimits:
    max_queued_operations: Optional[int] = None
    max_preparing_operations: Optional[int] = None
    max_ready_archives: Optional[int] = None
    max_active_transfers: Optional[int] = None
    max_media_transfers: Optional[int] = None
    max_source_bytes: Optional[int] = None
    max_archive_bytes: Optional[int] = None
    max_aggregate_bytes: Optional[int] = None
    zip_workers: Optional[int] = None
    connect_timeout_seconds: Optional[float] = None
    read_timeout_seconds: Optional[float] = None
    pool_timeout_seconds: Optional[float] = None
    operation_timeout_seconds: Optional[float] = None
    max_retries: Optional[int] = None
    retry_backoff_seconds: Optional[float] = None
    idle_expiry_seconds: Optional[float] = None
    response_chunk_bytes: Optional[int] = None

    @classmethod
    def from_settings(cls, settings: object) -> "DownloadLimits":
        return cls(
            max_queued_operations=getattr(
                settings, "DOWNLOAD_MAX_QUEUED_OPERATIONS", None
            ),
            max_preparing_operations=getattr(
                settings, "DOWNLOAD_MAX_PREPARING_OPERATIONS", None
            ),
            max_ready_archives=getattr(
                settings, "DOWNLOAD_MAX_READY_ARCHIVES", None
            ),
            max_active_transfers=getattr(
                settings, "DOWNLOAD_MAX_ACTIVE_TRANSFERS", None
            ),
            max_media_transfers=getattr(
                settings, "DOWNLOAD_MAX_MEDIA_TRANSFERS", None
            ),
            max_source_bytes=getattr(settings, "DOWNLOAD_MAX_SOURCE_BYTES", None),
            max_archive_bytes=getattr(
                settings, "DOWNLOAD_MAX_ARCHIVE_BYTES", None
            ),
            max_aggregate_bytes=getattr(
                settings, "DOWNLOAD_MAX_AGGREGATE_BYTES", None
            ),
            zip_workers=getattr(settings, "DOWNLOAD_ZIP_WORKERS", None),
            connect_timeout_seconds=getattr(
                settings, "DOWNLOAD_CONNECT_TIMEOUT_SECONDS", None
            ),
            read_timeout_seconds=getattr(
                settings, "DOWNLOAD_READ_TIMEOUT_SECONDS", None
            ),
            pool_timeout_seconds=getattr(
                settings, "DOWNLOAD_POOL_TIMEOUT_SECONDS", None
            ),
            operation_timeout_seconds=getattr(
                settings, "DOWNLOAD_OPERATION_TIMEOUT_SECONDS", None
            ),
            max_retries=getattr(settings, "DOWNLOAD_MAX_RETRIES", None),
            retry_backoff_seconds=getattr(
                settings, "DOWNLOAD_RETRY_BACKOFF_SECONDS", None
            ),
            idle_expiry_seconds=getattr(
                settings, "DOWNLOAD_IDLE_EXPIRY_SECONDS", None
            ),
            response_chunk_bytes=getattr(
                settings, "DOWNLOAD_RESPONSE_CHUNK_BYTES", None
            ),
        )

    @property
    def configured(self) -> bool:
        positive_values = (
            self.max_queued_operations,
            self.max_preparing_operations,
            self.max_ready_archives,
            self.max_active_transfers,
            self.max_media_transfers,
            self.max_source_bytes,
            self.max_archive_bytes,
            self.max_aggregate_bytes,
            self.zip_workers,
            self.connect_timeout_seconds,
            self.read_timeout_seconds,
            self.pool_timeout_seconds,
            self.operation_timeout_seconds,
            self.idle_expiry_seconds,
            self.response_chunk_bytes,
        )
        return (
            all(value is not None and value > 0 for value in positive_values)
            and self.max_retries is not None
            and self.max_retries >= 0
            and self.retry_backoff_seconds is not None
            and self.retry_backoff_seconds >= 0
        )

    def request_timeout(self) -> httpx.Timeout:
        if not self.configured:
            raise DownloadAdmissionUnavailable()
        return httpx.Timeout(
            connect=self.connect_timeout_seconds,
            read=self.read_timeout_seconds,
            write=self.read_timeout_seconds,
            pool=self.pool_timeout_seconds,
        )


class DownloadAdmissionUnavailable(RuntimeError):
    """The operation cannot be admitted without measured deployment limits."""


class DownloadCapacityExceeded(RuntimeError):
    """An accepted operation crossed a configured resource boundary."""


class DownloadOperationNotFound(LookupError):
    """The transient operation is absent, expired, or not owned by the caller."""


class InvalidByteRange(ValueError):
    """A requested byte range is unsupported or unsatisfiable."""


class InvalidImageSource(ValueError):
    """The retrieved bytes are not a complete supported image."""


class DownloadSourceUnavailable(RuntimeError):
    """A source could not be retrieved after its configured retry policy."""


@dataclass(frozen=True)
class DownloadPhotoSource:
    photo_id: uuid.UUID
    image_url: str


SourceLoader = Callable[
    [uuid.UUID, uuid.UUID],
    Awaitable[Optional[DownloadPhotoSource]],
]


@dataclass
class DownloadOperation:
    operation_id: uuid.UUID
    event_id: uuid.UUID
    owner_host_id: uuid.UUID
    photo_ids: list[uuid.UUID]
    total_photos: int
    created_at: datetime
    last_activity_at: datetime
    state: str = "queued"
    processed_photos: int = 0
    skipped_photos: int = 0
    partial: bool = False
    failure_code: Optional[str] = None
    failure_message: Optional[str] = None
    archive_buffer: Optional[io.BytesIO] = field(default=None, repr=False)
    archive_size: int = 0
    etag: Optional[str] = None
    expires_at: Optional[datetime] = None
    state_transitions: list[dict] = field(default_factory=list)
    task_handle: Optional[asyncio.Task] = field(default=None, repr=False)
    transfer_lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)
    zip_file: Optional[zipfile.ZipFile] = field(default=None, repr=False)
    zip_overhead_reserved: int = field(default=0, repr=False)
    active_transfers: int = field(default=0, repr=False)
    remove_when_idle: bool = field(default=False, repr=False)


def photo_filename(photo_id: uuid.UUID, content_type: str) -> str:
    extension = _MIME_EXTENSIONS.get(content_type)
    if extension is None:
        raise ValueError("unsupported_media_type")
    return f"snapbooth_photo_{photo_id}.{extension}"


def parse_byte_range(
    range_header: Optional[str],
    total_size: int,
    *,
    if_range: Optional[str] = None,
    etag: Optional[str] = None,
) -> Optional[tuple[int, int]]:
    if range_header is None:
        return None
    if if_range is not None and if_range != etag:
        return None
    if total_size <= 0:
        raise InvalidByteRange()

    match = _RANGE_PATTERN.fullmatch(range_header.strip())
    if match is None or "," in range_header:
        raise InvalidByteRange()
    start_text, end_text = match.groups()
    if not start_text and not end_text:
        raise InvalidByteRange()

    if not start_text:
        suffix_length = int(end_text)
        if suffix_length <= 0:
            raise InvalidByteRange()
        start = max(0, total_size - suffix_length)
        end = total_size - 1
    else:
        start = int(start_text)
        end = int(end_text) if end_text else total_size - 1
        if start >= total_size or end < start:
            raise InvalidByteRange()
        end = min(end, total_size - 1)
    return start, end


def _new_zip(buffer: io.BytesIO) -> zipfile.ZipFile:
    return zipfile.ZipFile(
        buffer,
        mode="w",
        compression=zipfile.ZIP_STORED,
        allowZip64=True,
    )


def _verify_and_write(
    zip_file: zipfile.ZipFile,
    buffer: io.BytesIO,
    content: bytes,
    content_type: str,
    name: str,
) -> int:
    try:
        with Image.open(io.BytesIO(content)) as image:
            image_format = image.format
            image.verify()
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        SyntaxError,
        UnidentifiedImageError,
        ValueError,
    ) as exc:
        raise InvalidImageSource() from exc

    if _FORMAT_MEDIA_TYPES.get(image_format or "") != content_type:
        raise InvalidImageSource()
    zip_file.writestr(name, content)
    return buffer.tell()


class DownloadManager:
    """Owns bounded process-local operations and their temporary ZIP buffers."""

    def __init__(
        self,
        limits: DownloadLimits,
        *,
        cloud_name: Optional[str],
        media_client: Optional[httpx.AsyncClient],
    ) -> None:
        self.limits = limits
        self.cloud_name = cloud_name or ""
        self.media_client = media_client
        self.operations: dict[uuid.UUID, DownloadOperation] = {}
        self._lock = asyncio.Lock()
        self._executor: Optional[ThreadPoolExecutor] = None
        self._preparing: Optional[asyncio.Semaphore] = None
        self._media_transfers: Optional[asyncio.Semaphore] = None
        self._active_transfers = 0
        self._archive_bytes = 0
        self._staged_bytes = 0
        self._zip_overhead_reserved = 0
        self._reaper_task: Optional[asyncio.Task] = None
        self._started = False
        self._closed = False

    @property
    def operational(self) -> bool:
        return (
            self._started
            and not self._closed
            and self.limits.configured
            and self.media_client is not None
            and self._executor is not None
        )

    async def start(self) -> None:
        if self._started:
            return
        self._started = True
        if not self.limits.configured or self.media_client is None:
            return
        self._executor = ThreadPoolExecutor(
            max_workers=self.limits.zip_workers,
            thread_name_prefix="snapbooth-zip",
        )
        self._preparing = asyncio.Semaphore(
            self.limits.max_preparing_operations
        )
        self._media_transfers = asyncio.Semaphore(
            self.limits.max_media_transfers
        )
        self._reaper_task = asyncio.create_task(
            self._reap_expired_operations(),
            name="download-operation-reaper",
        )

    async def create_operation(
        self,
        *,
        event_id: uuid.UUID,
        owner_host_id: uuid.UUID,
        photo_ids: list[uuid.UUID],
        source_loader: SourceLoader,
    ) -> DownloadOperation:
        if (
            self._closed
            or not self._started
            or not self.limits.configured
            or self.media_client is None
            or self._executor is None
        ):
            raise DownloadAdmissionUnavailable()

        async with self._lock:
            queued = sum(
                operation.state == "queued"
                for operation in self.operations.values()
            )
            ready = sum(
                operation.state == "ready"
                for operation in self.operations.values()
            )
            if (
                queued >= self.limits.max_queued_operations
                or ready >= self.limits.max_ready_archives
            ):
                raise DownloadAdmissionUnavailable()

            now = datetime.now(timezone.utc)
            operation = DownloadOperation(
                operation_id=uuid.uuid4(),
                event_id=event_id,
                owner_host_id=owner_host_id,
                photo_ids=list(photo_ids),
                total_photos=len(photo_ids),
                created_at=now,
                last_activity_at=now,
                state_transitions=[
                    {
                        "sequence": 1,
                        "state": "queued",
                        "occurred_at": now,
                    }
                ],
            )
            self.operations[operation.operation_id] = operation
            operation.task_handle = asyncio.create_task(
                self._prepare(operation, source_loader),
                name=f"download-operation-{operation.operation_id}",
            )
            return operation

    async def get_operation(
        self,
        operation_id: uuid.UUID,
        *,
        event_id: uuid.UUID,
        owner_host_id: uuid.UUID,
    ) -> DownloadOperation:
        async with self._lock:
            operation = self.operations.get(operation_id)
            if operation is None:
                raise DownloadOperationNotFound()
            if (
                operation.event_id != event_id
                or operation.owner_host_id != owner_host_id
            ):
                raise DownloadOperationNotFound()
            if self._is_expired(operation):
                self._remove_locked(operation)
                raise DownloadOperationNotFound()
            now = datetime.now(timezone.utc)
            operation.last_activity_at = now
            if operation.state in {"ready", "failed"}:
                operation.expires_at = now + timedelta(
                    seconds=self.limits.idle_expiry_seconds
                )
            return operation

    async def get_operation_for_owner(
        self,
        operation_id: uuid.UUID,
        owner_host_id: uuid.UUID,
    ) -> DownloadOperation:
        async with self._lock:
            operation = self.operations.get(operation_id)
            if (
                operation is None
                or operation.owner_host_id != owner_host_id
                or self._is_expired(operation)
            ):
                if operation is not None and self._is_expired(operation):
                    self._remove_locked(operation)
                raise DownloadOperationNotFound()
            return operation

    async def touch_operation(self, operation: DownloadOperation) -> None:
        await self._touch(operation)

    async def fetch_media(self, url: str) -> DownloadedMedia:
        if not self.operational or self._media_transfers is None:
            raise DownloadAdmissionUnavailable()
        async with self._media_transfers:
            return await self._fetch_with_retries(url)

    async def invalidate(self, operation: DownloadOperation) -> None:
        async with self._lock:
            current = self.operations.get(operation.operation_id)
            if current is None:
                return
            self._release_archive_locked(current)
            self._transition_locked(
                current,
                "failed",
                failure_code="eligibility_changed",
                failure_message=(
                    "The Event or one or more photos are no longer eligible."
                ),
            )

    async def reserve_transfer(self, operation: DownloadOperation) -> None:
        async with self._lock:
            if (
                self.operations.get(operation.operation_id) is not operation
                or operation.remove_when_idle
            ):
                raise DownloadOperationNotFound()
            if self._active_transfers >= self.limits.max_active_transfers:
                raise DownloadAdmissionUnavailable()
            self._active_transfers += 1
            operation.active_transfers += 1

    async def release_transfer(self, operation: DownloadOperation) -> None:
        async with self._lock:
            if self._active_transfers > 0:
                self._active_transfers -= 1
            operation.active_transfers = max(
                0,
                operation.active_transfers - 1,
            )
            if operation.remove_when_idle and operation.active_transfers == 0:
                self._remove_locked(operation)

    async def iter_archive(
        self,
        operation: DownloadOperation,
        start: int,
        end: int,
    ):
        completed = False
        try:
            position = start
            while position <= end:
                async with operation.transfer_lock:
                    if operation.archive_buffer is None:
                        raise DownloadOperationNotFound()
                    operation.archive_buffer.seek(position)
                    chunk = operation.archive_buffer.read(
                        min(
                            self.limits.response_chunk_bytes,
                            end - position + 1,
                        )
                    )
                if not chunk:
                    break
                position += len(chunk)
                operation.last_activity_at = datetime.now(timezone.utc)
                yield chunk

            completed = position > end
            if completed and end == operation.archive_size - 1:
                async with self._lock:
                    operation.remove_when_idle = True
                    if operation.active_transfers <= 1:
                        self._remove_locked(operation)
            else:
                await self._touch(operation)
        finally:
            await self.release_transfer(operation)

    async def remove_operation(self, operation_id: uuid.UUID) -> None:
        async with self._lock:
            operation = self.operations.get(operation_id)
            if operation is not None:
                self._remove_locked(operation)

    async def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True

        if self._reaper_task is not None:
            self._reaper_task.cancel()
            try:
                await self._reaper_task
            except asyncio.CancelledError:
                pass

        tasks = [
            operation.task_handle
            for operation in self.operations.values()
            if operation.task_handle is not None
            and not operation.task_handle.done()
        ]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        async with self._lock:
            for operation in list(self.operations.values()):
                self._remove_locked(operation)

        if self._executor is not None:
            await asyncio.to_thread(self._executor.shutdown, wait=True)
            self._executor = None

    async def _prepare(
        self,
        operation: DownloadOperation,
        source_loader: SourceLoader,
    ) -> None:
        if self._preparing is None:
            await self._fail(
                operation,
                "capacity_unavailable",
                "Archive generation capacity is not configured.",
            )
            return

        try:
            async with self._preparing:
                await self._transition(operation, "preparing")
                await asyncio.wait_for(
                    self._build_archive(operation, source_loader),
                    timeout=self.limits.operation_timeout_seconds,
                )
        except asyncio.TimeoutError:
            await self._fail(
                operation,
                "generation_timeout",
                "Archive generation exceeded its configured time limit.",
            )
        except DownloadCapacityExceeded:
            await self._fail(
                operation,
                "capacity_exceeded",
                "Archive generation exceeded configured capacity.",
            )
        except _NoDownloadableContent:
            await self._fail(
                operation,
                "no_content",
                "No eligible source images could be added to the archive.",
            )
        except asyncio.CancelledError:
            await self.remove_operation(operation.operation_id)
            raise
        except Exception:
            logger.exception(
                "Unexpected archive generation failure for operation %s",
                operation.operation_id,
            )
            await self._fail(
                operation,
                "generation_failed",
                "Archive generation failed.",
            )

    async def _build_archive(
        self,
        operation: DownloadOperation,
        source_loader: SourceLoader,
    ) -> None:
        if self._executor is None or self._media_transfers is None:
            raise DownloadCapacityExceeded()

        loop = asyncio.get_running_loop()
        operation.archive_buffer = io.BytesIO()
        operation.zip_file = await loop.run_in_executor(
            self._executor,
            _new_zip,
            operation.archive_buffer,
        )

        included = 0
        for photo_id in operation.photo_ids:
            source = await source_loader(operation.event_id, photo_id)
            if source is None:
                operation.processed_photos += 1
                operation.skipped_photos += 1
                continue

            await self._reserve_staged_source()
            try:
                async with self._media_transfers:
                    media = await self._fetch_with_retries(source.image_url)
                try:
                    await self._write_entry(operation, source, media)
                except InvalidImageSource:
                    operation.processed_photos += 1
                    operation.skipped_photos += 1
                    continue
                operation.processed_photos += 1
                included += 1
            except DownloadSourceUnavailable:
                operation.processed_photos += 1
                operation.skipped_photos += 1
            finally:
                await self._release_staged_source()

        if operation.zip_file is not None and operation.archive_buffer is not None:
            final_size = await loop.run_in_executor(
                self._executor,
                self._close_zip,
                operation.zip_file,
                operation.archive_buffer,
            )
            await self._account_final_archive(operation, final_size)
            operation.zip_file = None

        if included == 0:
            raise _NoDownloadableContent()

        if operation.archive_buffer is None:
            raise DownloadCapacityExceeded()
        operation.archive_buffer.seek(0)
        operation.etag = f'"{uuid.uuid4().hex}"'
        async with self._lock:
            ready_count = sum(
                current.state == "ready"
                for current in self.operations.values()
            )
            if ready_count >= self.limits.max_ready_archives:
                raise DownloadCapacityExceeded()
            self._transition_locked(
                operation,
                "ready",
                partial=operation.skipped_photos > 0,
            )

    async def _fetch_with_retries(self, url: str) -> DownloadedMedia:
        if self.media_client is None or self.cloud_name == "":
            raise DownloadSourceUnavailable()
        last_error: Optional[BaseException] = None
        for attempt in range(self.limits.max_retries + 1):
            try:
                return await fetch_original_media(
                    self.media_client,
                    url,
                    cloud_name=self.cloud_name,
                    max_bytes=self.limits.max_source_bytes,
                    timeout=self.limits.request_timeout(),
                )
            except MediaCapacityError as exc:
                raise DownloadCapacityExceeded() from exc
            except MediaFetchError as exc:
                last_error = exc
                retryable = exc.retryable
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = exc
                retryable = True

            if not retryable or attempt >= self.limits.max_retries:
                break
            if self.limits.retry_backoff_seconds:
                await asyncio.sleep(self.limits.retry_backoff_seconds)
        raise DownloadSourceUnavailable() from last_error

    async def _write_entry(
        self,
        operation: DownloadOperation,
        source: DownloadPhotoSource,
        media: DownloadedMedia,
    ) -> None:
        if (
            operation.archive_buffer is None
            or operation.zip_file is None
            or self._executor is None
        ):
            raise DownloadCapacityExceeded()
        name = photo_filename(source.photo_id, media.content_type)
        projected = operation.archive_size + len(media.content) + 512
        if projected + operation.zip_overhead_reserved > self.limits.max_archive_bytes:
            raise DownloadCapacityExceeded()

        async with self._lock:
            if (
                self._archive_bytes
                + self._staged_bytes
                + self._zip_overhead_reserved
                + len(media.content)
                + 512
                > self.limits.max_aggregate_bytes
            ):
                raise DownloadCapacityExceeded()

        loop = asyncio.get_running_loop()
        new_size = await loop.run_in_executor(
            self._executor,
            _verify_and_write,
            operation.zip_file,
            operation.archive_buffer,
            media.content,
            media.content_type,
            name,
        )
        delta = new_size - operation.archive_size
        async with self._lock:
            self._archive_bytes += delta
            operation.archive_size = new_size
            operation.zip_overhead_reserved += 512
            self._zip_overhead_reserved += 512

    async def _account_final_archive(
        self,
        operation: DownloadOperation,
        final_size: int,
    ) -> None:
        delta = final_size - operation.archive_size
        async with self._lock:
            self._archive_bytes += delta
            self._zip_overhead_reserved -= operation.zip_overhead_reserved
            operation.zip_overhead_reserved = 0
            operation.archive_size = final_size
            if (
                final_size > self.limits.max_archive_bytes
                or self._archive_bytes + self._staged_bytes
                > self.limits.max_aggregate_bytes
            ):
                raise DownloadCapacityExceeded()

    async def _reserve_staged_source(self) -> None:
        async with self._lock:
            if (
                self._archive_bytes
                + self._staged_bytes
                + self._zip_overhead_reserved
                + self.limits.max_source_bytes
                > self.limits.max_aggregate_bytes
            ):
                raise DownloadCapacityExceeded()
            self._staged_bytes += self.limits.max_source_bytes

    async def _release_staged_source(self) -> None:
        async with self._lock:
            self._staged_bytes = max(
                0,
                self._staged_bytes - self.limits.max_source_bytes,
            )

    async def _transition(self, operation: DownloadOperation, state: str) -> None:
        async with self._lock:
            self._transition_locked(operation, state)

    def _transition_locked(
        self,
        operation: DownloadOperation,
        state: str,
        *,
        partial: Optional[bool] = None,
        failure_code: Optional[str] = None,
        failure_message: Optional[str] = None,
    ) -> None:
        if operation.state == state:
            return
        now = datetime.now(timezone.utc)
        operation.state = state
        operation.last_activity_at = now
        if partial is not None:
            operation.partial = partial
        if state == "failed":
            operation.failure_code = failure_code
            operation.failure_message = failure_message
            operation.expires_at = now + timedelta(
                seconds=self.limits.idle_expiry_seconds
            )
        elif state == "ready":
            operation.expires_at = now + timedelta(
                seconds=self.limits.idle_expiry_seconds
            )
        operation.state_transitions.append(
            {
                "sequence": len(operation.state_transitions) + 1,
                "state": state,
                "occurred_at": now,
            }
        )

    async def _fail(
        self,
        operation: DownloadOperation,
        code: str,
        message: str,
    ) -> None:
        if operation.zip_file is not None and operation.archive_buffer is not None:
            if self._executor is not None:
                try:
                    final_size = await asyncio.get_running_loop().run_in_executor(
                        self._executor,
                        self._close_zip,
                        operation.zip_file,
                        operation.archive_buffer,
                    )
                    async with self._lock:
                        self._archive_bytes += final_size - operation.archive_size
                        self._zip_overhead_reserved -= (
                            operation.zip_overhead_reserved
                        )
                        operation.archive_size = final_size
                        operation.zip_overhead_reserved = 0
                        operation.zip_file = None
                except Exception:
                    logger.exception(
                        "Could not finalize failed ZIP operation %s",
                        operation.operation_id,
                    )
        async with self._lock:
            if operation.operation_id not in self.operations:
                return
            self._release_archive_locked(operation)
            self._transition_locked(
                operation,
                "failed",
                failure_code=code,
                failure_message=message,
            )

    async def _touch(self, operation: DownloadOperation) -> None:
        async with self._lock:
            if operation.operation_id not in self.operations:
                return
            now = datetime.now(timezone.utc)
            operation.last_activity_at = now
            if operation.state in {"ready", "failed"}:
                operation.expires_at = now + timedelta(
                    seconds=self.limits.idle_expiry_seconds
                )

    async def _reap_expired_operations(self) -> None:
        while True:
            await asyncio.sleep(self.limits.idle_expiry_seconds)
            async with self._lock:
                for operation in list(self.operations.values()):
                    if self._is_expired(operation):
                        self._remove_locked(operation)

    @staticmethod
    def _is_expired(operation: DownloadOperation) -> bool:
        return (
            operation.expires_at is not None
            and operation.expires_at <= datetime.now(timezone.utc)
        )

    def _remove_locked(self, operation: DownloadOperation) -> None:
        self._release_archive_locked(operation)
        self.operations.pop(operation.operation_id, None)

    def _release_archive_locked(self, operation: DownloadOperation) -> None:
        if operation.archive_size:
            self._archive_bytes = max(
                0,
                self._archive_bytes - operation.archive_size,
            )
        if operation.zip_overhead_reserved:
            self._zip_overhead_reserved = max(
                0,
                self._zip_overhead_reserved - operation.zip_overhead_reserved,
            )
        operation.archive_size = 0
        operation.zip_overhead_reserved = 0
        operation.archive_buffer = None
        operation.zip_file = None

    @staticmethod
    def _close_zip(
        zip_file: zipfile.ZipFile,
        buffer: io.BytesIO,
    ) -> int:
        zip_file.close()
        return buffer.tell()


class _NoDownloadableContent(RuntimeError):
    pass
