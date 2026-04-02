// ============================================
// 猎马QuantX - 资金流向组件
// ============================================

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { TrendingUp, TrendingDown, ArrowUp, ArrowDown } from 'lucide-react';

interface FundFlowData {
  symbol: string;
  main_inflow: number;
  main_buy: number;
  main_sell: number;
  super_large_inflow: number;
  large_inflow: number;
  medium_inflow: number;
  small_inflow: number;
}

interface FundFlowProps {
  fundFlow: Record<string, FundFlowData>;
}

export default function FundFlow({ fundFlow }: FundFlowProps) {
  const [inflowRank, setInflowRank] = useState<FundFlowData[]>([]);
  const [outflowRank, setOutflowRank] = useState<FundFlowData[]>([]);

  useEffect(() => {
    const flows = Object.values(fundFlow);
    const sorted = flows.sort((a, b) => b.main_inflow - a.main_inflow);
    setInflowRank(sorted.filter(f => f.main_inflow > 0).slice(0, 20));
    setOutflowRank(sorted.filter(f => f.main_inflow < 0).slice(-20).reverse());
  }, [fundFlow]);

  const formatNumber = (num: number) => {
    if (!num) return '0';
    if (Math.abs(num) >= 1e8) return (num / 1e8).toFixed(2) + '亿';
    if (Math.abs(num) >= 1e4) return (num / 1e4).toFixed(2) + '万';
    return num.toFixed(2);
  };

  return (
    <div className="space-y-4">
      <Tabs defaultValue="inflow" className="space-y-4">
        <TabsList className="bg-slate-900/50 border border-slate-800">
          <TabsTrigger value="inflow">
            <ArrowUp className="w-4 h-4 mr-2 text-red-400" />
            主力净流入
          </TabsTrigger>
          <TabsTrigger value="outflow">
            <ArrowDown className="w-4 h-4 mr-2 text-emerald-400" />
            主力净流出
          </TabsTrigger>
        </TabsList>

        <TabsContent value="inflow">
          <Card className="bg-slate-900/50 border-slate-800">
            <CardHeader>
              <CardTitle className="text-lg flex items-center">
                <TrendingUp className="w-5 h-5 mr-2 text-red-400" />
                主力净流入排行
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow className="border-slate-800">
                    <TableHead className="text-slate-400">排名</TableHead>
                    <TableHead className="text-slate-400">代码</TableHead>
                    <TableHead className="text-slate-400">主力净流入</TableHead>
                    <TableHead className="text-slate-400">主力买入</TableHead>
                    <TableHead className="text-slate-400">主力卖出</TableHead>
                    <TableHead className="text-slate-400">超大单</TableHead>
                    <TableHead className="text-slate-400">大单</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {inflowRank.map((item, index) => (
                    <TableRow key={item.symbol} className="border-slate-800 hover:bg-slate-800/50">
                      <TableCell>
                        <Badge variant="outline" className="border-slate-600">
                          {index + 1}
                        </Badge>
                      </TableCell>
                      <TableCell className="font-medium">{item.symbol}</TableCell>
                      <TableCell className="text-red-400 font-medium">
                        +{formatNumber(item.main_inflow)}
                      </TableCell>
                      <TableCell className="text-red-400">{formatNumber(item.main_buy)}</TableCell>
                      <TableCell className="text-emerald-400">{formatNumber(item.main_sell)}</TableCell>
                      <TableCell className={item.super_large_inflow > 0 ? 'text-red-400' : 'text-emerald-400'}>
                        {formatNumber(item.super_large_inflow)}
                      </TableCell>
                      <TableCell className={item.large_inflow > 0 ? 'text-red-400' : 'text-emerald-400'}>
                        {formatNumber(item.large_inflow)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="outflow">
          <Card className="bg-slate-900/50 border-slate-800">
            <CardHeader>
              <CardTitle className="text-lg flex items-center">
                <TrendingDown className="w-5 h-5 mr-2 text-emerald-400" />
                主力净流出排行
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow className="border-slate-800">
                    <TableHead className="text-slate-400">排名</TableHead>
                    <TableHead className="text-slate-400">代码</TableHead>
                    <TableHead className="text-slate-400">主力净流出</TableHead>
                    <TableHead className="text-slate-400">主力买入</TableHead>
                    <TableHead className="text-slate-400">主力卖出</TableHead>
                    <TableHead className="text-slate-400">超大单</TableHead>
                    <TableHead className="text-slate-400">大单</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {outflowRank.map((item, index) => (
                    <TableRow key={item.symbol} className="border-slate-800 hover:bg-slate-800/50">
                      <TableCell>
                        <Badge variant="outline" className="border-slate-600">
                          {index + 1}
                        </Badge>
                      </TableCell>
                      <TableCell className="font-medium">{item.symbol}</TableCell>
                      <TableCell className="text-emerald-400 font-medium">
                        {formatNumber(item.main_inflow)}
                      </TableCell>
                      <TableCell className="text-red-400">{formatNumber(item.main_buy)}</TableCell>
                      <TableCell className="text-emerald-400">{formatNumber(item.main_sell)}</TableCell>
                      <TableCell className={item.super_large_inflow > 0 ? 'text-red-400' : 'text-emerald-400'}>
                        {formatNumber(item.super_large_inflow)}
                      </TableCell>
                      <TableCell className={item.large_inflow > 0 ? 'text-red-400' : 'text-emerald-400'}>
                        {formatNumber(item.large_inflow)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
