from twilio.rest import Client
from app.config import ACCOUNT_SID, AUTH_TOKEN, FROM_NUMBER

client = Client(ACCOUNT_SID, AUTH_TOKEN)

def make_call(phone: str, name: str):
    return client.calls.create(
        to=f"+{phone}",
        from_=FROM_NUMBER,
        twiml=f"<Response><Say>Hello {name}, this is your AI calling agent.</Say></Response>"
    )
