# ============================================
# 猎马QuantX - 智能风控管理系统
# ============================================
"""
智能多维风控与仓位管理系统
功能：动态仓位管控、多维度风险过滤、实时风险预警、回撤控制
"""

import asyncio
from datetime import datetime, date
from typing import Dict, List, Optional, Set, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging

from config.settings import config, RiskConfig, TradingRules
from core.models import (
    TickData, Order, Position, Account, RiskAlert, 
    StockBase, StockType, TradingSignal, SignalType
)
from core.data_engine import DataCache

logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """风险等级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskType(Enum):
    """风险类型"""
    POSITION = "position"           # 仓位风险
    DRAWDOWN = "drawdown"           # 回撤风险
    LIQUIDITY = "liquidity"         # 流动性风险
    CONCENTRATION = "concentration" # 集中度风险
    VOLATILITY = "volatility"       # 波动率风险
    BLACKLIST = "blacklist"         # 黑名单风险


@dataclass
class RiskCheckResult:
    """风险检查结果"""
    passed: bool
    risk_type: RiskType
    risk_level: RiskLevel
    message: str
    details: Dict[str, Any] = field(default_factory=dict)


class PositionSizer:
    """仓位计算器"""
    
    def __init__(self):
        self.max_single_position = config.risk.max_single_position
        self.max_total_position = config.risk.max_total_position
    
    def calculate_position_size(
        self, 
        signal: TradingSignal, 
        account: Account,
        current_positions: Dict[str, Position]
    ) -> Tuple[int, List[str]]:
        """
        计算建议仓位大小
        
        返回: (建议股数, 调整理由)
        """
        reasons = []
        
        # 基础仓位
        base_position_value = account.total_assets * self.max_single_position
        
        # 根据信号置信度调整
        confidence_factor = signal.confidence
        adjusted_value = base_position_value * confidence_factor
        
        # 根据市场情绪调整
        sentiment_factor = self._get_sentiment_factor(account)
        adjusted_value *= sentiment_factor
        
        if sentiment_factor < 1.0:
            reasons.append(f"市场情绪偏谨慎，仓位调整为{sentiment_factor:.0%}")
        
        # 检查总仓位限制
        current_total_position = sum(pos.market_value for pos in current_positions.values())
        max_additional = account.total_assets * self.max_total_position - current_total_position
        
        if adjusted_value > max_additional:
            adjusted_value = max_additional
            reasons.append("总仓位限制")
        
        # 计算股数
        suggested_volume = int(adjusted_value / signal.suggested_price / 100) * 100
        
        # 最小仓位检查
        min_volume = 100
        if suggested_volume < min_volume:
            suggested_volume = 0
            reasons.append("资金不足，无法开仓")
        
        return suggested_volume, reasons
    
    def _get_sentiment_factor(self, account: Account) -> float:
        """根据账户状态获取情绪因子"""
        # 根据当日回撤调整
        if account.daily_drawdown > 0.02:  # 回撤超过2%
            return 0.5
        elif account.daily_drawdown > 0.01:  # 回撤超过1%
            return 0.7
        
        return 1.0
    
    def check_position_limit(
        self, 
        symbol: str, 
        volume: int, 
        price: float,
        account: Account,
        positions: Dict[str, Position]
    ) -> RiskCheckResult:
        """检查仓位限制"""
        position_value = volume * price
        
        # 单票仓位检查
        single_ratio = position_value / account.total_assets
        if single_ratio > self.max_single_position:
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.POSITION,
                risk_level=RiskLevel.HIGH,
                message=f"单票仓位超限: {single_ratio:.2%} > {self.max_single_position:.2%}",
                details={"current_ratio": single_ratio, "max_ratio": self.max_single_position}
            )
        
        # 总仓位检查
        current_position_value = sum(pos.market_value for pos in positions.values())
        total_ratio = (current_position_value + position_value) / account.total_assets
        if total_ratio > self.max_total_position:
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.POSITION,
                risk_level=RiskLevel.HIGH,
                message=f"总仓位超限: {total_ratio:.2%} > {self.max_total_position:.2%}",
                details={"current_ratio": total_ratio, "max_ratio": self.max_total_position}
            )
        
        return RiskCheckResult(
            passed=True,
            risk_type=RiskType.POSITION,
            risk_level=RiskLevel.LOW,
            message="仓位检查通过"
        )


class RiskFilter:
    """风险过滤器"""
    
    def __init__(self):
        self.blacklist: Set[str] = set()
        self.st_stocks: Set[str] = set()
        self.suspended_stocks: Set[str] = set()
        self.delisting_risk_stocks: Set[str] = set()
    
    def add_to_blacklist(self, symbol: str, reason: str = ""):
        """添加到黑名单"""
        self.blacklist.add(symbol)
        logger.info(f"添加黑名单: {symbol}, 原因: {reason}")
    
    def remove_from_blacklist(self, symbol: str):
        """从黑名单移除"""
        self.blacklist.discard(symbol)
    
    def check_stock_risk(self, stock: StockBase, tick: TickData) -> RiskCheckResult:
        """检查股票风险"""
        # 黑名单检查
        if stock.symbol in self.blacklist:
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.BLACKLIST,
                risk_level=RiskLevel.CRITICAL,
                message="股票在黑名单中"
            )
        
        # ST股票检查
        if config.risk.filter_st_stocks and stock.is_st:
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.BLACKLIST,
                risk_level=RiskLevel.HIGH,
                message="ST股票已过滤"
            )
        
        # 退市风险检查
        if stock.symbol in self.delisting_risk_stocks:
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.BLACKLIST,
                risk_level=RiskLevel.CRITICAL,
                message="退市风险股票"
            )
        
        # 停牌检查
        if stock.symbol in self.suspended_stocks:
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.LIQUIDITY,
                risk_level=RiskLevel.CRITICAL,
                message="股票已停牌"
            )
        
        # 流通市值检查
        if stock.float_cap and stock.float_cap < config.risk.min_market_cap:
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.LIQUIDITY,
                risk_level=RiskLevel.MEDIUM,
                message=f"流通市值过小: {stock.float_cap/1e8:.2f}亿 < {config.risk.min_market_cap/1e8:.0f}亿"
            )
        
        # 成交量检查
        if tick.amount < config.risk.min_daily_volume:
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.LIQUIDITY,
                risk_level=RiskLevel.MEDIUM,
                message=f"成交量过低: {tick.amount/1e4:.0f}万"
            )
        
        return RiskCheckResult(
            passed=True,
            risk_type=RiskType.BLACKLIST,
            risk_level=RiskLevel.LOW,
            message="股票风险检查通过"
        )
    
    def check_sector_concentration(
        self, 
        symbol: str, 
        sector: str,
        positions: Dict[str, Position],
        stock_info: Dict[str, StockBase]
    ) -> RiskCheckResult:
        """检查板块集中度"""
        if not sector:
            return RiskCheckResult(
                passed=True,
                risk_type=RiskType.CONCENTRATION,
                risk_level=RiskLevel.LOW,
                message="无板块信息"
            )
        
        # 统计同板块持仓
        same_sector_positions = []
        for pos in positions.values():
            stock = stock_info.get(pos.symbol)
            if stock and stock.sector == sector:
                same_sector_positions.append(pos)
        
        # 检查数量限制
        if len(same_sector_positions) >= config.risk.max_same_sector_stocks:
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.CONCENTRATION,
                risk_level=RiskLevel.MEDIUM,
                message=f"同板块持仓数量超限: {sector}"
            )
        
        # 检查市值限制
        sector_value = sum(pos.market_value for pos in same_sector_positions)
        total_value = sum(pos.market_value for pos in positions.values())
        if total_value > 0:
            sector_ratio = sector_value / total_value
            if sector_ratio > config.risk.max_same_sector_ratio:
                return RiskCheckResult(
                    passed=False,
                    risk_type=RiskType.CONCENTRATION,
                    risk_level=RiskLevel.MEDIUM,
                    message=f"同板块持仓比例超限: {sector_ratio:.2%}"
                )
        
        return RiskCheckResult(
            passed=True,
            risk_type=RiskType.CONCENTRATION,
            risk_level=RiskLevel.LOW,
            message="板块集中度检查通过"
        )


class DrawdownController:
    """回撤控制器"""
    
    def __init__(self):
        self.daily_high_watermark: float = 0
        self.total_high_watermark: float = 0
        self.daily_drawdown: float = 0
        self.total_drawdown: float = 0
        self.trading_paused: bool = False
        self.pause_until: Optional[datetime] = None
    
    def update_watermark(self, total_assets: float):
        """更新水位线"""
        # 检查是否是新的一天
        current_date = datetime.now().date()
        
        # 日度高水位
        if total_assets > self.daily_high_watermark:
            self.daily_high_watermark = total_assets
        
        # 总高水位
        if total_assets > self.total_high_watermark:
            self.total_high_watermark = total_assets
        
        # 计算回撤
        if self.daily_high_watermark > 0:
            self.daily_drawdown = (self.daily_high_watermark - total_assets) / self.daily_high_watermark
        
        if self.total_high_watermark > 0:
            self.total_drawdown = (self.total_high_watermark - total_assets) / self.total_high_watermark
    
    def check_drawdown(self) -> RiskCheckResult:
        """检查回撤"""
        # 检查暂停状态
        if self.trading_paused:
            if self.pause_until and datetime.now() < self.pause_until:
                return RiskCheckResult(
                    passed=False,
                    risk_type=RiskType.DRAWDOWN,
                    risk_level=RiskLevel.CRITICAL,
                    message=f"交易已暂停，直到 {self.pause_until}"
                )
            else:
                self.trading_paused = False
        
        # 单日回撤检查
        if self.daily_drawdown > config.risk.max_daily_drawdown:
            self._pause_trading(hours=2)
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.DRAWDOWN,
                risk_level=RiskLevel.CRITICAL,
                message=f"单日回撤超限: {self.daily_drawdown:.2%}"
            )
        
        # 总回撤检查
        if self.total_drawdown > config.risk.max_total_drawdown:
            self._pause_trading(hours=24)
            return RiskCheckResult(
                passed=False,
                risk_type=RiskType.DRAWDOWN,
                risk_level=RiskLevel.CRITICAL,
                message=f"总回撤超限: {self.total_drawdown:.2%}"
            )
        
        return RiskCheckResult(
            passed=True,
            risk_type=RiskType.DRAWDOWN,
            risk_level=RiskLevel.LOW,
            message="回撤检查通过"
        )
    
    def _pause_trading(self, hours: int):
        """暂停交易"""
        self.trading_paused = True
        self.pause_until = datetime.now() + timedelta(hours=hours)
        logger.warning(f"交易已暂停 {hours} 小时，直到 {self.pause_until}")


class AlertSystem:
    """风险预警系统"""
    
    def __init__(self):
        self.alerts: List[RiskAlert] = []
        self.alert_callbacks: List[Callable[[RiskAlert], None]] = []
        self.max_alerts = 1000
    
    def register_callback(self, callback: Callable[[RiskAlert], None]):
        """注册预警回调"""
        self.alert_callbacks.append(callback)
    
    def create_alert(
        self, 
        user_id: str, 
        alert_type: str, 
        level: str, 
        title: str, 
        message: str,
        symbol: Optional[str] = None
    ) -> RiskAlert:
        """创建预警"""
        alert = RiskAlert(
            user_id=user_id,
            alert_type=alert_type,
            level=level,
            title=title,
            message=message,
            symbol=symbol
        )
        
        self.alerts.append(alert)
        
        # 限制预警数量
        if len(self.alerts) > self.max_alerts:
            self.alerts = self.alerts[-self.max_alerts:]
        
        # 通知回调
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"预警回调失败: {e}")
        
        logger.warning(f"风险预警: {title} - {message}")
        
        return alert
    
    def get_alerts(
        self, 
        user_id: Optional[str] = None, 
        level: Optional[str] = None,
        limit: int = 100
    ) -> List[RiskAlert]:
        """获取预警列表"""
        alerts = self.alerts
        
        if user_id:
            alerts = [a for a in alerts if a.user_id == user_id]
        
        if level:
            alerts = [a for a in alerts if a.level == level]
        
        return sorted(alerts, key=lambda a: a.created_at, reverse=True)[:limit]


class RiskManager:
    """风控管理器主类"""
    
    def __init__(self):
        self.position_sizer = PositionSizer()
        self.risk_filter = RiskFilter()
        self.drawdown_controller = DrawdownController()
        self.alert_system = AlertSystem()
        
        self.is_running = False
        self.check_count = 0
        self.block_count = 0
    
    async def start(self):
        """启动风控系统"""
        self.is_running = True
        logger.info("风控系统已启动")
    
    async def stop(self):
        """停止风控系统"""
        self.is_running = False
        logger.info("风控系统已停止")
    
    def pre_trade_check(
        self,
        signal: TradingSignal,
        stock: StockBase,
        tick: TickData,
        account: Account,
        positions: Dict[str, Position],
        stock_info: Dict[str, StockBase]
    ) -> Tuple[bool, List[RiskCheckResult]]:
        """
        交易前风控检查
        
        返回: (是否通过, 检查结果列表)
        """
        self.check_count += 1
        results = []
        
        # 1. 回撤检查
        self.drawdown_controller.update_watermark(account.total_assets)
        drawdown_result = self.drawdown_controller.check_drawdown()
        results.append(drawdown_result)
        
        # 2. 股票风险检查
        stock_result = self.risk_filter.check_stock_risk(stock, tick)
        results.append(stock_result)
        
        # 3. 板块集中度检查
        sector_result = self.risk_filter.check_sector_concentration(
            stock.symbol, stock.sector, positions, stock_info
        )
        results.append(sector_result)
        
        # 4. 仓位限制检查
        position_result = self.position_sizer.check_position_limit(
            stock.symbol, signal.suggested_volume, signal.suggested_price,
            account, positions
        )
        results.append(position_result)
        
        # 检查是否全部通过
        all_passed = all(r.passed for r in results)
        
        if not all_passed:
            self.block_count += 1
            failed_results = [r for r in results if not r.passed]
            for result in failed_results:
                self.alert_system.create_alert(
                    user_id=account.user_id,
                    alert_type=result.risk_type.value,
                    level=result.risk_level.value,
                    title=f"风控拦截: {result.risk_type.value}",
                    message=result.message,
                    symbol=stock.symbol
                )
        
        return all_passed, results
    
    def check_position_risk(
        self,
        position: Position,
        tick: TickData,
        account: Account
    ) -> List[RiskCheckResult]:
        """持仓风险检查"""
        results = []
        
        # 止盈检查
        if position.profit_loss_pct >= config.risk.stop_profit_pct:
            results.append(RiskCheckResult(
                passed=False,
                risk_type=RiskType.VOLATILITY,
                risk_level=RiskLevel.MEDIUM,
                message=f"止盈触发: {position.profit_loss_pct:.2%}",
                details={"profit_pct": position.profit_loss_pct}
            ))
        
        # 止损检查
        if position.profit_loss_pct <= -config.risk.stop_loss_pct:
            results.append(RiskCheckResult(
                passed=False,
                risk_type=RiskType.VOLATILITY,
                risk_level=RiskLevel.HIGH,
                message=f"止损触发: {position.profit_loss_pct:.2%}",
                details={"loss_pct": position.profit_loss_pct}
            ))
        
        return results
    
    def calculate_position_size(
        self,
        signal: TradingSignal,
        account: Account,
        positions: Dict[str, Position]
    ) -> Tuple[int, List[str]]:
        """计算建议仓位"""
        return self.position_sizer.calculate_position_size(signal, account, positions)
    
    def get_risk_stats(self) -> Dict[str, Any]:
        """获取风控统计"""
        return {
            "total_checks": self.check_count,
            "blocked_count": self.block_count,
            "block_rate": self.block_count / self.check_count if self.check_count > 0 else 0,
            "daily_drawdown": self.drawdown_controller.daily_drawdown,
            "total_drawdown": self.drawdown_controller.total_drawdown,
            "trading_paused": self.drawdown_controller.trading_paused
        }


# 全局风控管理器实例
_risk_manager: Optional[RiskManager] = None

def get_risk_manager() -> RiskManager:
    """获取风控管理器实例"""
    global _risk_manager
    if _risk_manager is None:
        _risk_manager = RiskManager()
    return _risk_manager
