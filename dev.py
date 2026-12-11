"""รันเว็บในเครื่อง: python dev.py แล้วเปิด http://localhost:8000
ต้องตั้ง REKA_LOGIN_EMAIL, REKA_LOGIN_PASSWORD_HASH, REKA_SESSION_SECRET ก่อน"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'api'))
from fastapi.staticfiles import StaticFiles   # noqa: E402
import index                                   # noqa: E402
import uvicorn                                 # noqa: E402

index.app.mount('/', StaticFiles(directory='public', html=True), name='public')
if __name__ == '__main__':
    uvicorn.run(index.app, port=8000)
