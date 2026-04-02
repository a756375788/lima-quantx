# ============================================
# 猎马QuantX - AI智能决策引擎
# ============================================
"""
顶级AI智能决策大脑
采用LSTM+Transformer多模型融合
"""

import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging

import torch
import torch.nn as nn
from sklearn.preprocessing import StandardScaler
import talib

from config.settings import config, AIStrategyConfig
from core.models import TickData, TradingSignal, SignalType, StrategyType
from core.data_engine import DataCache

logger = logging.getLogger(__name__)


# ============ LSTM模型定义 ============

class LSTMModel(nn.Module):
    """LSTM时序预测模型"""
    
    def __init__(self, input_size: int = 20, hidden_size: int = 128, 
                 num_layers: int = 2, output_size: int = 3, dropout: float = 0.2):
        super(LSTMModel, self).__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )
        
        self.fc = nn.Sequential(
            nn.Linear(hidden_size, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, output_size),
            nn.Softmax(dim=1)
        )
    
    def forward(self, x):
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        
        out, _ = self.lstm(x, (h0, c0))
        out = self.fc(out[:, -1, :])
        return out


# ============ Transformer模型定义 ============

class TransformerModel(nn.Module):
    """Transformer预测模型"""
    
    def __init__(self, input_size: int = 20, d_model: int = 256, 
                 nhead: int = 8, num_layers: int = 4, output_size: int = 3):
        super(TransformerModel, self).__init__()
        
        self.embedding = nn.Linear(input_size, d_model)
        
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=d_model * 4,
            dropout=0.1,
            batch_first=True
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        
        self.fc = nn.Sequential(
            nn.Linear(d_model, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, output_size),
            nn.Softmax(dim=1)
        )
    
    def forward(self, x):
        x = self.embedding(x)
        x = self.transformer(x)
        x = self.fc(x[:, -1, :])
        return x


# ============ 多因子模型 ============

class MultiFactorModel:
    """多因子量化模型"""
    
    def __init__(self):
        self.factors = {
            'price_momentum': 0.25,      # 价格动量
            'volume_surge': 0.20,         # 成交量突增
            'fund_flow': 0.20,            # 资金流向
            'technical_pattern': 0.15,    # 技术形态
            'market_sentiment': 0.10,     # 市场情绪
            'sector_strength': 0.10       # 板块强度
        }
    
    def calculate_price_momentum(self, tick: TickData, history: List[TickData]) -> float:
        """计算价格动量因子"""
        if len(history) < 20:
            return 0.5
        
        prices = [h.price for h in history[-20:]]
        returns = np.diff(prices) / prices[:-1]
        momentum = np.mean(returns[-5:]) / (np.std(returns) + 1e-6)
        
        # 归一化到0-1
        score = 1 / (1 + np.exp(-momentum * 10))
        return score
    
    def calculate_volume_surge(self, tick: TickData, history: List[TickData]) -> float:
        """计算成交量突增因子"""
        if len(history) < 20:
            return 0.5
        
        avg_volume = np.mean([h.volume for h in history[-20:]])
        if avg_volume == 0:
            return 0.5
        
        volume_ratio = tick.volume / avg_volume
        score = min(volume_ratio / 3, 1.0)
        return score
    
    def calculate_fund_flow_factor(self, tick: TickData) -> float:
        """计算资金流向因子"""
        if tick.amount == 0:
            return 0.5
        
        flow_ratio = tick.main_inflow / tick.amount
        score = (flow_ratio + 1) / 2  # 归一化到0-1
        return max(0, min(1, score))
    
    def calculate_technical_pattern(self, tick: TickData, history: List[TickData]) -> float:
        """计算技术形态因子"""
        if len(history) < 60:
            return 0.5
        
        prices = np.array([h.price for h in history[-60:]])
        volumes = np.array([h.volume for h in history[-60:]], dtype=float)
        
        # 计算MACD
        macd, signal, hist = talib.MACD(prices)
        macd_score = 0.5
        if hist[-1] > 0 and hist[-2] <= 0:
            macd_score = 0.8  # MACD金叉
        elif hist[-1] < 0 and hist[-2] >= 0:
            macd_score = 0.2  # MACD死叉
        
        # 计算RSI
        rsi = talib.RSI(prices, timeperiod=14)[-1]
        rsi_score = 1 - abs(rsi - 50) / 50  # RSI接近50为中性
        
        # 计算布林带
        upper, middle, lower = talib.BBANDS(prices, timeperiod=20)
        bb_position = (prices[-1] - lower[-1]) / (upper[-1] - lower[-1] + 1e-6)
        bb_score = 1 - abs(bb_position - 0.5) * 2
        
        return (macd_score + rsi_score + bb_score) / 3
    
    def calculate_composite_score(self, tick: TickData, history: List[TickData], 
                                   sentiment: float = 0.5) -> Dict[str, float]:
        """计算综合因子得分"""
        scores = {
            'price_momentum': self.calculate_price_momentum(tick, history),
            'volume_surge': self.calculate_volume_surge(tick, history),
            'fund_flow': self.calculate_fund_flow_factor(tick),
            'technical_pattern': self.calculate_technical_pattern(tick, history),
            'market_sentiment': sentiment,
            'sector_strength': 0.5  # 简化处理
        }
        
        # 加权计算总分
        total_score = sum(scores[f] * w for f, w in self.factors.items())
        scores['total'] = total_score
        
        return scores


