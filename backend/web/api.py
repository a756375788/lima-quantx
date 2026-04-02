# ============================================
# 猎马QuantX - Web API服务
# ============================================
"""
FastAPI Web服务
提供RESTful API和WebSocket实时数据推送
"""

import asyncio
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from config.settings import config, SystemConfig
from core.models import (
    TickData, Order, Position, Account, TradingSignal, 
    MarketSentiment, RiskAlert, User, UserLevel, BacktestResult
)
from core.data_engine import get_data_monitor, MarketDataCollector
from core.ai_engine import get_ai_engine, AIDecisionEngine
from trading.executor import get_trade_executor, TradeExecutor
from risk.manager import get_risk_manager, RiskManager

import logging
logger = logging.getLogger(__name__)


# ============ Pydantic模型 ============

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    token: str
    user: Dict[str, Any]

class SignalRequest(BaseModel):
    symbol: str
    strategy: Optional[str] = None

class OrderRequest(BaseModel):
    symbol: str
    side: str
    price: float
    volume: int

class RiskSettings(BaseModel):
    max_single_position: float
    max_total_position: float
    stop_loss_pct: float
    stop_profit_pct: float


# ============ 全局实例 ============

security = HTTPBearer()

# 存储WebSocket连接
active_connections: List[WebSocket] = []


# ============ 生命周期管理 ============

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动
    logger.info("=" * 50)
    logger.info(f"启动 {config.system.app_name} v{config.system.app_version}")
    logger.info("=" * 50)
    
    # 初始化各个模块
    try:
        data_monitor = await get_data_monitor()
        asyncio.create_task(data_monitor.start())
        logger.info("数据监控引擎已启动")
    except Exception as e:
        logger.error(f"数据监控引擎启动失败: {e}")
    
    try:
        trade_executor = await get_trade_executor()
        await trade_executor.start()
        logger.info("交易执行引擎已启动")
    except Exception as e:
        logger.error(f"交易执行引擎启动失败: {e}")
    
    try:
        risk_manager = get_risk_manager()
        await risk_manager.start()
        logger.info("风控系统已启动")
    except Exception as e:
        logger.error(f"风控系统启动失败: {e}")
    
    logger.info("所有系统启动完成")
    
    yield
    
    # 关闭
    logger.info("正在关闭系统...")
    
    try:
        data_monitor = await get_data_monitor()
        await data_monitor.stop()
    except:
        pass
    
    try:
        trade_executor = await get_trade_executor()
        await trade_executor.stop()
    except:
        pass
    
    try:
        risk_manager = get_risk_manager()
        await risk_manager.stop()
    except:
        pass
    
    logger.info("系统已关闭")


# ============ 创建FastAPI应用 ============

