"""Actual observed virtual-account returns, separated from historical risk scenarios."""

from sqlalchemy import select

from app.models.simulation import EquitySnapshot
from app.models.wallets import Wallet, WalletLedger
from app.services.simulation_service import created_at


async def performance(db, user):
    rows = (
        await db.scalars(
            select(EquitySnapshot)
            .where(EquitySnapshot.user_id == user.id)
            .order_by(EquitySnapshot.created_at.desc(), EquitySnapshot.id.desc())
            .limit(1000)
        )
    ).all()
    rows.reverse()
    epoch = max((index for index, row in enumerate(rows) if row.data.get("reset_epoch")), default=0)
    rows = rows[epoch:]
    if len(rows) < 2:
        return {
            "status": "INSUFFICIENT_OBSERVATIONS",
            "notice": "Save at least two equity observations. No historical returns are reconstructed.",
            "metrics": None,
            "observations": [],
        }
    wallet = await db.scalar(select(Wallet).where(Wallet.user_id == user.id))
    flows = (
        await db.scalars(
            select(WalletLedger).where(
                WalletLedger.wallet_id == wallet.id,
                WalletLedger.transaction_type.not_in(["VIRTUAL_BUY", "VIRTUAL_SELL"]),
                WalletLedger.created_at > rows[0].created_at,
                WalletLedger.created_at <= rows[-1].created_at,
            )
        )
    ).all()
    flow_by_id = {row.id: row.amount_paise for row in flows}
    represented = {
        row.data.get("flow_ledger_id") for row in rows[1:] if row.data.get("flow_ledger_id")
    }
    complete = represented == set(flow_by_id)
    net_flow = sum(flow_by_id.values())
    pnl = rows[-1].data["equity_paise"] - rows[0].data["equity_paise"] - net_flow
    growth = 1.0
    observations = []
    for previous, row in zip(rows, rows[1:]):
        start = previous.data["equity_paise"]
        flow = flow_by_id.get(row.data.get("flow_ledger_id"), 0)
        if start <= 0 or row.data["equity_paise"] - flow < 0:
            complete = False
        elif complete:
            growth *= (row.data["equity_paise"] - flow) / start
        observations.append(
            {
                "timestamp": created_at(row).isoformat(),
                "equity_paise": row.data["equity_paise"],
                "external_flow_paise": flow,
            }
        )
    statuses = sorted(
        {position["data_status"] for row in rows for position in row.data["positions"]}
    )
    return {
        "status": "OBSERVED_ACCOUNT_PERFORMANCE",
        "source_statuses": statuses or ["CASH_ONLY"],
        "metrics": {
            "start_equity_paise": rows[0].data["equity_paise"],
            "end_equity_paise": rows[-1].data["equity_paise"],
            "net_external_flow_paise": net_flow,
            "observed_pnl_paise": pnl,
            "time_weighted_return_percent": (growth - 1) * 100 if complete else None,
        },
        "observations": observations,
        "start": created_at(rows[0]).isoformat(),
        "end": created_at(rows[-1]).isoformat(),
        "notice": "Latest 1000 saved observations in the current virtual-account epoch, including trading costs. Exact flow-adjusted paise P&L. Time-weighted return requires valuations at every external cash flow; missing boundaries leave it unavailable. Intervals are observations, not a reconstructed daily series. Fixture valuations retain their source labels.",
    }
