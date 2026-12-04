from typing import TYPE_CHECKING, List

from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.users import User


class Wallet(BaseModel):
    __tablename__ = "wallets"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    # Initial demo credit is explicit and ledgered by registration, never implicit.
    balance_paise: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="wallet")
    ledger: Mapped[List["WalletLedger"]] = relationship(
        "WalletLedger", back_populates="wallet", cascade="all, delete-orphan"
    )


class WalletLedger(BaseModel):
    __tablename__ = "wallet_ledger"

    wallet_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("wallets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    balance_before_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    balance_after_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    transaction_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # DEMO_CREDIT, VIRTUAL_BUY, VIRTUAL_SELL, PAYMENT_DEPOSIT
    reference_id: Mapped[str] = mapped_column(String(255), nullable=True)

    wallet: Mapped["Wallet"] = relationship("Wallet", back_populates="ledger")