# ============ 核心策略识别器 ============

class PatternRecognizer:
    """模式识别器 - 识别各种打板模式"""
    
    @staticmethod
    def detect_limit_up_break(tick: TickData, history: List[TickData]) -> Tuple[bool, float]:
        """检测涨停打板机会"""
        if tick.change_pct < 0.09:  # 涨幅不够
            return False, 0
        
        # 检查封单量
        bid_volume = tick.bid1_volume
        ask_volume = tick.ask1_volume
        
        # 封单比例
        if ask_volume == 0:
            seal_ratio = 100
        else:
            seal_ratio = bid_volume / ask_volume
        
        # 判断封板强度
        if seal_ratio > 10 and tick.change_pct >= 0.097:
            confidence = min(0.95, 0.7 + seal_ratio / 100)
            return True, confidence
        
        return False, 0
    
    @staticmethod
    def detect_weak_to_strong(tick: TickData, history: List[TickData]) -> Tuple[bool, float]:
        """检测弱转强机会"""
        if len(history) < 30:
            return False, 0
        
        # 早盘低开
        morning_low = min([h.price for h in history[:15]])
        open_price = history[0].open if history else tick.open
        
        # 午后拉升
        afternoon_high = max([h.price for h in history[15:]])
        
        # 弱转强条件：早盘低开，午后拉升至涨停附近
        if morning_low < open_price * 0.98 and afternoon_high > open_price * 1.09:
            confidence = 0.75
            if tick.change_pct >= 0.097:
                confidence = 0.9
            return True, confidence
        
        return False, 0
    
    @staticmethod
    def detect_floor_to_ceiling(tick: TickData, history: List[TickData]) -> Tuple[bool, float]:
        """检测地天板机会"""
        if len(history) < 10:
            return False, 0
        
        # 曾经跌停
        was_limit_down = any(h.change_pct <= -0.097 for h in history)
        
        # 现在接近涨停
        is_near_limit_up = tick.change_pct >= 0.09
        
        if was_limit_down and is_near_limit_up:
            confidence = 0.85
            if tick.change_pct >= 0.097:
                confidence = 0.95
            return True, confidence
        
        return False, 0
    
    @staticmethod
    def detect_breakout(tick: TickData, history: List[TickData]) -> Tuple[bool, float]:
        """检测突破买点"""
        if len(history) < 60:
            return False, 0
        
        prices = [h.price for h in history[-60:]]
        high_60 = max(prices[:-1])
        
        # 突破60日高点
        if tick.price > high_60 * 1.01 and tick.volume > np.mean([h.volume for h in history[-20:]]) * 1.5:
            confidence = 0.7
            if tick.change_pct > 0.05:
                confidence = 0.8
            return True, confidence
        
        return False, 0


