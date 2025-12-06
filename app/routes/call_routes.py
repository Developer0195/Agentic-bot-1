from fastapi import APIRouter
import pandas as pd
from app.services.twilio_service import make_call
from app.database.db import save_call_log

router = APIRouter()

@router.post("/call-from-excel")
def call_from_excel():
    df = pd.read_excel("contacts.xlsx", engine="openpyxl")

    results = []

    for _, row in df.iterrows():
        name = row["Name"]
        phone = row["Phone No"]

        if pd.notna(phone):
            try:
                call = make_call(str(phone), name)
                save_call_log(name, phone, "CALLED")

                results.append({
                    "name": name,
                    "phone": phone,
                    "sid": call.sid
                })
            except Exception as e:
                results.append({
                    "name": name,
                    "phone": phone,
                    "error": str(e)
                })

    return {"status": "completed", "results": results}
