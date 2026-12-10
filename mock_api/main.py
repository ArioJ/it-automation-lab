from fastapi import FastAPI

app = FastAPI()


@app.get("/hires")
async def get_hires():
    return [
        {
            "name": "Anna Schmidt",
            "department": "Marketing",
            "start_date": "2026-12-07",
            "email": "anna.schmidt@contoso.com",
        },
        {
            "name": "Leo Becker",
            "department": "IT",
            "start_date": "2026-12-14",
            "email": "leo.becker@contoso.com",
        },
    ]
