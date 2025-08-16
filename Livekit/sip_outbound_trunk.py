import asyncio
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from shared.config import config

from livekit import api
from livekit.protocol.sip import CreateSIPOutboundTrunkRequest, SIPOutboundTrunkInfo
async def main():
  lkapi = api.LiveKitAPI(
    config.LIVEKIT_URL,
    config.LIVEKIT_API_KEY,
    config.LIVEKIT_API_SECRET
  )

  trunk = SIPOutboundTrunkInfo(
    name = "Trunk_1",
    address = "pravidhiai-voice.pstn.twilio.com",
    numbers = ['*'],
    auth_username = "rajendra",
    auth_password = "UAcZQndcFsE8Y2W"
  )

  request = CreateSIPOutboundTrunkRequest(
    trunk = trunk
  )

  trunk = await lkapi.sip.create_sip_outbound_trunk(request)

  print(f"Successfully created {trunk}")

  await lkapi.aclose()

asyncio.run(main())