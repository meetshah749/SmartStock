from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.schemas.documents import (
    ReportInput,
    ReportQuestion,
    ResearchPreferences,
    ShareholdingImport,
    StrategyDocument,
)
from app.services import document_service as service
from app.services.export_service import export_response

router = APIRouter(prefix="/documents", tags=["Saved research and strategies"])


@router.get("/news")
async def news_feed(
    ticker: str | None = None,
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.news_feed(db, user, ticker)


@router.get("/preferences")
async def preferences(
    user=Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await service.preferences(db, user)


@router.put("/preferences")
async def update_preferences(
    payload: ResearchPreferences,
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.preferences(db, user, payload)


@router.post("/shareholding", status_code=201)
async def import_shareholding(
    payload: ShareholdingImport,
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.import_shareholding(db, user, payload)


@router.post("/strategies", status_code=201)
async def create_strategy(
    payload: StrategyDocument,
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.save_strategy(db, user, payload)


@router.put("/strategies/{document_id}")
async def update_strategy(
    document_id: str,
    payload: StrategyDocument,
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.save_strategy(db, user, payload, document_id)


@router.get("/strategies")
async def strategies(
    user=Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await service.listing(db, user, "strategy")


@router.get("/reports")
async def reports(user=Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)):
    return await service.listing(db, user, "report")


@router.post("/reports", status_code=201)
async def create_report(
    payload: ReportInput,
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.create_report(db, user, payload)


@router.post("/reports/{document_id}/explain")
async def explain(
    document_id: str,
    payload: ReportQuestion,
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    row = await service.owned(db, user, "report", document_id)
    answer = service.explain_report(row, payload.question)
    from app.integrations.research_ai import select_facts
    from app.services.export_service import flat_rows

    facts = dict(flat_rows(row.data["data"]))
    selection = await select_facts(payload.question, facts)
    answer["ai_status"] = selection["status"]
    if selection["selected"]:
        answer["mode"] = "model_selected_owned_source_fields"
        answer["reply"] = "\n".join(f"{key}: {facts[key]}" for key in selection["selected"])
        answer["source_fields"] = selection["selected"]
    return answer


@router.get("/{kind}/{document_id}/export")
async def export(
    kind: Literal["strategy", "report"],
    document_id: str,
    format: Literal["json", "csv", "pdf"] = "json",
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    row = await service.owned(db, user, kind, document_id)
    return await run_in_threadpool(
        export_response, service.serialize(row), format, f"smartstock-{kind}-{row.id}"
    )


@router.get("/{kind}/{document_id}")
async def detail(
    kind: Literal["strategy", "report"],
    document_id: str,
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return service.serialize(await service.owned(db, user, kind, document_id))


@router.delete("/{kind}/{document_id}", status_code=204)
async def delete(
    kind: Literal["strategy", "report"],
    document_id: str,
    user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    await service.remove(db, user, kind, document_id)
    return Response(status_code=204)
