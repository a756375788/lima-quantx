# ============================================
# 猎马QuantX - 数据监控引擎
# ============================================
"""
全维度超算实时数据监控中心
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Callable, Any, Set
from dataclasses import dataclass, field
from collections import defaultdict
import logging

import pandas as pd
import numpy as np
import akshare as ak

from config.settings import config, TOP_YOUZI_SEATS
from core.models import TickData, FundFlow, MarketSentiment, DragonTigerData, StockBase, MarketType, StockType

logger = logging.getLogger(__name__)


@dataclass
class DataCache:
    """数据缓存结构"""
    tick_cache: Dict[str, TickData] = field(default_factory=dict)
    fund_flow_cache: Dict[str, FundFlow] = field(default_factory=dict)
    sentiment_cache: Optional[MarketSentiment] = None
    dragon_tiger_cache: Dict[str, DragonTigerData] = field(default_factory=dict)
    
    def update_tick(self, tick: TickData):
        self.tick_cache[tick.symbol] = tick
    
    def update_fund_flow(self, fund_flow: FundFlow):
        self.fund_flow_cache[fund_flow.symbol] = fund_flow
    
    def get_tick(self, symbol: str) -> Optional[TickData]:
        return self.tick_cache.get(symbol)


class MarketDataCollector:
    """市场行情数据收集器"""
    
    def __init__(self):
        self.cache = DataCache()
        self.subscribers: Dict[str, List[Callable]] = defaultdict(list)
        self.is_running = False
        self.stock_info: Dict[str, StockBase] = {}
        self.watch_list: Set[str] = set()
        logger.info("数据收集器初始化完成")
    
    async def initialize(self):
        """初始化股票基础数据"""
        logger.info("正在初始化股票基础数据...")
        try:
            stock_df = ak.stock_zh_a_spot_em()
            for _, row in stock_df.iterrows():
                symbol = row['代码']
                market = MarketType.SH if symbol.startswith('6') else MarketType.SZ
                stock_type = StockType.NORMAL
                if 'ST' in row['名称']:
                    stock_type = StockType.ST
                elif symbol.startswith('68'):
                    stock_type = StockType.STAR
                elif symbol.startswith('30'):
                    stock_type = StockType.CHINEXT
                
                self.stock_info[symbol] = StockBase(
                    symbol=symbol,
                    name=row['名称'],
                    market=market,
                    stock_type=stock_type,
                    industry=row.get('所属行业', ''),
                    total_cap=row.get('总市值', 0),
                    float_cap=row.get('流通市值', 0),
                    is_st=stock_type == StockType.ST
                )
            logger.info(f"股票基础数据加载完成，共 {len(self.stock_info)} 只")
        except Exception as e:
            logger.error(f"初始化股票数据失败: {e}")
    
    async def start(self):
        """启动数据收集"""
        if self.is_running:
            return
        self.is_running = True
        logger.info("启动数据收集器...")
        await self.initialize()
        
        self.update_tasks = [
            asyncio.create_task(self._tick_data_loop()),
            asyncio.create_task(self._fund_flow_loop()),
            asyncio.create_task(self._sentiment_loop()),
        ]
        await asyncio.gather(*self.update_tasks)
    
    async def stop(self):
        """停止数据收集"""
        self.is_running = False
        logger.info("数据收集器已停止")
    
    async def _tick_data_loop(self):
        """Tick数据循环"""
        while self.is_running:
            try:
                spot_df = ak.stock_zh_a_spot_em()
                for _, row in spot_df.iterrows():
                    symbol = row['代码']
                    tick = TickData(
                        symbol=symbol,
                        timestamp=datetime.now(),
                        price=float(row.get('最新价', 0) or 0),
                        open=float(row.get('今开', 0) or 0),
                        high=float(row.get('最高', 0) or 0),
                        low=float(row.get('最低', 0) or 0),
                        pre_close=float(row.get('昨收', 0) or 0),
                        change_pct=float(row.get('涨跌幅', 0) or 0) / 100,
                        change_amt=float(row.get('涨跌额', 0) or 0),
                        volume=int(row.get('成交量', 0) or 0),
                        amount=float(row.get('成交额', 0) or 0),
                        bid1_price=float(row.get('买一', 0) or 0),
                        bid1_volume=int(row.get('买一量', 0) or 0),
                        ask1_price=float(row.get('卖一', 0) or 0),
                        ask1_volume=int(row.get('卖一量', 0) or 0),
                        main_inflow=float(row.get('主力净流入', 0) or 0),
                        retail_inflow=float(row.get('散户净流入', 0) or 0)
                    )
                    self.cache.update_tick(tick)
                    await self._notify_subscribers(f"tick_{symbol}", tick)
                await self._notify_subscribers("tick_all", self.cache.tick_cache)
            except Exception as e:
                logger.error(f"Tick数据更新失败: {e}")
            await asyncio.sleep(0.1)
    
    async def _fund_flow_loop(self):
        """资金流向数据循环"""
        while self.is_running:
            try:
                stock_flow = ak.stock_individual_fund_flow_rank()
                if stock_flow is not None and len(stock_flow) > 0:
                    for _, row in stock_flow.head(100).iterrows():
                        symbol = row.get('代码', '')
                        if not symbol:
                            continue
                        fund_flow = FundFlow(
                            symbol=symbol,
                            timestamp=datetime.now(),
                            main_inflow=float(row.get('主力净流入', 0) or 0),
                            main_buy=float(row.get('主力买入', 0) or 0),
                            main_sell=float(row.get('主力卖出', 0) or 0),
                            super_large_inflow=float(row.get('超大单净流入', 0) or 0),
                            large_inflow=float(row.get('大单净流入', 0) or 0),
                            medium_inflow=float(row.get('中单净流入', 0) or 0),
                            small_inflow=float(row.get('小单净流入', 0) or 0)
                        )
                        self.cache.update_fund_flow(fund_flow)
                        await self._notify_subscribers(f"fundflow_{symbol}", fund_flow)
                await self._notify_subscribers("fundflow_all", self.cache.fund_flow_cache)
            except Exception as e:
                logger.error(f"资金流向数据更新失败: {e}")
            await asyncio.sleep(5)
    
    async def _sentiment_loop(self):
        """市场情绪数据循环"""
        while self.is_running:
            try:
                sentiment = await self._calculate_market_sentiment()
                self.cache.sentiment_cache = sentiment
                await self._notify_subscribers("sentiment", sentiment)
            except Exception as e:
                logger.error(f"情绪数据更新失败: {e}")
            await asyncio.sleep(10)
    
    async def _calculate_market_sentiment(self) -> MarketSentiment:
        """计算市场情绪指标"""
        tick_data = self.cache.tick_cache
        if not tick_data:
            return MarketSentiment()
        
        up_count = sum(1 for t in tick_data.values() if t.change_pct > 0)
        down_count = sum(1 for t in tick_data.values() if t.change_pct < 0)
        limit_up_count = sum(1 for t in tick_data.values() if t.change_pct >= 0.097)
        limit_down_count = sum(1 for t in tick_data.values() if t.change_pct <= -0.097)
        
        sentiment_index = (up_count / (up_count + down_count)) * 100 if (up_count + down_count) > 0 else 50
        
        if sentiment_index >= 80:
            sentiment_label = "extreme_greed"
        elif sentiment_index >= 65:
            sentiment_label = "greed"
        elif sentiment_index >= 45:
            sentiment_label = "neutral"
        elif sentiment_index >= 20:
            sentiment_label = "fear"
        else:
            sentiment_label = "extreme_fear"
        
        return MarketSentiment(
            timestamp=datetime.now(),
            up_count=up_count,
            down_count=down_count,
            limit_up_count=limit_up_count,
            limit_down_count=limit_down_count,
            sentiment_index=sentiment_index,
            sentiment_label=sentiment_label
        )
    
    def subscribe(self, event: str, callback: Callable):
        self.subscribers[event].append(callback)
    
    async def _notify_subscribers(self, event: str, data: Any):
        for callback in self.subscribers.get(event, []):
            try:
                if asyncio.iscoroutinefunction(callback):
                    asyncio.create_task(callback(data))
                else:
                    callback(data)
            except Exception as e:
                logger.error(f"通知订阅者失败: {e}")
    
    def add_to_watchlist(self, symbol: str):
        self.watch_list.add(symbol)


class YouziTracker:
    """游资席位追踪器"""
    
    def __init__(self):
        self.seats_data = TOP_YOUZI_SEATS
        self.dragon_tiger_history: Dict[str, List[DragonTigerData]] = defaultdict(list)
    
    async def fetch_dragon_tiger(self, trade_date: Optional[str] = None):
        """获取龙虎榜数据"""
        try:
            if trade_date is None:
                trade_date = datetime.now().strftime("%Y%m%d")
            df = ak.stock_lhb_detail_daily_sina()
            dragon_tiger_list = []
            for _, row in df.iterrows():
                symbol = row.get('代码', '')
                buy_seats = [{"name": row.get('买入营业部', ''), "amount": 0}]
                sell_seats = [{"name": row.get('卖出营业部', ''), "amount": 0}]
                detected_youzi = self._detect_youzi(buy_seats + sell_seats)
                
                dt_data = DragonTigerData(
                    symbol=symbol,
                    trade_date=datetime.strptime(trade_date, "%Y%m%d").date(),
                    reason=row.get('上榜原因', ''),
                    buy_amount=float(row.get('买入金额', 0) or 0),
                    sell_amount=float(row.get('卖出金额', 0) or 0),
                    net_amount=float(row.get('净额', 0) or 0),
                    buy_seats=buy_seats,
                    sell_seats=sell_seats,
                    youzi_detected=detected_youzi
                )
                dragon_tiger_list.append(dt_data)
                self.dragon_tiger_history[symbol].append(dt_data)
            return dragon_tiger_list
        except Exception as e:
            logger.error(f"获取龙虎榜数据失败: {e}")
            return []
    
    def _detect_youzi(self, seats: List[Dict[str, Any]]) -> List[str]:
        detected = []
        seat_names = [s['name'] for s in seats]
        for youzi_name, youzi_info in self.seats_data.items():
            for seat in youzi_info['seats']:
                if any(seat in name for name in seat_names):
                    detected.append(youzi_name)
                    break
        return detected


# 全局实例
_data_monitor: Optional[MarketDataCollector] = None

async def get_data_monitor() -> MarketDataCollector:
    global _data_monitor
    if _data_monitor is None:
        _data_monitor = MarketDataCollector()
        await _data_monitor.initialize()
    return _data_monitor
