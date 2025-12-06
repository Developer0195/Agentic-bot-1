from twilio.rest import Client
import pandas as pd
import os
from dotenv import load_dotenv

# Load variables from .env
load_dotenv()

# Read env variables
account_sid = os.getenv("account_sid")
auth_token = os.getenv("auth_token")

# -------- READ EXCEL --------
df = pd.read_excel("contacts.xlsx", engine="openpyxl")
print(df)

client = Client(account_sid, auth_token)

from_number = "+17624753621"   # Your Twilio number

# -------- LOOP THROUGH EXCEL AND CALL --------
for index, row in df.iterrows():
    name = row["Name"]
    phone = row["Phone No"]

    if pd.notna(phone):
        print(f"Calling {name} at {phone}")

        call = client.calls.create(
            to=f"+{str(phone)}",
            from_=from_number,
            twiml=f"<Response><Say>Hello {name}, this is a free trial automated call from Python. Good boy</Say></Response>"
        )

        print("Call started. SID:", call.sid)
