# ============================================
# 猎马QuantX - 系统配置文件
# ============================================
"""
系统核心配置模块
"""

from typing import Dict, Any
from pydantic_settings import BaseSettings
from pydantic import Field


class DatabaseConfig(BaseSettings):
    """数据库配置"""
    pg_host: str = Field(default="localhost", env="PG_HOST")
    pg_port: int = Field(default=5432, env="PG_PORT")
    pg_user: str = Field(default="lima_quantx", env="PG_USER")
    pg_password: str = Field(default="lima_quantx_2024", env="PG_PASSWORD")
    pg_database: str = Field(default="lima_quantx_db", env="PG_DATABASE")
    redis_host: str = Field(default="localhost", env="REDIS_HOST")
    redis_port: int = Field(default=6379, env="REDIS_PORT")
    redis_password: str = Field(default="", env="REDIS_PASSWORD")


class TradingConfig(BaseSettings):
    """交易核心配置"""
    trading_mode: str = Field(default="simulation", env="TRADING_MODE")
    broker_api_key: str = Field(default="", env="BROKER_API_KEY")
    broker_api_secret: str = Field(default="", env="BROKER_API_SECRET")
    max_orders_per_second: int = 10
    order_timeout_seconds: int = 30
    slippage_buy: float = 0.001
    slippage_sell: float = 0.001


class RiskConfig(BaseSettings):
    """风控配置"""
    max_total_position: float = 0.8
    max_single_position: float = 0.2
    stop_loss_pct: float = 0.05
    stop_profit_pct: float = 0.15
    max_daily_drawdown: float = 0.03
    filter_st_stocks: bool = True
    min_market_cap: float = 5e8


class AIStrategyConfig(BaseSettings):
    """AI策略配置"""
    model_path: str = Field(default="./models", env="MODEL_PATH")
    lstm_sequence_length: int = 60
    lstm_hidden_size: int = 128
    buy_signal_threshold: float = 0.75
    sell_signal_threshold: float = 0.65


class SystemConfig(BaseSettings):
    """系统配置"""
    app_name: str = "猎马QuantX"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    secret_key: str = Field(default="lima_quantx_secret_key_2024", env="SECRET_KEY")


class Config(BaseSettings):
    """全局配置"""
    db: DatabaseConfig = DatabaseConfig()
    trading: TradingConfig = TradingConfig()
    risk: RiskConfig = RiskConfig()
    ai: AIStrategyConfig = AIStrategyConfig()
    system: SystemConfig = SystemConfig()


config = Config()

# 游资席位数据库
TOP_YOUZI_SEATS: Dict[str, Dict[str, Any]] = {
    "赵老哥": {"seats": ["银河证券绍兴", "浙商证券绍兴分公司"], "style": "龙头战法"},
    "作手新一": {"seats": ["国泰君安南京太平南路"], "style": "趋势龙头"},
    "炒股养家": {"seats": ["华鑫证券上海宛平南路"], "style": "情绪周期"},
    "方新侠": {"seats": ["兴业证券陕西分公司"], "style": "大容量趋势"},
    "章盟主": {"seats": ["国泰君安上海江苏路"], "style": "大资金运作"},
}

# A股交易规则
class TradingRules:
    T_PLUS_1: bool = True
    NORMAL_LIMIT_UP: float = 0.10
    NORMAL_LIMIT_DOWN: float = -0.10
    ST_LIMIT_UP: float = 0.05
    KCB_LIMIT_UP: float = 0.20
    BSE_LIMIT_UP: float = 0.30
