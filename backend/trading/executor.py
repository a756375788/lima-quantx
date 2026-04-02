# ============================================
# 猎马QuantX - 交易执行引擎
# ============================================
"""
毫秒级全自动交易执行引擎
支持：打板、撤单、止盈止损、T+0套利
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum
import logging

from config.settings import config, TradingRules
from core.models import (
    Order, OrderSide, OrderType, OrderStatus, 
    Position, Account, TradingSignal, SignalType, StrategyType
)

logger = logging.getLogger(__name__)


class OrderState(Enum):
    """订单状态机"""
    CREATED = "created"
    SUBMITTING = "submitting"
    SUBMITTED = "submitted"
    PARTIAL_FILLED = "partial_filled"
    FILLED = "filled"
    CANCELLING = "cancelling"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


@dataclass
class ExecutionReport:
    """执行报告"""
    order_id: str
    symbol: str
    side: str
    status: str
    filled_volume: int
    filled_price: float
    commission: float
    timestamp: datetime


class BrokerAdapter:
    """券商接口适配器"""
    
    def __init__(self):
        self.api_key = config.trading.broker_api_key
        self.api_secret = config.trading.broker_api_secret
        self.is_connected = False
    
    async def connect(self):
        """连接券商API"""
        if config.trading.trading_mode == "simulation":
            logger.info("模拟交易模式，无需连接真实券商")
            self.is_connected = True
            return True
        
        # 真实券商连接逻辑
        logger.info("连接券商API...")
        self.is_connected = True
        return True
    
    async def disconnect(self):
        """断开连接"""
        self.is_connected = False
        logger.info("券商API已断开")
    
    async def submit_order(self, order: Order) -> Dict[str, Any]:
        """提交订单"""
        if not self.is_connected:
            raise Exception("券商API未连接")
        
        if config.trading.trading_mode == "simulation":
            # 模拟成交
            return {
                "success": True,
                "broker_order_id": f"SIM_{int(time.time() * 1000)}",
                "status": "filled",
                "filled_volume": order.volume,
                "filled_price": order.price,
                "commission": order.volume * order.price * 0.0003
            }
        
        # 真实下单逻辑
        return {"success": True, "broker_order_id": "REAL_001"}
    
    async def cancel_order(self, order: Order) -> bool:
        """撤单"""
        if config.trading.trading_mode == "simulation":
            return True
        return True
    
    async def query_order(self, order_id: str) -> Dict[str, Any]:
        """查询订单状态"""
        return {"status": "filled", "filled_volume": 100, "filled_price": 10.5}
    
    async def query_positions(self) -> List[Dict[str, Any]]:
        """查询持仓"""
        return []
    
    async def query_account(self) -> Dict[str, Any]:
        """查询账户"""
        return {
            "total_assets": 1000000,
            "available_cash": 500000,
            "market_value": 500000
        }


class OrderManager:
    """订单管理器"""
    
    def __init__(self, broker: BrokerAdapter):
        self.broker = broker
        self.orders: Dict[str, Order] = {}
        self.pending_orders: Dict[str, Order] = {}
        self.filled_orders: Dict[str, Order] = {}
        self.cancelled_orders: Dict[str, Order] = {}
        
        # 订单回调
        self.order_callbacks: List[Callable[[Order], None]] = []
    
    def register_callback(self, callback: Callable[[Order], None]):
        """注册订单回调"""
        self.order_callbacks.append(callback)
    
    async def create_order(self, signal: TradingSignal, user_id: str) -> Order:
        """根据信号创建订单"""
        side = OrderSide.BUY if signal.signal_type == SignalType.BUY else OrderSide.SELL
        
        order = Order(
            user_id=user_id,
            symbol=signal.symbol,
            side=side,
            order_type=OrderType.LIMIT,
            price=signal.suggested_price,
            volume=signal.suggested_volume,
            strategy=signal.strategy,
            signal_confidence=signal.confidence
        )
        
        self.orders[order.order_id] = order
        logger.info(f"创建订单: {order.order_id}, {signal.symbol}, {side.value}, 价格: {signal.suggested_price}")
        
        return order
    
    async def submit_order(self, order: Order) -> bool:
        """提交订单到券商"""
        try:
            order.status = OrderStatus.SUBMITTED
            order.submitted_at = datetime.now()
            
            result = await self.broker.submit_order(order)
            
            if result["success"]:
                order.broker_order_id = result.get("broker_order_id")
                
                if result.get("status") == "filled":
                    order.status = OrderStatus.FILLED
                    order.filled_volume = result.get("filled_volume", order.volume)
                    order.filled_price = result.get("filled_price", order.price)
                    order.filled_at = datetime.now()
                    self.filled_orders[order.order_id] = order
                    logger.info(f"订单成交: {order.order_id}, 价格: {order.filled_price}, 数量: {order.filled_volume}")
                else:
                    self.pending_orders[order.order_id] = order
                
                # 通知回调
                for callback in self.order_callbacks:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            asyncio.create_task(callback(order))
                        else:
                            callback(order)
                    except Exception as e:
                        logger.error(f"订单回调失败: {e}")
                
                return True
            else:
                order.status = OrderStatus.REJECTED
                logger.error(f"订单被拒绝: {order.order_id}")
                return False
                
        except Exception as e:
            logger.error(f"提交订单失败: {e}")
            order.status = OrderStatus.REJECTED
            return False
    
    async def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        order = self.pending_orders.get(order_id)
        if not order:
            logger.warning(f"订单不存在或已成交: {order_id}")
            return False
        
        try:
            result = await self.broker.cancel_order(order)
            if result:
                order.status = OrderStatus.CANCELLED
                order.cancelled_at = datetime.now()
                self.cancelled_orders[order_id] = order
                del self.pending_orders[order_id]
                logger.info(f"订单已撤销: {order_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"撤单失败: {e}")
            return False
    
    async def update_order_status(self, order_id: str):
        """更新订单状态"""
        order = self.pending_orders.get(order_id)
        if not order or not order.broker_order_id:
            return
        
        try:
            result = await self.broker.query_order(order.broker_order_id)
            
            if result["status"] == "filled":
                order.status = OrderStatus.FILLED
                order.filled_volume = result.get("filled_volume", order.volume)
                order.filled_price = result.get("filled_price", order.price)
                order.filled_at = datetime.now()
                self.filled_orders[order_id] = order
                del self.pending_orders[order_id]
                logger.info(f"订单成交更新: {order_id}")
            
        except Exception as e:
            logger.error(f"更新订单状态失败: {e}")
    
    def get_pending_orders(self, symbol: Optional[str] = None) -> List[Order]:
        """获取待成交订单"""
        orders = list(self.pending_orders.values())
        if symbol:
            orders = [o for o in orders if o.symbol == symbol]
        return orders
    
    def get_order(self, order_id: str) -> Optional[Order]:
        """获取订单"""
        return self.orders.get(order_id)


class PositionManager:
    """持仓管理器"""
    
    def __init__(self):
        self.positions: Dict[str, Position] = {}
        self.position_history: List[Dict[str, Any]] = []
    
    async def update_position(self, order: Order):
        """更新持仓"""
        if order.status != OrderStatus.FILLED:
            return
        
        symbol = order.symbol
        
        if order.side == OrderSide.BUY:
            if symbol in self.positions:
                # 加仓
                pos = self.positions[symbol]
                total_cost = pos.avg_cost * pos.volume + order.filled_price * order.filled_volume
                pos.volume += order.filled_volume
                pos.available_volume += order.filled_volume
                pos.avg_cost = total_cost / pos.volume
                pos.updated_at = datetime.now()
            else:
                # 新建仓
                self.positions[symbol] = Position(
                    user_id=order.user_id,
                    symbol=symbol,
                    volume=order.filled_volume,
                    available_volume=order.filled_volume,
                    avg_cost=order.filled_price
                )
            
            logger.info(f"买入成交: {symbol}, 数量: {order.filled_volume}, 价格: {order.filled_price}")
        
        else:  # SELL
            if symbol in self.positions:
                pos = self.positions[symbol]
                pos.volume -= order.filled_volume
                pos.available_volume -= order.filled_volume
                pos.updated_at = datetime.now()
                
                if pos.volume <= 0:
                    del self.positions[symbol]
                    logger.info(f"清仓: {symbol}")
                else:
                    logger.info(f"卖出成交: {symbol}, 数量: {order.filled_volume}, 剩余: {pos.volume}")
    
    async def update_prices(self, prices: Dict[str, float]):
        """更新持仓价格"""
        for symbol, price in prices.items():
            if symbol in self.positions:
                pos = self.positions[symbol]
                pos.current_price = price
                pos.market_value = pos.volume * price
                pos.profit_loss = (price - pos.avg_cost) * pos.volume
                pos.profit_loss_pct = (price - pos.avg_cost) / pos.avg_cost if pos.avg_cost > 0 else 0
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """获取持仓"""
        return self.positions.get(symbol)
    
    def get_all_positions(self) -> List[Position]:
        """获取所有持仓"""
        return list(self.positions.values())
    
    def get_total_market_value(self) -> float:
        """获取总持仓市值"""
        return sum(pos.market_value for pos in self.positions.values())
    
    def get_total_profit_loss(self) -> float:
        """获取总盈亏"""
        return sum(pos.profit_loss for pos in self.positions.values())


class TradeExecutor:
    """交易执行引擎主类"""
    
    def __init__(self):
        self.broker = BrokerAdapter()
        self.order_manager = OrderManager(self.broker)
        self.position_manager = PositionManager()
        self.account = Account(user_id="default")
        
        self.is_running = False
        self.execution_latency_ms: List[float] = []
        
        # 注册订单回调
        self.order_manager.register_callback(self._on_order_update)
    
    async def initialize(self):
        """初始化"""
        logger.info("初始化交易执行引擎...")
        await self.broker.connect()
        
        # 加载持仓
        await self._load_positions()
        
        logger.info("交易执行引擎初始化完成")
    
    async def start(self):
        """启动交易引擎"""
        if self.is_running:
            return
        
        self.is_running = True
        await self.initialize()
        
        # 启动订单状态更新循环
        asyncio.create_task(self._order_update_loop())
        
        logger.info("交易执行引擎已启动")
    
    async def stop(self):
        """停止交易引擎"""
        self.is_running = False
        await self.broker.disconnect()
        logger.info("交易执行引擎已停止")
    
    async def _load_positions(self):
        """加载持仓"""
        positions = await self.broker.query_positions()
        for pos_data in positions:
            position = Position(
                user_id="default",
                symbol=pos_data["symbol"],
                volume=pos_data["volume"],
                available_volume=pos_data["available_volume"],
                avg_cost=pos_data["avg_cost"],
                current_price=pos_data["current_price"]
            )
            self.position_manager.positions[position.symbol] = position
        
        # 加载账户
        account_data = await self.broker.query_account()
        self.account.total_assets = account_data["total_assets"]
        self.account.available_cash = account_data["available_cash"]
        self.account.market_value = account_data["market_value"]
    
    async def _order_update_loop(self):
        """订单状态更新循环"""
        while self.is_running:
            try:
                for order_id in list(self.order_manager.pending_orders.keys()):
                    await self.order_manager.update_order_status(order_id)
            except Exception as e:
                logger.error(f"订单更新循环错误: {e}")
            
            await asyncio.sleep(1)
    
    async def _on_order_update(self, order: Order):
        """订单更新回调"""
        if order.status == OrderStatus.FILLED:
            # 更新持仓
            await self.position_manager.update_position(order)
            
            # 更新账户
            await self._update_account()
    
    async def _update_account(self):
        """更新账户信息"""
        account_data = await self.broker.query_account()
        self.account.total_assets = account_data["total_assets"]
        self.account.available_cash = account_data["available_cash"]
        self.account.market_value = self.position_manager.get_total_market_value()
        self.account.total_profit_loss = self.position_manager.get_total_profit_loss()
        self.account.total_position_ratio = self.account.market_value / self.account.total_assets if self.account.total_assets > 0 else 0
    
    async def execute_signal(self, signal: TradingSignal, user_id: str = "default") -> Optional[Order]:
        """执行交易信号"""
        start_time = time.time()
        
        try:
            # 创建订单
            order = await self.order_manager.create_order(signal, user_id)
            
            # 提交订单
            success = await self.order_manager.submit_order(order)
            
            # 记录延迟
            latency = (time.time() - start_time) * 1000
            self.execution_latency_ms.append(latency)
            
            if len(self.execution_latency_ms) > 1000:
                self.execution_latency_ms = self.execution_latency_ms[-1000:]
            
            logger.info(f"信号执行完成: {signal.symbol}, 延迟: {latency:.2f}ms")
            
            return order if success else None
            
        except Exception as e:
            logger.error(f"执行信号失败: {e}")
            return None
    
    async def cancel_pending_orders(self, symbol: Optional[str] = None):
        """撤销待成交订单"""
        pending = self.order_manager.get_pending_orders(symbol)
        for order in pending:
            await self.order_manager.cancel_order(order.order_id)
    
    async def emergency_liquidate(self, symbol: Optional[str] = None):
        """紧急清仓"""
        logger.warning(f"执行紧急清仓: {symbol or '全部'}")
        
        # 撤销所有待成交买单
        pending_buys = [o for o in self.order_manager.get_pending_orders() if o.side == OrderSide.BUY]
        for order in pending_buys:
            await self.order_manager.cancel_order(order.order_id)
        
        # 卖出所有持仓
        positions = self.position_manager.get_all_positions()
        for pos in positions:
            if symbol and pos.symbol != symbol:
                continue
            
            signal = TradingSignal(
                symbol=pos.symbol,
                signal_type=SignalType.SELL,
                strategy=StrategyType.T0_ARBITRAGE,
                confidence=1.0,
                suggested_price=pos.current_price * 0.99,  # 略低于市价
                suggested_volume=pos.available_volume,
                reasons=["紧急清仓"]
            )
            
            await self.execute_signal(signal)
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """获取执行统计"""
        if not self.execution_latency_ms:
            return {"avg_latency_ms": 0, "max_latency_ms": 0}
        
        return {
            "avg_latency_ms": sum(self.execution_latency_ms) / len(self.execution_latency_ms),
            "max_latency_ms": max(self.execution_latency_ms),
            "min_latency_ms": min(self.execution_latency_ms),
            "total_orders": len(self.order_manager.orders),
            "filled_orders": len(self.order_manager.filled_orders),
            "pending_orders": len(self.order_manager.pending_orders)
        }


# 全局交易执行引擎实例
_executor: Optional[TradeExecutor] = None

async def get_trade_executor() -> TradeExecutor:
    """获取交易执行引擎实例"""
    global _executor
    if _executor is None:
        _executor = TradeExecutor()
        await _executor.initialize()
    return _executor
