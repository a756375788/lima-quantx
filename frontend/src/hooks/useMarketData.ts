// ============================================
// 猎马QuantX - Market Data Hook
// ============================================

import { useState, useEffect } from 'react';

interface TickData {
  symbol: string;
  price: number;
  change_pct: number;
  change_amt: number;
  volume: number;
  amount: number;
  bid1_price: number;
  ask1_price: number;
  main_inflow: number;
}

interface FundFlowData {
  symbol: string;
  main_inflow: number;
  main_buy: number;
  main_sell: number;
}

interface MarketSentiment {
  up_count: number;
  down_count: number;
  limit_up_count: number;
  limit_down_count: number;
  sentiment_index: number;
  sentiment_label: string;
}

export function useMarketData() {
  const [tickData, setTickData] = useState<Record<string, TickData>>({});
  const [fundFlow, setFundFlow] = useState<Record<string, FundFlowData>>({});
  const [sentiment, setSentiment] = useState<MarketSentiment | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        // 获取行情数据
        const tickResponse = await fetch('/api/v1/market/ticks');
        if (tickResponse.ok) {
          const tickData = await tickResponse.json();
          setTickData(tickData);
        }

        // 获取市场情绪
        const sentimentResponse = await fetch('/api/v1/market/sentiment');
        if (sentimentResponse.ok) {
          const sentimentData = await sentimentResponse.json();
          setSentiment(sentimentData);
        }

        // 获取资金流向
        const fundFlowResponse = await fetch('/api/v1/market/fundflow');
        if (fundFlowResponse.ok) {
          const fundFlowData = await fundFlowResponse.json();
          const inflowRank = fundFlowData.inflow_rank || [];
          const outflowRank = fundFlowData.outflow_rank || [];
          const allFlows = [...inflowRank, ...outflowRank];
          const flowMap: Record<string, FundFlowData> = {};
          allFlows.forEach((flow: FundFlowData) => {
            flowMap[flow.symbol] = flow;
          });
          setFundFlow(flowMap);
        }
      } catch (e) {
        console.error('Failed to fetch market data:', e);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 2000);
    return () => clearInterval(interval);
  }, []);

  return { tickData, fundFlow, sentiment };
}
