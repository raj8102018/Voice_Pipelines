import asyncio

from livekit import api
from livekit.protocol.sip import CreateSIPOutboundTrunkRequest, SIPOutboundTrunkInfo
from dotenv import load_dotenv
load_dotenv()
async def main():
  lkapi = api.LiveKitAPI(url="wss://pravidhi-6pg4q80c.livekit.cloud")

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