# ============================================
# 猎马QuantX - 数据模型定义
# ============================================

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict
import uuid


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"


class OrderStatus(str, Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIAL_FILLED = "partial_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class SignalType(str, Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class StrategyType(str, Enum):
    LIMIT_UP = "limit_up"
    WEAK_TO_STRONG = "weak_to_strong"
    FLOOR_TO_CEILING = "floor_to_ceiling"
    CALL_AUCTION = "call_auction"
    T0_ARBITRAGE = "t0_arbitrage"


class MarketType(str, Enum):
    SH = "SH"
    SZ = "SZ"
    BJ = "BJ"


class StockType(str, Enum):
    NORMAL = "normal"
    ST = "st"
    STAR = "star"
    CHINEXT = "chinext"
    BSE = "bse"


class UserLevel(str, Enum):
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class StockBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    symbol: str
    name: str
    market: MarketType
    stock_type: StockType = StockType.NORMAL
    industry: Optional[str] = None
    total_cap: Optional[float] = None
    float_cap: Optional[float] = None
    is_st: bool = False


class TickData(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    symbol: str
    timestamp: datetime
    price: float
    open: float
    high: float
    low: float
    pre_close: float
    change_pct: float
    change_amt: float
    volume: int
    amount: float
    bid1_price: float
    bid1_volume: int
    ask1_price: float
    ask1_volume: int
    main_inflow: float = 0
    retail_inflow: float = 0


class FundFlow(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    symbol: str
    timestamp: datetime
    main_inflow: float
    main_buy: float
    main_sell: float
    super_large_inflow: float = 0
    large_inflow: float = 0
    medium_inflow: float = 0
    small_inflow: float = 0


class Order(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    order_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType = OrderType.LIMIT
    status: OrderStatus = OrderStatus.PENDING
    price: float
    volume: int
    filled_volume: int = 0
    filled_price: float = 0
    strategy: Optional[StrategyType] = None
    signal_confidence: float = 0
    created_at: datetime = Field(default_factory=datetime.now)
    submitted_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None
    broker_order_id: Optional[str] = None

    @property
    def remaining_volume(self) -> int:
        return self.volume - self.filled_volume


class Position(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    position_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    symbol: str
    volume: int
    available_volume: int
    avg_cost: float
    current_price: float = 0
    market_value: float = 0
    profit_loss: float = 0
    profit_loss_pct: float = 0
    opened_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class Account(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: str
    total_assets: float = 0
    available_cash: float = 0
    frozen_cash: float = 0
    market_value: float = 0
    total_profit_loss: float = 0
    daily_profit_loss: float = 0
    total_position_ratio: float = 0
    daily_drawdown: float = 0


class TradingSignal(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    signal_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    symbol: str
    signal_type: SignalType
    strategy: StrategyType
    confidence: float
    suggested_price: float
    suggested_volume: int
    reasons: List[str] = []
    generated_at: datetime = Field(default_factory=datetime.now)
    is_executed: bool = False


class MarketSentiment(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    timestamp: datetime = Field(default_factory=datetime.now)
    up_count: int = 0
    down_count: int = 0
    limit_up_count: int = 0
    limit_down_count: int = 0
    max_boards: int = 0
    broken_board_rate: float = 0
    sentiment_index: float = 50
    sentiment_label: str = "neutral"
    northbound_inflow: float = 0


class DragonTigerData(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    symbol: str
    trade_date: date
    reason: str
    buy_amount: float
    sell_amount: float
    net_amount: float
    buy_seats: List[Dict[str, Any]] = []
    sell_seats: List[Dict[str, Any]] = []
    youzi_detected: List[str] = []


class User(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    email: str
    phone: Optional[str] = None
    level: UserLevel = UserLevel.FREE
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.now)


class RiskAlert(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    alert_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    alert_type: str
    level: str
    title: str
    message: str
    symbol: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)


class BacktestResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    backtest_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    strategy: StrategyType
    start_date: date
    end_date: date
    initial_capital: float
    final_capital: float
    total_return: float
    annualized_return: float
    max_drawdown: float
    total_trades: int
    win_rate: float
    sharpe_ratio: float
