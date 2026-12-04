from datetime import datetime, time, timedelta, timezone
from typing import Any, Dict

# Indian Standard Time (IST) offset: UTC + 5:30
IST_OFFSET = timedelta(hours=5, minutes=30)
IST_TZ = timezone(IST_OFFSET, name="Asia/Kolkata")

# No recurring approximate holiday dates: holidays and special sessions require
# a year-specific provider calendar. Clock estimates must never imply verification.


def get_ist_now() -> datetime:
    """Return the current datetime in Indian Standard Time (IST)."""
    return datetime.now(timezone.utc).astimezone(IST_TZ)


def format_ist_timestamp(dt: datetime) -> str:
    """Format datetime as human-readable IST string e.g. 14:32:15 IST."""
    return dt.strftime("%H:%M:%S IST")


def get_market_status(
    provider_is_live: bool = False, provider_name: str = "TrueData"
) -> Dict[str, Any]:
    """
    Calculate the accurate market status for Indian stock exchanges (NSE/BSE).
    Returns operational phase, formatted timestamp, schedule notes, and provider status.
    """
    now_ist = get_ist_now()
    weekday = now_ist.weekday()  # Monday is 0, Sunday is 6
    current_time = now_ist.time()

    is_weekend = weekday in (5, 6)
    is_holiday = False  # no verified year-specific calendar configured

    # Default market phase evaluation
    if is_weekend:
        day_name = "Saturday" if weekday == 5 else "Sunday"
        market_phase = "MARKET CLOSED"
        phase_description = f"Exchange closed for the weekend ({day_name}). Regular trading resumes Monday at 09:15 AM IST."
    elif is_holiday:
        market_phase = "MARKET CLOSED"
        phase_description = "Exchange closed in observance of a declared market holiday. Normal trading resumes next business day."
    else:
        # Weekday schedule
        pre_open_start = time(9, 0)
        pre_open_matching = time(9, 8)
        market_open = time(9, 15)
        market_close = time(15, 30)
        post_market_end = time(15, 40)

        if current_time < pre_open_start:
            market_phase = "MARKET CLOSED"
            phase_description = "Market is closed. Pre-market session commences at 09:00 AM IST."
        elif pre_open_start <= current_time < pre_open_matching:
            market_phase = "PRE-OPEN"
            phase_description = "Pre-market order collection session active (09:00 - 09:08 AM IST)."
        elif pre_open_matching <= current_time < market_open:
            market_phase = "PRE-OPEN MATCHING"
            phase_description = "Pre-market order matching and opening price discovery active (09:08 - 09:15 AM IST)."
        elif market_open <= current_time <= market_close:
            market_phase = "MARKET OPEN"
            phase_description = (
                "Continuous trading session active on NSE & BSE (09:15 AM - 03:30 PM IST)."
            )
        elif market_close < current_time <= post_market_end:
            market_phase = "POST-MARKET"
            phase_description = "Post-market closing price session active (03:30 - 03:40 PM IST)."
        else:
            market_phase = "MARKET CLOSED"
            phase_description = (
                "Trading session closed for the day. Resumes next business day at 09:15 AM IST."
            )

    # Provider health and live availability flag
    provider_status = "LIVE" if provider_is_live else "UNCONFIGURED"

    return {
        "market_status": "UNKNOWN",
        "estimated_schedule_phase": market_phase,
        "calendar_verified": False,
        "phase_description": "Exchange status is unverified without a current provider calendar. "
        + phase_description,
        "is_trading_active": False,
        "server_time_ist": now_ist.strftime("%Y-%m-%d %H:%M:%S IST"),
        "time_formatted": format_ist_timestamp(now_ist),
        "timezone": "Asia/Kolkata (IST, UTC+5:30)",
        "exchange": "NSE / BSE",
        "provider_name": provider_name,
        "provider_status": provider_status,
        "data_status": "LIVE" if provider_is_live else "DEVELOPMENT DATA",
        "notice": (
            "Connected to external provider feed."
            if provider_is_live
            else "TrueData API credentials not configured. Market running on deterministic benchmark reference data."
        ),
    }
