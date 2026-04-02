// ============================================
// 猎马QuantX - 风控管理组件
// ============================================

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { Label } from '@/components/ui/label';
import { Shield, AlertTriangle, CheckCircle, XCircle } from 'lucide-react';

interface RiskAlert {
  alert_id: string;
  alert_type: string;
  level: 'low' | 'medium' | 'high' | 'critical';
  title: string;
  message: string;
  symbol?: string;
  created_at: string;
}

interface RiskStats {
  total_checks: number;
  blocked_count: number;
  block_rate: number;
  daily_drawdown: number;
  total_drawdown: number;
  trading_paused: boolean;
}

export default function RiskControl() {
  const [alerts, setAlerts] = useState<RiskAlert[]>([]);
  const [stats, setStats] = useState<RiskStats>({
    total_checks: 0,
    blocked_count: 0,
    block_rate: 0,
    daily_drawdown: 0,
    total_drawdown: 0,
    trading_paused: false
  });
  const [settings, setSettings] = useState({
    max_single_position: 20,
    max_total_position: 80,
    stop_loss_pct: 5,
    stop_profit_pct: 15
  });

  useEffect(() => {
    fetchAlerts();
    fetchStats();
    const interval = setInterval(() => {
      fetchAlerts();
      fetchStats();
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchAlerts = async () => {
    try {
      const response = await fetch('/api/v1/risk/alerts');
      const data = await response.json();
      setAlerts(data);
    } catch (e) {
      console.error('获取预警失败:', e);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await fetch('/api/v1/risk/stats');
      const data = await response.json();
      setStats(data);
    } catch (e) {
      console.error('获取风控统计失败:', e);
    }
  };

  const updateSettings = async () => {
    try {
      await fetch('/api/v1/risk/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          max_single_position: settings.max_single_position / 100,
          max_total_position: settings.max_total_position / 100,
          stop_loss_pct: settings.stop_loss_pct / 100,
          stop_profit_pct: settings.stop_profit_pct / 100
        })
      });
    } catch (e) {
      console.error('更新设置失败:', e);
    }
  };

  const getLevelColor = (level: string) => {
    switch (level) {
      case 'critical': return 'border-red-500 text-red-400';
      case 'high': return 'border-orange-500 text-orange-400';
      case 'medium': return 'border-yellow-500 text-yellow-400';
      default: return 'border-blue-500 text-blue-400';
    }
  };

  return (
    <div className="space-y-4">
      {/* 风控状态 */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">风控检查次数</p>
            <p className="text-2xl font-bold">{stats.total_checks.toLocaleString()}</p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">拦截次数</p>
            <p className="text-2xl font-bold text-orange-400">{stats.blocked_count.toLocaleString()}</p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">拦截率</p>
            <p className="text-2xl font-bold text-yellow-400">{(stats.block_rate * 100).toFixed(2)}%</p>
          </CardContent>
        </Card>
        <Card className={`border ${stats.trading_paused ? 'border-red-500 bg-red-950/20' : 'border-emerald-500 bg-emerald-950/20'}`}>
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">交易状态</p>
            <div className="flex items-center gap-2 mt-1">
              {stats.trading_paused ? (
                <>
                  <XCircle className="w-5 h-5 text-red-400" />
                  <span className="text-lg font-bold text-red-400">已暂停</span>
                </>
              ) : (
                <>
                  <CheckCircle className="w-5 h-5 text-emerald-400" />
                  <span className="text-lg font-bold text-emerald-400">正常</span>
                </>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 风控设置 */}
      <Card className="bg-slate-900/50 border-slate-800">
        <CardHeader>
          <CardTitle className="text-lg flex items-center">
            <Shield className="w-5 h-5 mr-2 text-blue-400" />
            风控参数设置
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <div className="flex justify-between">
                <Label>单票最大仓位 (%)</Label>
                <span className="text-sm text-slate-400">{settings.max_single_position}%</span>
              </div>
              <Slider
                value={[settings.max_single_position]}
                onValueChange={([v]) => setSettings({...settings, max_single_position: v})}
                min={5}
                max={50}
                step={5}
              />
            </div>
            <div className="space-y-2">
              <div className="flex justify-between">
                <Label>总最大仓位 (%)</Label>
                <span className="text-sm text-slate-400">{settings.max_total_position}%</span>
              </div>
              <Slider
                value={[settings.max_total_position]}
                onValueChange={([v]) => setSettings({...settings, max_total_position: v})}
                min={30}
                max={100}
                step={5}
              />
            </div>
            <div className="space-y-2">
              <div className="flex justify-between">
                <Label>止损比例 (%)</Label>
                <span className="text-sm text-slate-400">{settings.stop_loss_pct}%</span>
              </div>
              <Slider
                value={[settings.stop_loss_pct]}
                onValueChange={([v]) => setSettings({...settings, stop_loss_pct: v})}
                min={1}
                max={10}
                step={0.5}
              />
            </div>
            <div className="space-y-2">
              <div className="flex justify-between">
                <Label>止盈比例 (%)</Label>
                <span className="text-sm text-slate-400">{settings.stop_profit_pct}%</span>
              </div>
              <Slider
                value={[settings.stop_profit_pct]}
                onValueChange={([v]) => setSettings({...settings, stop_profit_pct: v})}
                min={5}
                max={30}
                step={1}
              />
            </div>
          </div>
          <Button onClick={updateSettings}>保存设置</Button>
        </CardContent>
      </Card>

      {/* 回撤监控 */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card className="bg-slate-900/50 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base">当日回撤</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-4">
              <div className={`text-3xl font-bold ${stats.daily_drawdown > 0.03 ? 'text-red-400' : 'text-emerald-400'}`}>
                {(stats.daily_drawdown * 100).toFixed(2)}%
              </div>
              <div className="w-full h-3 bg-slate-700 rounded-full overflow-hidden">
                <div 
                  className={`h-full ${stats.daily_drawdown > 0.03 ? 'bg-red-500' : 'bg-emerald-500'}`}
                  style={{ width: `${Math.min(stats.daily_drawdown * 1000, 100)}%` }}
                />
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base">总回撤</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-4">
              <div className={`text-3xl font-bold ${stats.total_drawdown > 0.15 ? 'text-red-400' : 'text-emerald-400'}`}>
                {(stats.total_drawdown * 100).toFixed(2)}%
              </div>
              <div className="w-full h-3 bg-slate-700 rounded-full overflow-hidden">
                <div 
                  className={`h-full ${stats.total_drawdown > 0.15 ? 'bg-red-500' : 'bg-emerald-500'}`}
                  style={{ width: `${Math.min(stats.total_drawdown * 500, 100)}%` }}
                />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 风险预警 */}
      <Card className="bg-slate-900/50 border-slate-800">
        <CardHeader>
          <CardTitle className="text-lg flex items-center">
            <AlertTriangle className="w-5 h-5 mr-2 text-yellow-400" />
            风险预警
          </CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow className="border-slate-800">
                <TableHead className="text-slate-400">时间</TableHead>
                <TableHead className="text-slate-400">级别</TableHead>
                <TableHead className="text-slate-400">类型</TableHead>
                <TableHead className="text-slate-400">标题</TableHead>
                <TableHead className="text-slate-400">内容</TableHead>
                <TableHead className="text-slate-400">股票</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {alerts.map((alert) => (
                <TableRow key={alert.alert_id} className="border-slate-800 hover:bg-slate-800/50">
                  <TableCell className="text-xs">
                    {new Date(alert.created_at).toLocaleTimeString()}
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline" className={getLevelColor(alert.level)}>
                      {alert.level}
                    </Badge>
                  </TableCell>
                  <TableCell>{alert.alert_type}</TableCell>
                  <TableCell className="font-medium">{alert.title}</TableCell>
                  <TableCell className="text-sm text-slate-400">{alert.message}</TableCell>
                  <TableCell>{alert.symbol || '-'}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
