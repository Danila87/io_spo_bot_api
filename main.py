from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

# from routers.methodical_book.router import methodical_book_router
# from routers.auth.router import auth_router
# from routers.statistic.router import statistic_router
# from routers.song_event. router import song_event_router
from prometheus_fastapi_instrumentator import Instrumentator
from starlette import status

from common_lib.api_clients.grafana_client import grafana_client

# from routers.service.router import router_service
from routers.piggy_bank.router import piggy_bank_router
from routers.song.router import song_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("App started")
    yield
    print("App ended")
    await grafana_client.close_session()


app = FastAPI(lifespan=lifespan)

# Полностью переписан под репозиторий и проверен на работоспособность
app.include_router(
    router=song_router,
    # dependencies=[Depends(verify_user)]
)

# app.include_router(
#     router=song_event_router,
# )
#
app.include_router(
    router=piggy_bank_router,
    #dependencies=[Depends(verify_user)]
)
#
# app.include_router(
#     router=methodical_book_router,
#     #dependencies=[Depends(verify_user)]
# )
#
# app.include_router(
#     router=statistic_router
# )
#
# app.include_router(
#     router=router_service,
#     #dependencies=[Depends(verify_user)]
# )
#
# app.include_router(
#     router=auth_router
# )

Instrumentator().instrument(app).expose(app)


@app.get("/")
def main():
    return "Success"


@app.get(
    "/health-check",
    status_code=status.HTTP_200_OK,
)
def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