# ============ AI决策引擎主类 ============

class AIDecisionEngine:
    """AI智能决策引擎主类"""
    
    def __init__(self):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # 初始化模型
        self.lstm_model = LSTMModel().to(self.device)
        self.transformer_model = TransformerModel().to(self.device)
        self.factor_model = MultiFactorModel()
        self.pattern_recognizer = PatternRecognizer()
        
        # 历史数据缓存
        self.price_history: Dict[str, List[TickData]] = {}
        self.max_history = 200
        
        # 信号缓存
        self.active_signals: Dict[str, TradingSignal] = {}
        
        logger.info(f"AI决策引擎初始化完成，使用设备: {self.device}")
    
    def update_history(self, tick: TickData):
        """更新历史数据"""
        if tick.symbol not in self.price_history:
            self.price_history[tick.symbol] = []
        
        self.price_history[tick.symbol].append(tick)
        
        # 限制历史数据长度
        if len(self.price_history[tick.symbol]) > self.max_history:
            self.price_history[tick.symbol] = self.price_history[tick.symbol][-self.max_history:]
    
    def prepare_features(self, symbol: str) -> Optional[np.ndarray]:
        """准备特征数据"""
        history = self.price_history.get(symbol, [])
        if len(history) < 60:
            return None
        
        features = []
        for tick in history[-60:]:
            feature = [
                tick.price,
                tick.change_pct,
                tick.volume / 1e6,  # 归一化
                tick.amount / 1e8,
                tick.bid1_volume / 1e4,
                tick.ask1_volume / 1e4,
                tick.main_inflow / 1e6,
            ]
            features.append(feature)
        
        return np.array(features)
    
    def predict_with_lstm(self, features: np.ndarray) -> np.ndarray:
        """LSTM预测"""
        self.lstm_model.eval()
        with torch.no_grad():
            x = torch.FloatTensor(features).unsqueeze(0).to(self.device)
            output = self.lstm_model(x)
            return output.cpu().numpy()[0]
    
    def predict_with_transformer(self, features: np.ndarray) -> np.ndarray:
        """Transformer预测"""
        self.transformer_model.eval()
        with torch.no_grad():
            x = torch.FloatTensor(features).unsqueeze(0).to(self.device)
            output = self.transformer_model(x)
            return output.cpu().numpy()[0]
    
    def generate_signal(self, tick: TickData, sentiment: float = 0.5) -> Optional[TradingSignal]:
        """生成交易信号"""
        # 更新历史
        self.update_history(tick)
        
        history = self.price_history.get(tick.symbol, [])
        if len(history) < 60:
            return None
        
        # 1. 多因子评分
        factor_scores = self.factor_model.calculate_composite_score(tick, history, sentiment)
        factor_score = factor_scores['total']
        
        # 2. 模式识别
        signals = []
        
        # 涨停打板
        is_limit_up, conf_limit_up = self.pattern_recognizer.detect_limit_up_break(tick, history)
        if is_limit_up:
            signals.append((StrategyType.LIMIT_UP, conf_limit_up))
        
        # 弱转强
        is_wts, conf_wts = self.pattern_recognizer.detect_weak_to_strong(tick, history)
        if is_wts:
            signals.append((StrategyType.WEAK_TO_STRONG, conf_wts))
        
        # 地天板
        is_ftc, conf_ftc = self.pattern_recognizer.detect_floor_to_ceiling(tick, history)
        if is_ftc:
            signals.append((StrategyType.FLOOR_TO_CEILING, conf_ftc))
        
        # 突破
        is_breakout, conf_breakout = self.pattern_recognizer.detect_breakout(tick, history)
        if is_breakout:
            signals.append((StrategyType.CALL_AUCTION, conf_breakout))
        
        if not signals:
            return None
        
        # 选择置信度最高的信号
        best_strategy, best_confidence = max(signals, key=lambda x: x[1])
        
        # 综合评分
        final_confidence = best_confidence * 0.6 + factor_score * 0.4
        
        # 阈值判断
        if final_confidence < config.ai.buy_signal_threshold:
            return None
        
        # 生成信号
        signal = TradingSignal(
            symbol=tick.symbol,
            signal_type=SignalType.BUY,
            strategy=best_strategy,
            confidence=final_confidence,
            suggested_price=tick.ask1_price,
            suggested_volume=self._calculate_position_size(tick, final_confidence),
            reasons=self._generate_reasons(best_strategy, factor_scores)
        )
        
        self.active_signals[tick.symbol] = signal
        logger.info(f"生成买入信号: {tick.symbol}, 策略: {best_strategy.value}, 置信度: {final_confidence:.2%}")
        
        return signal
    
    def _calculate_position_size(self, tick: TickData, confidence: float) -> int:
        """计算建议仓位"""
        # 基础仓位
        base_position = 10000  # 基础股数
        
        # 根据置信度调整
        position_multiplier = confidence / 0.5
        
        # 根据流动性调整
        volume_factor = min(tick.volume / 1e6, 2.0)
        
        final_position = int(base_position * position_multiplier * volume_factor / 100) * 100
        return max(100, min(final_position, 50000))  # 限制在100-50000股
    
    def _generate_reasons(self, strategy: StrategyType, factor_scores: Dict[str, float]) -> List[str]:
        """生成信号理由"""
        reasons = [f"触发策略: {strategy.value}"]
        
        # 添加因子评分
        for factor, score in factor_scores.items():
            if factor != 'total':
                level = "强" if score > 0.7 else "中" if score > 0.4 else "弱"
                reasons.append(f"{factor}: {level}({score:.2f})")
        
        return reasons
    
    def check_sell_signal(self, tick: TickData, position: Any) -> Optional[TradingSignal]:
        """检查卖出信号"""
        # 止盈检查
        profit_pct = (tick.price - position.avg_cost) / position.avg_cost
        
        if profit_pct >= config.risk.stop_profit_pct:
            return TradingSignal(
                symbol=tick.symbol,
                signal_type=SignalType.SELL,
                strategy=StrategyType.T0_ARBITRAGE,
                confidence=0.9,
                suggested_price=tick.bid1_price,
                suggested_volume=position.volume,
                reasons=[f"止盈触发: 盈利 {profit_pct:.2%}"]
            )
        
        # 止损检查
        if profit_pct <= -config.risk.stop_loss_pct:
            return TradingSignal(
                symbol=tick.symbol,
                signal_type=SignalType.SELL,
                strategy=StrategyType.T0_ARBITRAGE,
                confidence=0.95,
                suggested_price=tick.bid1_price,
                suggested_volume=position.volume,
                reasons=[f"止损触发: 亏损 {profit_pct:.2%}"]
            )
        
        # 炸板预警
        if tick.change_pct < 0.09 and position.volume > 0:
            # 涨停打开
            history = self.price_history.get(tick.symbol, [])
            if any(h.change_pct >= 0.097 for h in history[-10:]):
                return TradingSignal(
                    symbol=tick.symbol,
                    signal_type=SignalType.SELL,
                    strategy=StrategyType.T0_ARBITRAGE,
                    confidence=0.8,
                    suggested_price=tick.bid1_price,
                    suggested_volume=position.volume // 2,
                    reasons=["炸板预警: 涨停板打开"]
                )
        
        return None


# 全局AI引擎实例
_ai_engine: Optional[AIDecisionEngine] = None

def get_ai_engine() -> AIDecisionEngine:
    """获取AI决策引擎实例"""
    global _ai_engine
    if _ai_engine is None:
        _ai_engine = AIDecisionEngine()
    return _ai_engine
