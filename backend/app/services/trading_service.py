"""Orders application workflows; HTTP dependency wiring lives in api/v1."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.simulation import ExecutionSnapshot, HoldingIdentity
from app.models.trading import Holding, Order, OrderIntent, Portfolio, VirtualTrade
from app.models.users import User
from app.models.wallets import Wallet, WalletLedger
from app.schemas.trading import OrderCreate, OrderOut
from app.services import trading_policy as policy
from app.services.market_data_service import get_market_provider

market_provider = get_market_provider()


def execution_price_paise(quote: dict) -> int:
    if quote.get("currency", "INR") != "INR":
        raise HTTPException(
            status_code=400, detail="Only INR stocks can be traded with the INR virtual wallet"
        )
    try:
        price = Decimal(str(quote["price"]))
        if not price.is_finite() or price <= 0:
            raise ValueError("Invalid price")
        paise = int((price * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        if paise <= 0:
            raise ValueError("Invalid price")
        return paise
    except (KeyError, InvalidOperation, ValueError, OverflowError):
        raise HTTPException(status_code=503, detail="A valid execution quote is unavailable")


async def lock_wallet(db: AsyncSession, user_id: str, *, missing_status: int = 400) -> Wallet:
    # An UPDATE acquires a write lock on SQLite and a row lock on PostgreSQL.
    # Always acquire this before reading holdings to serialize each user's orders.
    result = await db.execute(
        update(Wallet)
        .where(Wallet.user_id == user_id)
        .values(balance_paise=Wallet.balance_paise)
        .returning(Wallet)
        .execution_options(populate_existing=True)
    )
    wallet = result.scalar_one_or_none()
    if wallet is None:
        raise HTTPException(status_code=missing_status, detail="User wallet not found")
    return wallet


async def buy_virtual_shares(
    order_in: OrderCreate,
    current_user: User,
    db: AsyncSession,
    *,
    commit=True,
    quote_override=None,
    schedule_override=None,
) -> Any:
    quote = quote_override or await market_provider.get_stock_quote(order_in.symbol)
    if not quote:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Stock '{order_in.symbol}' not available for trading",
        )

    policy.validate_execution_quote(quote, order_in.symbol)
    quote = dict(quote, symbol=policy.trading_symbol(quote))
    exec_price_paise = execution_price_paise(quote)
    total_amount_paise = exec_price_paise * order_in.quantity

    # 2. Lock & fetch user's wallet
    wallet = await lock_wallet(db, current_user.id)
    schedule = schedule_override or await policy.fee_schedule(db, current_user.id)
    fee = policy.fee_paise(total_amount_paise, schedule)
    debit = total_amount_paise + fee
    available = wallet.balance_paise - await policy.reserved_cash(db, current_user.id)

    if available < debit:
        avail_rupees = available / 100.0
        req_rupees = debit / 100.0
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient virtual wallet balance. Required: ₹{req_rupees:.2f}, Available: ₹{avail_rupees:.2f}",
        )

    # 3. Deduct wallet balance & create ledger entry
    balance_before = wallet.balance_paise
    wallet.balance_paise -= debit
    balance_after = wallet.balance_paise

    ledger_entry = WalletLedger(
        wallet_id=wallet.id,
        amount_paise=-debit,
        balance_before_paise=balance_before,
        balance_after_paise=balance_after,
        transaction_type="VIRTUAL_BUY",
        reference_id=f"BUY_{quote['symbol']}_{order_in.quantity}QTY",
    )
    db.add(ledger_entry)

    # 4. Get or create Portfolio
    port_stmt = select(Portfolio).where(Portfolio.user_id == current_user.id)
    port_res = await db.execute(port_stmt)
    portfolio = port_res.scalar_one_or_none()
    if not portfolio:
        portfolio = Portfolio(user_id=current_user.id)
        db.add(portfolio)
        await db.flush()

    portfolio.total_invested_paise += debit

    # 5. Update or create Holding position
    hold_stmt = select(Holding).where(
        Holding.portfolio_id == portfolio.id,
        Holding.symbol == quote["symbol"],
    )
    hold_res = await db.execute(hold_stmt)
    holding = hold_res.scalar_one_or_none()
    new_holding = holding is None
    if (
        holding
        and await db.scalar(
            select(HoldingIdentity.id).where(HoldingIdentity.holding_id == holding.id)
        )
        is None
    ):
        raise HTTPException(
            409, "Confirm this legacy holding's exchange identity in Portfolio before trading"
        )

    if holding:
        new_qty = holding.quantity + order_in.quantity
        new_total_invested = holding.total_invested_paise + debit
        holding.quantity = new_qty
        holding.total_invested_paise = new_total_invested
        holding.avg_buy_price_paise = (2 * new_total_invested + new_qty) // (2 * new_qty)
    else:
        holding = Holding(
            portfolio_id=portfolio.id,
            symbol=quote["symbol"],
            company_name=quote["company_name"],
            quantity=order_in.quantity,
            avg_buy_price_paise=(2 * debit + order_in.quantity) // (2 * order_in.quantity),
            total_invested_paise=debit,
        )
        db.add(holding)

    # 6. Record Order & Virtual Trade
    order = Order(
        user_id=current_user.id,
        symbol=quote["symbol"],
        company_name=quote["company_name"],
        order_type="BUY",
        quantity=order_in.quantity,
        execution_price_paise=exec_price_paise,
        total_amount_paise=total_amount_paise,
        status="FILLED",
        is_virtual=True,
    )
    db.add(order)
    await db.flush()

    trade = VirtualTrade(
        order_id=order.id,
        user_id=current_user.id,
        symbol=quote["symbol"],
        quantity=order_in.quantity,
        price_paise=exec_price_paise,
        realized_pnl_paise=0,
    )
    db.add(trade)
    snapshot = await policy.execution_snapshot(db, order, quote, schedule, fee, -debit)
    if new_holding and snapshot.instrument_id:
        db.add(
            HoldingIdentity(
                holding_id=holding.id,
                portfolio_id=portfolio.id,
                instrument_id=snapshot.instrument_id,
            )
        )

    if commit:
        await db.commit()
        await db.refresh(order)
    else:
        await db.flush()

    return serialize_order(order, snapshot)


async def sell_virtual_shares(
    order_in: OrderCreate,
    current_user: User,
    db: AsyncSession,
    *,
    commit=True,
    quote_override=None,
    schedule_override=None,
) -> Any:
    quote = quote_override or await market_provider.get_stock_quote(order_in.symbol)
    if not quote:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Stock '{order_in.symbol}' not found"
        )

    policy.validate_execution_quote(quote, order_in.symbol)
    quote = dict(quote, symbol=policy.trading_symbol(quote))
    exec_price_paise = execution_price_paise(quote)
    total_proceeds_paise = exec_price_paise * order_in.quantity
    wallet = await lock_wallet(db, current_user.id)
    schedule = schedule_override or await policy.fee_schedule(db, current_user.id)
    fee = policy.fee_paise(total_proceeds_paise, schedule)
    proceeds = total_proceeds_paise - fee
    if proceeds < 0:
        raise HTTPException(400, "Simulation charges exceed the sale proceeds")

    # 2. Fetch User Portfolio & Holding
    port_stmt = select(Portfolio).where(Portfolio.user_id == current_user.id)
    port_res = await db.execute(port_stmt)
    portfolio = port_res.scalar_one_or_none()

    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You do not own any shares of this stock",
        )

    hold_stmt = select(Holding).where(
        Holding.portfolio_id == portfolio.id,
        Holding.symbol == quote["symbol"],
    )
    hold_res = await db.execute(hold_stmt)
    holding = hold_res.scalar_one_or_none()

    reserved = await policy.reserved_shares(db, current_user.id, quote["symbol"])
    if (
        holding
        and await db.scalar(
            select(HoldingIdentity.id).where(HoldingIdentity.holding_id == holding.id)
        )
        is None
    ):
        raise HTTPException(
            409, "Confirm this legacy holding's exchange identity in Portfolio before trading"
        )
    if not holding or holding.quantity - reserved < order_in.quantity:
        avail_qty = holding.quantity - reserved if holding else 0
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient holdings to sell. Requested: {order_in.quantity}, Available: {avail_qty}",
        )

    # 3. Calculate Realized P&L
    # Allocate from the exact remaining cost; rounded average prices can leave
    # stranded paise or overstate P&L after a complete liquidation.
    cost_basis_paise = (holding.total_invested_paise * order_in.quantity) // holding.quantity
    realized_pnl_paise = proceeds - cost_basis_paise

    portfolio.realized_pnl_paise += realized_pnl_paise
    portfolio.total_invested_paise = max(0, portfolio.total_invested_paise - cost_basis_paise)

    # Update holding
    if holding.quantity == order_in.quantity:
        identity = await db.scalar(
            select(HoldingIdentity).where(HoldingIdentity.holding_id == holding.id)
        )
        if identity:
            await db.delete(identity)
        await db.delete(holding)
    else:
        holding.quantity -= order_in.quantity
        holding.total_invested_paise -= cost_basis_paise
        holding.avg_buy_price_paise = (2 * holding.total_invested_paise + holding.quantity) // (
            2 * holding.quantity
        )

    # 4. Credit Wallet & Ledger
    balance_before = wallet.balance_paise
    wallet.balance_paise += proceeds
    balance_after = wallet.balance_paise

    ledger_entry = WalletLedger(
        wallet_id=wallet.id,
        amount_paise=proceeds,
        balance_before_paise=balance_before,
        balance_after_paise=balance_after,
        transaction_type="VIRTUAL_SELL",
        reference_id=f"SELL_{quote['symbol']}_{order_in.quantity}QTY",
    )
    db.add(ledger_entry)

    # 5. Record Order & Virtual Trade
    order = Order(
        user_id=current_user.id,
        symbol=quote["symbol"],
        company_name=quote["company_name"],
        order_type="SELL",
        quantity=order_in.quantity,
        execution_price_paise=exec_price_paise,
        total_amount_paise=total_proceeds_paise,
        status="FILLED",
        is_virtual=True,
    )
    db.add(order)
    await db.flush()

    trade = VirtualTrade(
        order_id=order.id,
        user_id=current_user.id,
        symbol=quote["symbol"],
        quantity=order_in.quantity,
        price_paise=exec_price_paise,
        realized_pnl_paise=realized_pnl_paise,
    )
    db.add(trade)
    snapshot = await policy.execution_snapshot(db, order, quote, schedule, fee, proceeds)

    if commit:
        await db.commit()
        await db.refresh(order)
    else:
        await db.flush()

    return serialize_order(order, snapshot)


async def list_user_orders(current_user: User, db: AsyncSession) -> Any:
    stmt = (
        select(Order, ExecutionSnapshot)
        .outerjoin(ExecutionSnapshot, ExecutionSnapshot.order_id == Order.id)
        .where(Order.user_id == current_user.id)
        .order_by(Order.created_at.desc())
    )
    res = await db.execute(stmt)
    return [serialize_order(order, snapshot) for order, snapshot in res.all()]


async def execute_order(side, order_in, current_user, db, idempotency_key=None):
    execute = buy_virtual_shares if side == "BUY" else sell_virtual_shares
    if not idempotency_key:
        return await execute(order_in, current_user, db)
    # Serialize each user's intents before lookup, including concurrent retries.
    await lock_wallet(db, current_user.id)
    intent = await db.scalar(
        select(OrderIntent).where(
            OrderIntent.user_id == current_user.id, OrderIntent.key == idempotency_key
        )
    )
    symbol = order_in.symbol.strip().upper()
    if intent:
        if (intent.side, intent.symbol, intent.quantity) != (side, symbol, order_in.quantity):
            raise HTTPException(409, "Idempotency key was already used for a different order")
        order = await db.get(Order, intent.order_id)
        if order is None:
            raise HTTPException(
                503, "The original order is unavailable; do not submit a new intent"
            )
        snapshot = await db.scalar(
            select(ExecutionSnapshot).where(ExecutionSnapshot.order_id == order.id)
        )
        return serialize_order(order, snapshot)
    result = await execute(order_in, current_user, db, commit=False)
    db.add(
        OrderIntent(
            user_id=current_user.id,
            key=idempotency_key,
            side=side,
            symbol=symbol,
            quantity=order_in.quantity,
            order_id=result.id,
        )
    )
    await db.commit()
    return result


def serialize_order(order, snapshot=None):
    return OrderOut(
        id=order.id,
        symbol=order.symbol,
        company_name=order.company_name,
        order_type=order.order_type,
        quantity=order.quantity,
        execution_price_paise=order.execution_price_paise,
        execution_price_rupees=order.execution_price_paise / 100,
        total_amount_paise=order.total_amount_paise,
        total_amount_rupees=order.total_amount_paise / 100,
        status=order.status,
        is_virtual=order.is_virtual,
        created_at=order.created_at,
        **policy.snapshot_fields(snapshot),
    )