app = FastAPI(
    title=config.system.app_name,
    version=config.system.app_version,
    description="AI量化打板交易系统",
    lifespan=lifespan
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ 认证相关 ============

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """获取当前用户"""
    # 简化处理，实际应该验证JWT token
    return {"user_id": "default", "level": UserLevel.PRO}


# ============ API路由 ============

@app.get("/")
async def root():
    """根路径"""
    return {
        "name": config.system.app_name,
        "version": config.system.app_version,
        "status": "running"
    }


@app.get("/api/v1/market/ticks")
async def get_ticks(symbols: Optional[str] = None):
    """获取实时行情"""
    data_monitor = await get_data_monitor()
    
    if symbols:
        symbol_list = symbols.split(",")
        result = {}
        for symbol in symbol_list:
            tick = data_monitor.cache.get_tick(symbol)
            if tick:
                result[symbol] = tick.model_dump()
        return result
    else:
        return {k: v.model_dump() for k, v in data_monitor.cache.tick_cache.items()}


@app.get("/api/v1/market/sentiment")
async def get_sentiment():
    """获取市场情绪"""
    data_monitor = await get_data_monitor()
    sentiment = data_monitor.cache.sentiment_cache
    if sentiment:
        return sentiment.model_dump()
    return {}


@app.get("/api/v1/market/fundflow")
async def get_fund_flow(limit: int = Query(default=20, le=100)):
    """获取资金流向排名"""
    data_monitor = await get_data_monitor()
    
    # 按主力净流入排序
    sorted_flows = sorted(
        data_monitor.cache.fund_flow_cache.values(),
        key=lambda x: x.main_inflow,
        reverse=True
    )[:limit]
    
    return {
        "inflow_rank": [f.model_dump() for f in sorted_flows if f.main_inflow > 0],
        "outflow_rank": [f.model_dump() for f in sorted_flows if f.main_inflow < 0][:limit]
    }


@app.get("/api/v1/trading/positions")
async def get_positions():
    """获取持仓"""
    trade_executor = await get_trade_executor()
    positions = trade_executor.position_manager.get_all_positions()
    return [p.model_dump() for p in positions]


@app.get("/api/v1/trading/account")
async def get_account():
    """获取账户信息"""
    trade_executor = await get_trade_executor()
    return trade_executor.account.model_dump()


@app.get("/api/v1/trading/orders")
async def get_orders(status: Optional[str] = None):
    """获取订单"""
    trade_executor = await get_trade_executor()
    
    if status == "filled":
        orders = list(trade_executor.order_manager.filled_orders.values())
    elif status == "pending":
        orders = list(trade_executor.order_manager.pending_orders.values())
    else:
        orders = list(trade_executor.order_manager.orders.values())
    
    return [o.model_dump() for o in orders]


@app.post("/api/v1/trading/orders")
async def create_order(request: OrderRequest):
    """创建订单"""
    trade_executor = await get_trade_executor()
    
    from core.models import Order, OrderSide, OrderType
    
    order = Order(
        user_id="default",
        symbol=request.symbol,
        side=OrderSide(request.side),
        order_type=OrderType.LIMIT,
        price=request.price,
        volume=request.volume
    )
    
    success = await trade_executor.order_manager.submit_order(order)
    
    if success:
        return {"success": True, "order": order.model_dump()}
    else:
        raise HTTPException(status_code=400, detail="订单提交失败")


@app.delete("/api/v1/trading/orders/{order_id}")
async def cancel_order(order_id: str):
    """撤单"""
    trade_executor = await get_trade_executor()
    success = await trade_executor.order_manager.cancel_order(order_id)
    
    if success:
        return {"success": True}
    else:
        raise HTTPException(status_code=400, detail="撤单失败")


@app.get("/api/v1/ai/signals")
async def get_signals(symbol: Optional[str] = None):
    """获取AI信号"""
    ai_engine = get_ai_engine()
    
    if symbol:
        signal = ai_engine.active_signals.get(symbol)
        if signal:
            return [signal.model_dump()]
        return []
    else:
        return [s.model_dump() for s in ai_engine.active_signals.values()]


@app.post("/api/v1/ai/analyze")
async def analyze_stock(request: SignalRequest):
    """分析股票"""
    data_monitor = await get_data_monitor()
    ai_engine = get_ai_engine()
    
    tick = data_monitor.cache.get_tick(request.symbol)
    if not tick:
        raise HTTPException(status_code=404, detail="股票不存在")
    
    signal = ai_engine.generate_signal(tick)
    
    if signal:
        return {"has_signal": True, "signal": signal.model_dump()}
    else:
        return {"has_signal": False}


@app.get("/api/v1/risk/alerts")
async def get_risk_alerts(level: Optional[str] = None, limit: int = 50):
    """获取风险预警"""
    risk_manager = get_risk_manager()
    alerts = risk_manager.alert_system.get_alerts(level=level, limit=limit)
    return [a.model_dump() for a in alerts]


@app.get("/api/v1/risk/stats")
async def get_risk_stats():
    """获取风控统计"""
    risk_manager = get_risk_manager()
    return risk_manager.get_risk_stats()


@app.post("/api/v1/risk/settings")
async def update_risk_settings(settings: RiskSettings):
    """更新风控设置"""
    config.risk.max_single_position = settings.max_single_position
    config.risk.max_total_position = settings.max_total_position
    config.risk.stop_loss_pct = settings.stop_loss_pct
    config.risk.stop_profit_pct = settings.stop_profit_pct
    
    return {"success": True}


@app.post("/api/v1/trading/emergency/liquidate")
async def emergency_liquidate(symbol: Optional[str] = None):
    """紧急清仓"""
    trade_executor = await get_trade_executor()
    await trade_executor.emergency_liquidate(symbol)
    return {"success": True, "message": f"紧急清仓执行完成: {symbol or '全部持仓'}"}


@app.get("/api/v1/system/stats")
async def get_system_stats():
    """获取系统统计"""
    data_monitor = await get_data_monitor()
    trade_executor = await get_trade_executor()
    risk_manager = get_risk_manager()
    
    return {
        "market": {
            "monitored_stocks": len(data_monitor.watch_list),
            "total_stocks": len(data_monitor.stock_info),
            "tick_cache_size": len(data_monitor.cache.tick_cache)
        },
        "trading": trade_executor.get_execution_stats(),
        "risk": risk_manager.get_risk_stats()
    }


# ============ WebSocket ============

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket连接"""
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        # 发送初始数据
        data_monitor = await get_data_monitor()
        
        await websocket.send_json({
            "type": "connected",
            "message": f"欢迎使用 {config.system.app_name}"
        })
        
        # 订阅数据更新
        async def on_tick_update(data):
            try:
                await websocket.send_json({
                    "type": "tick_update",
                    "data": {k: v.model_dump() for k, v in list(data.items())[:10]}
                })
            except:
                pass
        
        async def on_sentiment_update(data):
            try:
                await websocket.send_json({
                    "type": "sentiment_update",
                    "data": data.model_dump()
                })
            except:
                pass
        
        data_monitor.subscribe("tick_all", on_tick_update)
        data_monitor.subscribe("sentiment", on_sentiment_update)
        
        # 保持连接
        while True:
            message = await websocket.receive_text()
            # 处理客户端消息
            try:
                msg_data = json.loads(message)
                action = msg_data.get("action")
                
                if action == "subscribe_symbol":
                    symbol = msg_data.get("symbol")
                    data_monitor.add_to_watchlist(symbol)
                    await websocket.send_json({
                        "type": "subscribed",
                        "symbol": symbol
                    })
                
                elif action == "ping":
                    await websocket.send_json({"type": "pong"})
            
            except Exception as e:
                logger.error(f"WebSocket消息处理失败: {e}")
    
    except WebSocketDisconnect:
        active_connections.remove(websocket)
        logger.info("WebSocket连接断开")
    except Exception as e:
        logger.error(f"WebSocket错误: {e}")
        if websocket in active_connections:
            active_connections.remove(websocket)


# ============ 启动服务 ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "web.api:app",
        host=config.system.api_host,
        port=config.system.api_port,
        reload=config.system.debug
    )
