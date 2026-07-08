import time
import uuid
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

EMAIL = "24f1001164@ds.study.iitm.ac.in"

RATE_LIMIT = 12
WINDOW = 10

app = FastAPI()

# Allow ONLY the assigned origin and the exam page origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://app-7m322a.example.com",
        # Add the exam page origin here if required by the assignment platform
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# client_id -> timestamps
buckets = defaultdict(deque)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID")

    if not request_id:
        request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    response = await call_next(request)

    response.headers["X-Request-ID"] = request_id

    return response


@app.middleware("http")
async def rate_limit(request: Request, call_next):

    client = request.headers.get("X-Client-Id", "default")

    now = time.time()

    bucket = buckets[client]

    while bucket and bucket[0] <= now - WINDOW:
        bucket.popleft()

    if len(bucket) >= RATE_LIMIT:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
        )

    bucket.append(now)

    return await call_next(request)


@app.get("/ping")
async def ping(request: Request):

    return {
        "email": EMAIL,
        "request_id": request.state.request_id,
    }
