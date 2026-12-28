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

def configured():
    return bool(settings.LIVEKIT_URL and settings.LIVEKIT_API_KEY and settings.LIVEKIT_API_SECRET)

def _run(action):
    async def go():
        async with api.LiveKitAPI(settings.LIVEKIT_URL, settings.LIVEKIT_API_KEY,
                                  settings.LIVEKIT_API_SECRET) as lk:
            return await action(lk.room)
    return asyncio.run(asyncio.wait_for(go(), 8))

def create(session):
    _run(lambda r: r.create_room(api.CreateRoomRequest(name=room(session),
        max_participants=2, empty_timeout=120)))

def count(session):
    """People in the call, or None if LiveKit could not be asked."""
    try:
        found = _run(lambda r: r.list_participants(api.ListParticipantsRequest(room=room(session))))
        return len(found.participants)
    except api.TwirpError as e:
        return 0 if e.code == "not_found" else None
    except Exception:
        logging.getLogger(__name__).warning("LiveKit unreachable", exc_info=True)
        return None

def close(session):
    """Disconnect both people so audio stops when billing stops."""
    if session.kind != "call" or not configured():
        return
    try:
        _run(lambda r: r.delete_room(api.DeleteRoomRequest(room=room(session))))
    except Exception:
        logging.getLogger(__name__).warning("Could not close %s", room(session), exc_info=True)
