import os
from dotenv import load_dotenv

load_dotenv()

ACCOUNT_SID = os.getenv("account_sid")
AUTH_TOKEN = os.getenv("auth_token")
FROM_NUMBER = "+17624753621"
