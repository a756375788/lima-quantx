// ============================================
// 猎马QuantX - 行情监控组件
// ============================================

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { TrendingUp, TrendingDown, Search, Star } from 'lucide-react';

interface TickData {
  symbol: string;
  name?: string;
  price: number;
  change_pct: number;
  change_amt: number;
  volume: number;
  amount: number;
  bid1_price: number;
  ask1_price: number;
  main_inflow: number;
}

interface MarketMonitorProps {
  tickData: Record<string, TickData>;
  sentiment: any;
}

export default function MarketMonitor({ tickData, sentiment }: MarketMonitorProps) {
  const [searchTerm, setSearchTerm] = useState('');
  const [watchList, setWatchList] = useState<string[]>(['000001', '600519']);
  const [sortedData, setSortedData] = useState<TickData[]>([]);

  useEffect(() => {
    const data = Object.values(tickData);
    // 按涨跌幅排序
    const sorted = data.sort((a, b) => b.change_pct - a.change_pct);
    setSortedData(sorted);
  }, [tickData]);

  const filteredData = sortedData.filter(item => 
    item.symbol.includes(searchTerm) || 
    (item.name && item.name.includes(searchTerm))
  );

  const formatNumber = (num: number) => {
    if (num >= 1e8) return (num / 1e8).toFixed(2) + '亿';
    if (num >= 1e4) return (num / 1e4).toFixed(2) + '万';
    return num.toString();
  };

  const formatPrice = (price: number) => price.toFixed(2);
  const formatPct = (pct: number) => (pct * 100).toFixed(2) + '%';

  return (
    <div className="space-y-4">
      {/* 搜索栏 */}
      <div className="flex gap-2">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <Input
            placeholder="搜索股票代码或名称..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10 bg-slate-900/50 border-slate-700"
          />
        </div>
        <Button variant="outline" className="border-slate-700">
          <Star className="w-4 h-4 mr-2" />
          自选股
        </Button>
      </div>

      {/* 涨幅榜 */}
      <Card className="bg-slate-900/50 border-slate-800">
        <CardHeader>
          <CardTitle className="text-lg flex items-center">
            <TrendingUp className="w-5 h-5 mr-2 text-red-400" />
            涨幅排行
          </CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow className="border-slate-800">
                <TableHead className="text-slate-400">代码</TableHead>
                <TableHead className="text-slate-400">价格</TableHead>
                <TableHead className="text-slate-400">涨跌幅</TableHead>
                <TableHead className="text-slate-400">涨跌额</TableHead>
                <TableHead className="text-slate-400">成交量</TableHead>
                <TableHead className="text-slate-400">成交额</TableHead>
                <TableHead className="text-slate-400">主力净流入</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredData.slice(0, 20).map((item) => (
                <TableRow key={item.symbol} className="border-slate-800 hover:bg-slate-800/50">
                  <TableCell className="font-medium">{item.symbol}</TableCell>
                  <TableCell>{formatPrice(item.price)}</TableCell>
                  <TableCell>
                    <Badge 
                      variant="outline" 
                      className={`${
                        item.change_pct > 0 ? 'border-red-500 text-red-400' :
                        item.change_pct < 0 ? 'border-emerald-500 text-emerald-400' :
                        'border-slate-500 text-slate-400'
                      }`}
                    >
                      {item.change_pct > 0 ? '+' : ''}{formatPct(item.change_pct)}
                    </Badge>
                  </TableCell>
                  <TableCell className={item.change_amt > 0 ? 'text-red-400' : item.change_amt < 0 ? 'text-emerald-400' : ''}>
                    {item.change_amt > 0 ? '+' : ''}{formatPrice(item.change_amt)}
                  </TableCell>
                  <TableCell>{formatNumber(item.volume)}</TableCell>
                  <TableCell>{formatNumber(item.amount)}</TableCell>
                  <TableCell className={item.main_inflow > 0 ? 'text-red-400' : 'text-emerald-400'}>
                    {item.main_inflow > 0 ? '+' : ''}{formatNumber(item.main_inflow)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* 跌幅榜 */}
      <Card className="bg-slate-900/50 border-slate-800">
        <CardHeader>
          <CardTitle className="text-lg flex items-center">
            <TrendingDown className="w-5 h-5 mr-2 text-emerald-400" />
            跌幅排行
          </CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow className="border-slate-800">
                <TableHead className="text-slate-400">代码</TableHead>
                <TableHead className="text-slate-400">价格</TableHead>
                <TableHead className="text-slate-400">涨跌幅</TableHead>
                <TableHead className="text-slate-400">涨跌额</TableHead>
                <TableHead className="text-slate-400">成交量</TableHead>
                <TableHead className="text-slate-400">成交额</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredData.slice(-20).reverse().map((item) => (
                <TableRow key={item.symbol} className="border-slate-800 hover:bg-slate-800/50">
                  <TableCell className="font-medium">{item.symbol}</TableCell>
                  <TableCell>{formatPrice(item.price)}</TableCell>
                  <TableCell>
                    <Badge 
                      variant="outline" 
                      className={`${
                        item.change_pct > 0 ? 'border-red-500 text-red-400' :
                        item.change_pct < 0 ? 'border-emerald-500 text-emerald-400' :
                        'border-slate-500 text-slate-400'
                      }`}
                    >
                      {formatPct(item.change_pct)}
                    </Badge>
                  </TableCell>
                  <TableCell className={item.change_amt > 0 ? 'text-red-400' : item.change_amt < 0 ? 'text-emerald-400' : ''}>
                    {formatPrice(item.change_amt)}
                  </TableCell>
                  <TableCell>{formatNumber(item.volume)}</TableCell>
                  <TableCell>{formatNumber(item.amount)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
