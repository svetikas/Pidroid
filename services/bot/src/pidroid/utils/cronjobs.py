import asyncio
import logging
from contextlib import suppress

import aiocron

from pidroid.client import Pidroid

logger = logging.getLogger("pidroid.utils.cronjobs")

async def start_cronjob(client: Pidroid, cronjob: aiocron.Cron, cron_name: str = "Generic") -> None:
    """Create and start a new cronjob task with the specified parameters."""
    await client.wait_until_ready()

    try:
        logger.info("'%s' cron job task started", cron_name)
        while True:
            await cronjob.next(client) # pyright: ignore[reportUnknownMemberType]
    except asyncio.CancelledError:
        with suppress(Exception):
            cronjob.stop()
            logger.info("'%s' cron job task stopped", cron_name)
