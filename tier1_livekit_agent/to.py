# Download the helper library from https://www.twilio.com/docs/python/install
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from shared.config import config
from twilio.rest import Client

# Find your Account SID and Auth Token at twilio.com/console
# and set the environment variables. See http://twil.io/secure
account_sid = config.TWILIO_ACCOUNT_SID
auth_token = config.TWILIO_AUTH_TOKEN
client = Client(account_sid, auth_token)

call = client.calls.create(
    url="http://demo.twilio.com/docs/voice.xml",
    to="+917848089207",
    from_="+12565403513",
)

print(call.sid)