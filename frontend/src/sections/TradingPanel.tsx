// ============================================
// 猎马QuantX - 交易面板组件
// ============================================

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { 
  Dialog, 
  DialogContent, 
  DialogDescription, 
  DialogHeader, 
  DialogTitle, 
  DialogTrigger 
} from '@/components/ui/dialog';
import { AlertTriangle, DollarSign, Package, History, TrendingUp, TrendingDown } from 'lucide-react';

interface Position {
  symbol: string;
  volume: number;
  available_volume: number;
  avg_cost: number;
  current_price: number;
  market_value: number;
  profit_loss: number;
  profit_loss_pct: number;
}

interface Order {
  order_id: string;
  symbol: string;
  side: 'buy' | 'sell';
  price: number;
  volume: number;
  filled_volume: number;
  status: string;
  created_at: string;
}

export default function TradingPanel() {
  const [positions, setPositions] = useState<Position[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [account, setAccount] = useState<any>({});
  const [orderForm, setOrderForm] = useState({ symbol: '', price: '', volume: '' });
  const [showEmergencyDialog, setShowEmergencyDialog] = useState(false);

  useEffect(() => {
    fetchPositions();
    fetchOrders();
    fetchAccount();
    
    const interval = setInterval(() => {
      fetchPositions();
      fetchOrders();
      fetchAccount();
    }, 5000);
    
    return () => clearInterval(interval);
  }, []);

  const fetchPositions = async () => {
    try {
      const response = await fetch('/api/v1/trading/positions');
      const data = await response.json();
      setPositions(data);
    } catch (e) {
      console.error('获取持仓失败:', e);
    }
  };

  const fetchOrders = async () => {
    try {
      const response = await fetch('/api/v1/trading/orders');
      const data = await response.json();
      setOrders(data);
    } catch (e) {
      console.error('获取订单失败:', e);
    }
  };

  const fetchAccount = async () => {
    try {
      const response = await fetch('/api/v1/trading/account');
      const data = await response.json();
      setAccount(data);
    } catch (e) {
      console.error('获取账户失败:', e);
    }
  };

  const handleSubmitOrder = async (side: 'buy' | 'sell') => {
    try {
      const response = await fetch('/api/v1/trading/orders', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          symbol: orderForm.symbol,
          side,
          price: parseFloat(orderForm.price),
          volume: parseInt(orderForm.volume)
        })
      });
      
      if (response.ok) {
        setOrderForm({ symbol: '', price: '', volume: '' });
        fetchOrders();
      }
    } catch (e) {
      console.error('下单失败:', e);
    }
  };

  const handleCancelOrder = async (orderId: string) => {
    try {
      await fetch(`/api/v1/trading/orders/${orderId}`, { method: 'DELETE' });
      fetchOrders();
    } catch (e) {
      console.error('撤单失败:', e);
    }
  };

  const handleEmergencyLiquidate = async () => {
    try {
      await fetch('/api/v1/trading/emergency/liquidate', { method: 'POST' });
      setShowEmergencyDialog(false);
      fetchPositions();
    } catch (e) {
      console.error('清仓失败:', e);
    }
  };

  const formatNumber = (num: number) => {
    if (!num) return '0';
    if (num >= 1e8) return (num / 1e8).toFixed(2) + '亿';
    if (num >= 1e4) return (num / 1e4).toFixed(2) + '万';
    return num.toFixed(2);
  };

  return (
    <div className="space-y-4">
      {/* 账户概览 */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">总资产</p>
            <p className="text-xl font-bold">{formatNumber(account.total_assets || 0)}</p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">可用资金</p>
            <p className="text-xl font-bold text-emerald-400">{formatNumber(account.available_cash || 0)}</p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">持仓市值</p>
            <p className="text-xl font-bold text-blue-400">{formatNumber(account.market_value || 0)}</p>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/50 border-slate-800">
          <CardContent className="p-4">
            <p className="text-sm text-slate-400">当日盈亏</p>
            <p className={`text-xl font-bold ${(account.daily_profit_loss || 0) >= 0 ? 'text-red-400' : 'text-emerald-400'}`}>
              {(account.daily_profit_loss || 0) >= 0 ? '+' : ''}{formatNumber(account.daily_profit_loss || 0)}
            </p>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="positions" className="space-y-4">
        <TabsList className="bg-slate-900/50 border border-slate-800">
          <TabsTrigger value="positions">
            <Package className="w-4 h-4 mr-2" />
            持仓
          </TabsTrigger>
          <TabsTrigger value="orders">
            <History className="w-4 h-4 mr-2" />
            订单
          </TabsTrigger>
          <TabsTrigger value="trade">
            <DollarSign className="w-4 h-4 mr-2" />
            交易
          </TabsTrigger>
        </TabsList>

        <TabsContent value="positions">
          <Card className="bg-slate-900/50 border-slate-800">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-lg">当前持仓</CardTitle>
              <Dialog open={showEmergencyDialog} onOpenChange={setShowEmergencyDialog}>
                <DialogTrigger asChild>
                  <Button variant="destructive" size="sm">
                    <AlertTriangle className="w-4 h-4 mr-2" />
                    紧急清仓
                  </Button>
                </DialogTrigger>
                <DialogContent className="bg-slate-900 border-slate-800">
                  <DialogHeader>
                    <DialogTitle className="text-red-400">确认紧急清仓?</DialogTitle>
                    <DialogDescription>
                      此操作将立即卖出所有持仓，不可撤销！
                    </DialogDescription>
                  </DialogHeader>
                  <div className="flex gap-2 mt-4">
                    <Button variant="outline" onClick={() => setShowEmergencyDialog(false)}>取消</Button>
                    <Button variant="destructive" onClick={handleEmergencyLiquidate}>确认清仓</Button>
                  </div>
                </DialogContent>
              </Dialog>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow className="border-slate-800">
                    <TableHead className="text-slate-400">代码</TableHead>
                    <TableHead className="text-slate-400">持仓量</TableHead>
                    <TableHead className="text-slate-400">可用</TableHead>
                    <TableHead className="text-slate-400">成本价</TableHead>
                    <TableHead className="text-slate-400">现价</TableHead>
                    <TableHead className="text-slate-400">市值</TableHead>
                    <TableHead className="text-slate-400">盈亏</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {positions.map((pos) => (
                    <TableRow key={pos.symbol} className="border-slate-800">
                      <TableCell className="font-medium">{pos.symbol}</TableCell>
                      <TableCell>{pos.volume}</TableCell>
                      <TableCell>{pos.available_volume}</TableCell>
                      <TableCell>{pos.avg_cost.toFixed(2)}</TableCell>
                      <TableCell>{pos.current_price.toFixed(2)}</TableCell>
                      <TableCell>{formatNumber(pos.market_value)}</TableCell>
                      <TableCell className={pos.profit_loss >= 0 ? 'text-red-400' : 'text-emerald-400'}>
                        {pos.profit_loss >= 0 ? '+' : ''}{formatNumber(pos.profit_loss)}
                        <span className="text-xs ml-1">({pos.profit_loss_pct >= 0 ? '+' : ''}{(pos.profit_loss_pct * 100).toFixed(2)}%)</span>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="orders">
          <Card className="bg-slate-900/50 border-slate-800">
            <CardHeader>
              <CardTitle className="text-lg">订单记录</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow className="border-slate-800">
                    <TableHead className="text-slate-400">订单ID</TableHead>
                    <TableHead className="text-slate-400">代码</TableHead>
                    <TableHead className="text-slate-400">方向</TableHead>
                    <TableHead className="text-slate-400">价格</TableHead>
                    <TableHead className="text-slate-400">数量</TableHead>
                    <TableHead className="text-slate-400">成交</TableHead>
                    <TableHead className="text-slate-400">状态</TableHead>
                    <TableHead className="text-slate-400">操作</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {orders.map((order) => (
                    <TableRow key={order.order_id} className="border-slate-800">
                      <TableCell className="font-mono text-xs">{order.order_id.slice(0, 8)}</TableCell>
                      <TableCell>{order.symbol}</TableCell>
                      <TableCell>
                        <Badge variant="outline" className={order.side === 'buy' ? 'border-red-500 text-red-400' : 'border-emerald-500 text-emerald-400'}>
                          {order.side === 'buy' ? '买入' : '卖出'}
                        </Badge>
                      </TableCell>
                      <TableCell>{order.price.toFixed(2)}</TableCell>
                      <TableCell>{order.volume}</TableCell>
                      <TableCell>{order.filled_volume}</TableCell>
                      <TableCell>
                        <Badge variant="outline" className={
                          order.status === 'filled' ? 'border-emerald-500 text-emerald-400' :
                          order.status === 'pending' ? 'border-yellow-500 text-yellow-400' :
                          'border-slate-500 text-slate-400'
                        }>
                          {order.status}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        {order.status === 'pending' && (
                          <Button 
                            variant="ghost" 
                            size="sm" 
                            onClick={() => handleCancelOrder(order.order_id)}
                          >
                            撤单
                          </Button>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="trade">
          <Card className="bg-slate-900/50 border-slate-800">
            <CardHeader>
              <CardTitle className="text-lg">手动交易</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-3 gap-4">
                <div className="space-y-2">
                  <Label>股票代码</Label>
                  <Input 
                    placeholder="输入代码"
                    value={orderForm.symbol}
                    onChange={(e) => setOrderForm({...orderForm, symbol: e.target.value})}
                    className="bg-slate-800 border-slate-700"
                  />
                </div>
                <div className="space-y-2">
                  <Label>委托价格</Label>
                  <Input 
                    type="number"
                    placeholder="输入价格"
                    value={orderForm.price}
                    onChange={(e) => setOrderForm({...orderForm, price: e.target.value})}
                    className="bg-slate-800 border-slate-700"
                  />
                </div>
                <div className="space-y-2">
                  <Label>委托数量</Label>
                  <Input 
                    type="number"
                    placeholder="输入数量"
                    value={orderForm.volume}
                    onChange={(e) => setOrderForm({...orderForm, volume: e.target.value})}
                    className="bg-slate-800 border-slate-700"
                  />
                </div>
              </div>
              <div className="flex gap-4">
                <Button 
                  className="flex-1 bg-red-600 hover:bg-red-700"
                  onClick={() => handleSubmitOrder('buy')}
                >
                  <TrendingUp className="w-4 h-4 mr-2" />
                  买入
                </Button>
                <Button 
                  className="flex-1 bg-emerald-600 hover:bg-emerald-700"
                  onClick={() => handleSubmitOrder('sell')}
                >
                  <TrendingDown className="w-4 h-4 mr-2" />
                  卖出
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
