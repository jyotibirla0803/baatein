import asyncio, logging
from datetime import timedelta
from django.conf import settings
from livekit import api

def room(session):
    return f"session-{session.pk}"

def token(session, user, seconds):
    grant = api.VideoGrants(room_join=True, room=room(session), can_publish=True,
        can_subscribe=True, can_publish_sources=["microphone"])
    return (api.AccessToken(settings.LIVEKIT_API_KEY, settings.LIVEKIT_API_SECRET)
        .with_identity(str(user.pk)).with_ttl(timedelta(seconds=seconds)).with_grants(grant).to_jwt())

async def _delete(name):
    async with api.LiveKitAPI(settings.LIVEKIT_URL, settings.LIVEKIT_API_KEY,
                              settings.LIVEKIT_API_SECRET) as lk:
        await lk.room.delete_room(api.DeleteRoomRequest(room=name))

def close(session):
    """Disconnect both people so audio stops when billing stops."""
    if session.kind != "call" or not settings.LIVEKIT_URL:
        return
    try:
        asyncio.run(_delete(room(session)))
    except Exception:
        logging.getLogger(__name__).warning("Could not close %s", room(session), exc_info=True)
