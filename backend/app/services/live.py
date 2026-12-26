"""Live updates with Server-Sent Events (SSE): one connection on which the server can speak.

Every change writes a history row, so "has anything happened?" is one cheap question: is there a
higher history number? The stream only says "something changed". The page then loads its data in
the normal way, with the normal permission checks, so nothing private travels here.

Asking the database works with several API containers, because they all share it.
"""

import asyncio
import time
from collections.abc import AsyncIterator, Callable

from fastapi import Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import HistoryEvent

CHECK_EVERY = 1.5  # seconds
STREAM_LENGTH = 240  # Hosts cut long connections. We end first, and the browser reconnects.


def latest_change(session: Session, ticket_id: int | None = None) -> int:
    query = select(func.max(HistoryEvent.id))
    if ticket_id is not None:
        query = query.where(HistoryEvent.ticket_id == ticket_id)
    return session.scalar(query) or 0


def live_stream(
    request: Request, factory: sessionmaker[Session], read: Callable[[Session], int]
) -> StreamingResponse:
    def read_once() -> int:
        with factory() as session:  # Opened and closed each time, never held while waiting.
            return read(session)

    async def events() -> AsyncIterator[str]:
        # After a break the browser sends the last id it saw, so no change is missed.
        seen = request.headers.get("last-event-id")
        started = time.monotonic()
        while time.monotonic() - started < STREAM_LENGTH:
            # The database code is blocking, so it runs in a thread and others can continue.
            now = str(await run_in_threadpool(read_once))
            if seen is None:
                yield f"id: {now}\nevent: ready\ndata: \n\n"
            elif now != seen:
                yield f"id: {now}\ndata: changed\n\n"
            else:
                yield ": still here\n\n"  # A comment. It keeps the connection open.
            seen = now
            await asyncio.sleep(CHECK_EVERY)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )
