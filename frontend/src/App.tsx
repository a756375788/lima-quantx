// ============================================
// 猎马QuantX - 前端主应用
// ============================================

import { useState, useEffect } from 'react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { 
  TrendingUp, 
  TrendingDown, 
  Activity, 
  DollarSign, 
  Shield, 
  Brain,
  BarChart3,
  AlertTriangle,
  Zap
} from 'lucide-react';

import MarketMonitor from './sections/MarketMonitor';
import TradingPanel from './sections/TradingPanel';
import AISignals from './sections/AISignals';
import RiskControl from './sections/RiskControl';
import FundFlow from './sections/FundFlow';
import SystemStatus from './sections/SystemStatus';
import { useWebSocket } from './hooks/useWebSocket';
import { useMarketData } from './hooks/useMarketData';

function App() {
  const [activeTab, setActiveTab] = useState('market');
  const [systemStatus, setSystemStatus] = useState<'online' | 'offline'>('offline');
  
  const { connected, lastMessage } = useWebSocket('ws://localhost:8000/ws');
  const { sentiment, tickData, fundFlow } = useMarketData();

  useEffect(() => {
    setSystemStatus(connected ? 'online' : 'offline');
  }, [connected]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* 顶部导航栏 */}
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-xl sticky top-0 z-50">
        <div className="container mx-auto px-4 py-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-br from-amber-500 to-orange-600 rounded-xl flex items-center justify-center">
                <Zap className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold bg-gradient-to-r from-amber-400 to-orange-500 bg-clip-text text-transparent">
                  猎马QuantX
                </h1>
                <p className="text-xs text-slate-400">AI量化打板交易系统</p>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              {/* 系统状态 */}
              <div className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${systemStatus === 'online' ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`} />
                <span className="text-sm text-slate-400">
                  {systemStatus === 'online' ? '系统在线' : '系统离线'}
                </span>
              </div>
              
              {/* 市场情绪 */}
              {sentiment && (
                <Badge 
                  variant="outline" 
                  className={`${
                    sentiment.sentiment_label === 'extreme_greed' ? 'border-red-500 text-red-400' :
                    sentiment.sentiment_label === 'greed' ? 'border-orange-500 text-orange-400' :
                    sentiment.sentiment_label === 'neutral' ? 'border-blue-500 text-blue-400' :
                    sentiment.sentiment_label === 'fear' ? 'border-yellow-500 text-yellow-400' :
                    'border-purple-500 text-purple-400'
                  }`}
                >
                  情绪: {sentiment.sentiment_index.toFixed(1)}
                </Badge>
              )}
              
              {/* 交易模式 */}
              <Badge variant="outline" className="border-emerald-500 text-emerald-400">
                模拟交易
              </Badge>
            </div>
          </div>
        </div>
      </header>

      {/* 主要内容区 */}
      <main className="container mx-auto px-4 py-6">
        {/* 快捷统计卡片 */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          <Card className="bg-slate-900/50 border-slate-800">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-400">涨停家数</p>
                  <p className="text-2xl font-bold text-red-400">
                    {sentiment?.limit_up_count || 0}
                  </p>
                </div>
                <TrendingUp className="w-8 h-8 text-red-400/50" />
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-slate-900/50 border-slate-800">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-400">跌停家数</p>
                  <p className="text-2xl font-bold text-emerald-400">
                    {sentiment?.limit_down_count || 0}
                  </p>
                </div>
                <TrendingDown className="w-8 h-8 text-emerald-400/50" />
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-slate-900/50 border-slate-800">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-400">上涨家数</p>
                  <p className="text-2xl font-bold text-red-400">
                    {sentiment?.up_count || 0}
                  </p>
                </div>
                <Activity className="w-8 h-8 text-red-400/50" />
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-slate-900/50 border-slate-800">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-400">下跌家数</p>
                  <p className="text-2xl font-bold text-slate-400">
                    {sentiment?.down_count || 0}
                  </p>
                </div>
                <BarChart3 className="w-8 h-8 text-slate-400/50" />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* 主标签页 */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
          <TabsList className="bg-slate-900/50 border border-slate-800">
            <TabsTrigger value="market" className="data-[state=active]:bg-slate-800">
              <Activity className="w-4 h-4 mr-2" />
              行情监控
            </TabsTrigger>
            <TabsTrigger value="signals" className="data-[state=active]:bg-slate-800">
              <Brain className="w-4 h-4 mr-2" />
              AI信号
            </TabsTrigger>
            <TabsTrigger value="trading" className="data-[state=active]:bg-slate-800">
              <DollarSign className="w-4 h-4 mr-2" />
              交易面板
            </TabsTrigger>
            <TabsTrigger value="fundflow" className="data-[state=active]:bg-slate-800">
              <TrendingUp className="w-4 h-4 mr-2" />
              资金流向
            </TabsTrigger>
            <TabsTrigger value="risk" className="data-[state=active]:bg-slate-800">
              <Shield className="w-4 h-4 mr-2" />
              风控管理
            </TabsTrigger>
            <TabsTrigger value="system" className="data-[state=active]:bg-slate-800">
              <Zap className="w-4 h-4 mr-2" />
              系统状态
            </TabsTrigger>
          </TabsList>

          <TabsContent value="market" className="space-y-4">
            <MarketMonitor tickData={tickData} sentiment={sentiment} />
          </TabsContent>

          <TabsContent value="signals" className="space-y-4">
            <AISignals />
          </TabsContent>

          <TabsContent value="trading" className="space-y-4">
            <TradingPanel />
          </TabsContent>

          <TabsContent value="fundflow" className="space-y-4">
            <FundFlow fundFlow={fundFlow} />
          </TabsContent>

          <TabsContent value="risk" className="space-y-4">
            <RiskControl />
          </TabsContent>

          <TabsContent value="system" className="space-y-4">
            <SystemStatus />
          </TabsContent>
        </Tabs>
      </main>

      {/* 底部 */}
      <footer className="border-t border-slate-800 mt-12 py-6">
        <div className="container mx-auto px-4 text-center text-sm text-slate-500">
          <p>猎马QuantX v1.0.0 | AI量化打板交易系统</p>
          <p className="mt-1">风险提示：量化交易存在风险，过往业绩不代表未来表现</p>
        </div>
      </footer>
    </div>
  );
}

export default App;
