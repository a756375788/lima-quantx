// ============================================
// 猎马QuantX - AI信号组件
// ============================================

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Brain, Zap, TrendingUp, AlertCircle, CheckCircle } from 'lucide-react';

interface Signal {
  signal_id: string;
  symbol: string;
  signal_type: 'buy' | 'sell';
  strategy: string;
  confidence: number;
  suggested_price: number;
  suggested_volume: number;
  reasons: string[];
  generated_at: string;
  is_executed: boolean;
}

export default function AISignals() {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [stats, setStats] = useState({
    total_signals: 0,
    executed_signals: 0,
    avg_confidence: 0,
    win_rate: 0
  });

  useEffect(() => {
    fetchSignals();
    const interval = setInterval(fetchSignals, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchSignals = async () => {
    try {
      const response = await fetch('/api/v1/ai/signals');
      const data = await response.json();
      setSignals(data);
      
      // 计算统计
      if (data.length > 0) {
        const executed = data.filter((s: Signal) => s.is_executed).length;
        const avgConf = data.reduce((sum: number, s: Signal) => sum + s.confidence, 0) / data.length;
        setStats({
          total_signals: data.length,
          executed_signals: executed,
          avg_confidence: avgConf,
          win_rate: 0.75 // 模拟数据
        });
      }
    } catch (e) {
      console.error('获取信号失败:', e);
    }
  };

  const handleExecuteSignal = async (signalId: string) => {
    try {
      await fetch(`/api/v1/ai/signals/${signalId}/execute`, { method: 'POST' });
      fetchSignals();
    } catch (e) {
      console.error('执行信号失败:', e);
    }
  };

  const getStrategyIcon = (strategy: string) => {
    switch (strategy) {
      case 'limit_up': return <Zap className="w-4 h-4" />;
      case 'weak_to_strong': return <TrendingUp className="w-4 h-4" />;
      default: return <Brain className="w-4 h-4" />;
    }
  };

  const getStrategyName = (strategy: string) => {
    const names: Record<string, string> = {
      'limit_up': '涨停打板',
      'weak_to_strong': '弱转强',
      'floor_to_ceiling': '地天板',
      'call_auction': '竞价抢筹',
      't0_arbitrage': 'T+0套利'
    };
    return names[strategy] || strategy;
  };

  return (
    <div className="space-y-4">
      {/* 统计卡片 */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">今日信号</p>
            <p className="text-2xl font-bold">{stats.total_signals}</p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">已执行</p>
            <p className="text-2xl font-bold text-emerald-400">{stats.executed_signals}</p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">平均置信度</p>
            <p className="text-2xl font-bold text-blue-400">{(stats.avg_confidence * 100).toFixed(1)}%</p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">策略胜率</p>
            <p className="text-2xl font-bold text-amber-400">{(stats.win_rate * 100).toFixed(1)}%</p>
          </CardContent>
        </Card>
      </div>

      {/* 信号列表 */}
      <Card className="bg-slate-900/50 border-slate-800">
        <CardHeader>
          <CardTitle className="text-lg flex items-center">
            <Brain className="w-5 h-5 mr-2 text-purple-400" />
            AI交易信号
          </CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow className="border-slate-800">
                <TableHead className="text-slate-400">时间</TableHead>
                <TableHead className="text-slate-400">代码</TableHead>
                <TableHead className="text-slate-400">策略</TableHead>
                <TableHead className="text-slate-400">信号</TableHead>
                <TableHead className="text-slate-400">置信度</TableHead>
                <TableHead className="text-slate-400">建议价格</TableHead>
                <TableHead className="text-slate-400">建议数量</TableHead>
                <TableHead className="text-slate-400">状态</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {signals.map((signal) => (
                <TableRow key={signal.signal_id} className="border-slate-800 hover:bg-slate-800/50">
                  <TableCell className="text-xs">
                    {new Date(signal.generated_at).toLocaleTimeString()}
                  </TableCell>
                  <TableCell className="font-medium">{signal.symbol}</TableCell>
                  <TableCell>
                    <div className="flex items-center gap-1">
                      {getStrategyIcon(signal.strategy)}
                      <span className="text-sm">{getStrategyName(signal.strategy)}</span>
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge 
                      variant="outline" 
                      className={signal.signal_type === 'buy' ? 'border-red-500 text-red-400' : 'border-emerald-500 text-emerald-400'}
                    >
                      {signal.signal_type === 'buy' ? '买入' : '卖出'}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      <div className="w-16 h-2 bg-slate-700 rounded-full overflow-hidden">
                        <div 
                          className={`h-full ${signal.confidence > 0.8 ? 'bg-emerald-500' : signal.confidence > 0.6 ? 'bg-yellow-500' : 'bg-red-500'}`}
                          style={{ width: `${signal.confidence * 100}%` }}
                        />
                      </div>
                      <span className="text-sm">{(signal.confidence * 100).toFixed(1)}%</span>
                    </div>
                  </TableCell>
                  <TableCell>{signal.suggested_price.toFixed(2)}</TableCell>
                  <TableCell>{signal.suggested_volume}</TableCell>
                  <TableCell>
                    {signal.is_executed ? (
                      <Badge variant="outline" className="border-emerald-500 text-emerald-400">
                        <CheckCircle className="w-3 h-3 mr-1" />
                        已执行
                      </Badge>
                    ) : (
                      <Button size="sm" onClick={() => handleExecuteSignal(signal.signal_id)}>
                        执行
                      </Button>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* 策略说明 */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="bg-slate-900/50 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base flex items-center">
              <Zap className="w-4 h-4 mr-2 text-amber-400" />
              涨停打板
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-slate-400">
              监测涨停封单稳定、抛压小的标的，自动排板买入，封单骤减时自动撤单。
            </p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base flex items-center">
              <TrendingUp className="w-4 h-4 mr-2 text-blue-400" />
              弱转强
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-slate-400">
              识别早盘低开/翻绿、午后拉升至涨停的弱转强机会，排除假突破陷阱。
            </p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base flex items-center">
              <AlertCircle className="w-4 h-4 mr-2 text-red-400" />
              炸板预警
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-slate-400">
              实时监测涨停板封单量变动、大单砸盘信号，提前预判炸板风险。
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
