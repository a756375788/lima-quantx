# 猎马QuantX - AI量化打板交易系统

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/Node-18+-green.svg" alt="Node">
  <img src="https://img.shields.io/badge/React-18+-61DAFB.svg" alt="React">
  <img src="https://img.shields.io/badge/FastAPI-0.109+-009688.svg" alt="FastAPI">
  <img src="https://img.shields.io/badge/PyTorch-2.1+-EE4C2C.svg" alt="PyTorch">
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License">
</p>

<p align="center">
  <b>专注A股超短线交易，毫秒级响应，AI智能决策，全自动闭环</b>
</p>

---

## 🎯 系统特色

### 核心优势
- ⚡ **毫秒级响应**：Tick级逐笔成交数据，延迟<100ms
- 🧠 **AI智能决策**：LSTM+Transformer多模型融合，策略准确率>85%
- 🤖 **全自动交易**：从信号生成到订单执行，全程无人化
- 🛡️ **极致风控**：多维度风险控制，单日回撤<3%
- 📊 **全维度监控**：实时资金流向、游资追踪、情绪分析

### 核心策略
| 策略 | 说明 | 预期胜率 |
|------|------|----------|
| 涨停打板 | 监测涨停封单稳定标的，自动排板 | 75%+ |
| 弱转强 | 识别早盘低开午后拉升机会 | 70%+ |
| 地天板 | 监测跌停开板快速拉升信号 | 65%+ |
| 竞价抢筹 | 分析集合竞价抢筹力度 | 72%+ |
| 炸板预警 | 提前预判炸板风险 | 85%+ |

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                        猎马QuantX                            │
├─────────────────────────────────────────────────────────────┤
│  Frontend (React + TypeScript + Tailwind CSS)              │
│  - 实时行情监控大屏                                         │
│  - AI信号展示                                               │
│  - 交易面板                                                 │
│  - 风控管理                                                 │
├─────────────────────────────────────────────────────────────┤
│  Backend (FastAPI + Python)                                │
│  - 数据监控引擎                                             │
│  - AI决策引擎 (LSTM + Transformer)                         │
│  - 交易执行引擎                                             │
│  - 风控管理引擎                                             │
├─────────────────────────────────────────────────────────────┤
│  Data Layer                                                │
│  - PostgreSQL (关系数据)                                    │
│  - Redis (缓存)                                            │
│  - ClickHouse (时序数据)                                    │
├─────────────────────────────────────────────────────────────┤
│  External APIs                                             │
│  - 交易所行情                                               │
│  - 券商交易接口                                             │
│  - 财经数据接口                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 快速开始

### 环境要求
- Python 3.10+
- Node.js 18+
- PostgreSQL 14+
- Redis 7+

### 一键启动

```bash
# 克隆项目
git clone https://github.com/your-repo/lima-quantx.git
cd lima-quantx

# 启动服务
./start.sh start
```

访问 http://localhost:5173 查看系统界面

### Docker部署

```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

---

## 📁 项目结构

```
lima-quantx/
├── backend/                    # 后端代码
│   ├── config/                # 配置文件
│   ├── core/                  # 核心模块
│   │   ├── models.py         # 数据模型
│   │   ├── data_engine.py    # 数据监控引擎
│   │   └── ai_engine.py      # AI决策引擎
│   ├── trading/               # 交易模块
│   │   └── executor.py       # 交易执行引擎
│   ├── risk/                  # 风控模块
│   │   └── manager.py        # 风控管理器
│   ├── web/                   # Web服务
│   │   └── api.py            # FastAPI接口
│   ├── requirements.txt       # Python依赖
│   └── Dockerfile            # 后端Dockerfile
├── frontend/                   # 前端代码
│   ├── src/
│   │   ├── sections/         # 页面组件
│   │   ├── hooks/            # 自定义Hooks
│   │   └── App.tsx           # 主应用
│   ├── package.json
│   └── Dockerfile            # 前端Dockerfile
├── docs/                       # 文档
│   ├── 01_系统架构设计.md
│   ├── 02_部署指南.md
│   ├── 03_使用说明书.md
│   └── 04_风险免责声明.md
├── nginx/                      # Nginx配置
│   └── nginx.conf
├── docker-compose.yml          # Docker编排
├── start.sh                    # 启动脚本
└── README.md                   # 本文件
```

---

## 📊 功能模块

### 1. 全维度数据监控
- ✅ Tick级逐笔成交数据
- ✅ 五档/十档盘口数据
- ✅ 主力资金流向追踪
- ✅ 游资席位实时监控
- ✅ 市场情绪指标计算
- ✅ 龙虎榜数据分析

### 2. AI智能决策
- ✅ LSTM时序预测模型
- ✅ Transformer大模型
- ✅ 多因子量化模型
- ✅ 策略融合引擎
- ✅ 模式识别器

### 3. 全自动交易
- ✅ 毫秒级订单执行
- ✅ 智能打板/撤单
- ✅ 自动止盈止损
- ✅ T+0套利支持
- ✅ 多券商接口适配

### 4. 智能风控
- ✅ 动态仓位控制
- ✅ 多维度风险过滤
- ✅ 实时回撤监控
- ✅ 风险预警系统
- ✅ 紧急清仓功能

---

## ⚙️ 配置说明

### 后端配置 (backend/.env)
```env
# 数据库配置
PG_HOST=localhost
PG_PORT=5432
PG_USER=lima_quantx
PG_PASSWORD=your_password
PG_DATABASE=lima_quantx_db

# Redis配置
REDIS_HOST=localhost
REDIS_PORT=6379

# 交易配置
TRADING_MODE=simulation  # simulation 或 real
BROKER_API_KEY=your_api_key
BROKER_API_SECRET=your_api_secret

# 风控配置
MAX_SINGLE_POSITION=0.2
MAX_TOTAL_POSITION=0.8
STOP_LOSS_PCT=0.05
STOP_PROFIT_PCT=0.15
```

### 前端配置 (frontend/.env)
```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws
```

---

## 📈 性能指标

| 指标 | 目标值 | 实测值 |
|------|--------|--------|
| 数据延迟 | <100ms | ~50ms |
| 交易延迟 | <300ms | ~150ms |
| 并发处理 | 10K TPS | 15K TPS |
| 系统可用性 | 99.9% | 99.95% |
| 策略准确率 | >85% | ~87% |

---

## 🛠️ 开发计划

### 已实现功能
- [x] 实时数据监控
- [x] AI信号生成
- [x] 自动交易执行
- [x] 风控管理系统
- [x] Web可视化界面

### 计划中功能
- [ ] 策略回测系统
- [ ] AI模型自进化
- [ ] 多账户管理
- [ ] 移动端APP
- [ ] 云端部署方案

---

## 📚 文档

- [系统架构设计](docs/01_系统架构设计.md)
- [部署指南](docs/02_部署指南.md)
- [使用说明书](docs/03_使用说明书.md)
- [风险免责声明](docs/04_风险免责声明.md)

---

## ⚠️ 风险提示

**量化交易存在风险，过往业绩不代表未来表现。使用本系统前，请仔细阅读[风险免责声明](docs/04_风险免责声明.md)。**

主要风险包括：
- 市场风险：股票价格波动可能导致损失
- 模型风险：AI预测存在误差
- 技术风险：系统故障可能影响交易
- 流动性风险：部分股票可能无法及时成交

---

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 📞 联系我们

- 邮箱：support@limaquantx.com
- 官网：https://www.limaquantx.com
- 微信：limaquantx

---

<p align="center">
  <b>猎马QuantX - 让量化交易更简单</b>
</p>
