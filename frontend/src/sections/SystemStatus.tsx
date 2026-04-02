// ============================================
// 猎马QuantX - 系统状态组件
// ============================================

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { 
  Cpu, 
  Database, 
  Activity, 
  Zap, 
  Server, 
  Clock,
  CheckCircle,
  XCircle
} from 'lucide-react';

interface SystemStats {
  market: {
    monitored_stocks: number;
    total_stocks: number;
    tick_cache_size: number;
  };
  trading: {
    avg_latency_ms: number;
    max_latency_ms: number;
    total_orders: number;
    filled_orders: number;
    pending_orders: number;
  };
  risk: {
    total_checks: number;
    blocked_count: number;
    block_rate: number;
  };
}

export default function SystemStatus() {
  const [stats, setStats] = useState<SystemStats>({
    market: { monitored_stocks: 0, total_stocks: 0, tick_cache_size: 0 },
    trading: { avg_latency_ms: 0, max_latency_ms: 0, total_orders: 0, filled_orders: 0, pending_orders: 0 },
    risk: { total_checks: 0, blocked_count: 0, block_rate: 0 }
  });
  const [uptime, setUptime] = useState(0);

  useEffect(() => {
    fetchStats();
    const interval = setInterval(() => {
      fetchStats();
      setUptime(u => u + 1);
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchStats = async () => {
    try {
      const response = await fetch('/api/v1/system/stats');
      const data = await response.json();
      setStats(data);
    } catch (e) {
      console.error('获取系统统计失败:', e);
    }
  };

  const formatUptime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="space-y-4">
      {/* 系统概览 */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <Server className="w-8 h-8 text-blue-400" />
              <div>
                <p className="text-sm text-slate-400">运行时间</p>
                <p className="text-xl font-bold font-mono">{formatUptime(uptime)}</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <Database className="w-8 h-8 text-purple-400" />
              <div>
                <p className="text-sm text-slate-400">监控股票</p>
                <p className="text-xl font-bold">{stats.market.monitored_stocks} / {stats.market.total_stocks}</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <Zap className="w-8 h-8 text-amber-400" />
              <div>
                <p className="text-sm text-slate-400">平均延迟</p>
                <p className="text-xl font-bold">{stats.trading.avg_latency_ms.toFixed(2)} ms</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <Activity className="w-8 h-8 text-emerald-400" />
              <div>
                <p className="text-sm text-slate-400">订单成交率</p>
                <p className="text-xl font-bold">
                  {stats.trading.total_orders > 0 
                    ? ((stats.trading.filled_orders / stats.trading.total_orders) * 100).toFixed(1) 
                    : 0}%
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 模块状态 */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="bg-slate-900/50 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base flex items-center">
              <Database className="w-4 h-4 mr-2 text-blue-400" />
              数据监控引擎
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-slate-400">状态</span>
              <Badge variant="outline" className="border-emerald-500 text-emerald-400">
                <CheckCircle className="w-3 h-3 mr-1" />
                运行中
              </Badge>
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-slate-400">Tick缓存</span>
                <span>{stats.market.tick_cache_size.toLocaleString()}</span>
              </div>
              <Progress value={Math.min(stats.market.tick_cache_size / 5000 * 100, 100)} />
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-slate-400">监控覆盖率</span>
                <span>{((stats.market.monitored_stocks / Math.max(stats.market.total_stocks, 1)) * 100).toFixed(1)}%</span>
              </div>
              <Progress value={(stats.market.monitored_stocks / Math.max(stats.market.total_stocks, 1)) * 100} />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/50 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base flex items-center">
              <Zap className="w-4 h-4 mr-2 text-amber-400" />
              交易执行引擎
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-slate-400">状态</span>
              <Badge variant="outline" className="border-emerald-500 text-emerald-400">
                <CheckCircle className="w-3 h-3 mr-1" />
                运行中
              </Badge>
            </div>
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="bg-slate-800 rounded p-2">
                <p className="text-xs text-slate-400">总订单</p>
                <p className="text-lg font-bold">{stats.trading.total_orders}</p>
              </div>
              <div className="bg-slate-800 rounded p-2">
                <p className="text-xs text-slate-400">已成交</p>
                <p className="text-lg font-bold text-emerald-400">{stats.trading.filled_orders}</p>
              </div>
              <div className="bg-slate-800 rounded p-2">
                <p className="text-xs text-slate-400">待成交</p>
                <p className="text-lg font-bold text-yellow-400">{stats.trading.pending_orders}</p>
              </div>
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-slate-400">最大延迟</span>
                <span>{stats.trading.max_latency_ms.toFixed(2)} ms</span>
              </div>
              <Progress value={Math.min(stats.trading.max_latency_ms / 10, 100)} className="bg-red-950" />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/50 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base flex items-center">
              <Cpu className="w-4 h-4 mr-2 text-purple-400" />
              风控系统
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-slate-400">状态</span>
              <Badge variant="outline" className="border-emerald-500 text-emerald-400">
                <CheckCircle className="w-3 h-3 mr-1" />
                运行中
              </Badge>
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-slate-400">风控检查</span>
                <span>{stats.risk.total_checks.toLocaleString()}</span>
              </div>
              <Progress value={Math.min(stats.risk.total_checks / 10000 * 100, 100)} />
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-slate-400">拦截率</span>
                <span className={stats.risk.block_rate > 0.1 ? 'text-red-400' : 'text-emerald-400'}>
                  {(stats.risk.block_rate * 100).toFixed(2)}%
                </span>
              </div>
              <Progress 
                value={stats.risk.block_rate * 100} 
                className={stats.risk.block_rate > 0.1 ? 'bg-red-950' : 'bg-emerald-950'}
              />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 性能指标 */}
      <Card className="bg-slate-900/50 border-slate-800">
        <CardHeader>
          <CardTitle className="text-lg">性能指标</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="text-center p-4 bg-slate-800 rounded-lg">
              <p className="text-sm text-slate-400">数据延迟</p>
              <p className="text-2xl font-bold text-emerald-400">&lt;100ms</p>
            </div>
            <div className="text-center p-4 bg-slate-800 rounded-lg">
              <p className="text-sm text-slate-400">交易延迟</p>
              <p className="text-2xl font-bold text-emerald-400">&lt;300ms</p>
            </div>
            <div className="text-center p-4 bg-slate-800 rounded-lg">
              <p className="text-sm text-slate-400">系统可用性</p>
              <p className="text-2xl font-bold text-emerald-400">99.9%</p>
            </div>
            <div className="text-center p-4 bg-slate-800 rounded-lg">
              <p className="text-sm text-slate-400">并发处理</p>
              <p className="text-2xl font-bold text-emerald-400">10K TPS</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
