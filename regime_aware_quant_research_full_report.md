# BÁO CÁO THIẾT KẾ PROJECT QUANT RESEARCH

## Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market

**Môn học:** Khai phá và Phân tích dữ liệu  
**Định hướng:** Quantitative Research / Financial Machine Learning / Explainable AI  
**Thị trường:** Chứng khoán Việt Nam  
**Mục tiêu tài liệu:** Đặc tả đầy đủ bài toán nghiên cứu, dữ liệu raw, feature pipeline, mô hình, backtest, extension và kiểm soát bias.

---

# 1. Executive Summary

Đề tài nghiên cứu một hệ thống lựa chọn cổ phiếu thích nghi theo trạng thái thị trường. Thay vì giả định một mô hình duy nhất hoạt động ổn định trong toàn bộ lịch sử, project đặt giả thuyết rằng quan hệ giữa các yếu tố dự báo và lợi suất cổ phiếu thay đổi theo market regime.

Pipeline tổng thể:

```text
Raw Data
   |
   v
Cleaning + Point-in-Time Alignment
   |
   v
Feature Engineering
   |
   +----------------------+
   |                      |
   v                      v
Market Features      Stock Features
   |                      |
   v                      |
Regime Detection          |
   |                      |
   +----------+-----------+
              |
              v
       Modeling Dataset
              |
      +-------+-------+
      |               |
      v               v
 Global ML       Regime-Aware ML
      |               |
      +-------+-------+
              |
              v
         Stock Ranking
              |
      +-------+-------+
      |               |
      v               v
     SHAP         Portfolio Engine
                      |
                      v
                 Backtesting
                      |
                      v
         Performance + Robustness
```

Project kết hợp:
- Data Mining
- Unsupervised Learning
- Supervised Machine Learning
- Explainable AI
- Factor Investing
- Portfolio Construction
- Walk-Forward Backtesting
- Transaction Cost Analysis
- Feature Stability Analysis

---

# 2. Tên đề tài

**English:** Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market

**Vietnamese:** Ứng dụng Machine Learning thích nghi theo trạng thái thị trường và Explainable AI trong lựa chọn cổ phiếu và xây dựng danh mục đầu tư trên thị trường chứng khoán Việt Nam.

---

# 3. Bài toán nghiên cứu

Các mô hình tài chính thường gặp các vấn đề:
- data distribution thay đổi;
- feature-return relationship không ổn định;
- market regimes khác nhau có cấu trúc rủi ro khác nhau;
- model có thể overfit;
- accuracy cao chưa chắc tạo portfolio tốt;
- black-box model khó giải thích;
- backtest dễ nhiễm look-ahead bias và survivorship bias;
- turnover và transaction costs có thể làm mất alpha.

Câu hỏi trung tâm:

> Liệu một mô hình AI có nên sử dụng cùng một quy tắc lựa chọn cổ phiếu trong mọi trạng thái thị trường?

---

# 4. Mục tiêu

1. Xây dựng pipeline dữ liệu point-in-time.
2. Phát hiện market regimes.
3. Xây dựng Global ML model.
4. Xây dựng Regime-Aware ML model.
5. So sánh predictive performance.
6. Dùng SHAP để giải thích.
7. Xây dựng stock ranking.
8. Chuyển ranking thành portfolio.
9. Walk-forward backtest.
10. Tính transaction costs.
11. Phân tích feature stability.
12. Đánh giá robustness theo thời gian, regime và portfolio rule.

---

# 5. Câu hỏi nghiên cứu

**RQ1.** Có thể phát hiện các trạng thái thị trường khác biệt từ dữ liệu Việt Nam hay không?

**RQ2.** Return, volatility, drawdown, breadth, liquidity và correlation có khác nhau theo regime hay không?

**RQ3.** Predictive power của stock features có thay đổi theo regime hay không?

**RQ4.** Regime-Aware ML có cải thiện stock ranking so với Global ML hay không?

**RQ5.** Feature importance có thay đổi giữa Bull, Neutral và Bear regime hay không?

**RQ6.** Portfolio Regime-Aware có cải thiện risk-adjusted performance so với benchmark hay không?

**RQ7.** Alpha còn tồn tại sau turnover và transaction cost hay không?

**RQ8.** Feature importance và predictive power có ổn định theo thời gian hay không?

---

# 6. Giả thuyết

- H1: Thị trường có các regime có đặc trưng thống kê khác nhau.
- H2: Feature-return relationship thay đổi theo regime.
- H3: Regime-Aware model cải thiện ranking trong ít nhất một số regime.
- H4: SHAP importance thay đổi theo regime.
- H5: Regime-Aware portfolio cải thiện Sharpe và/hoặc Maximum Drawdown.
- H6: Performance suy giảm sau khi tính transaction cost.

---

# 7. Phạm vi

## 7.1 Universe

Khuyến nghị:
- MVP: historical VN30 constituents.
- Full version: VN100 hoặc dynamic liquid HOSE universe.

Không dùng danh sách VN30 hiện tại để backtest ngược toàn bộ lịch sử.

## 7.2 Frequency

- Market data: daily.
- Fundamental: quarterly/annual.
- Macro: daily/monthly/quarterly.
- Rebalance: weekly hoặc monthly.

## 7.3 Time Range

Khuyến nghị 8–12 năm hoặc dài hơn nếu dữ liệu chất lượng tốt.

---

# 8. Toàn bộ raw data cần thu thập

Chia thành 10 nhóm:

1. Stock Daily Market Data
2. Index Data
3. Historical Universe
4. Sector Classification
5. Corporate Actions
6. Financial Statements
7. Shares / Valuation
8. Ownership / Trading Flows
9. Macro / External Data
10. Optional Microstructure Data

---

# 9. Stock Daily Market Data

Schema khuyến nghị:

```text
date
ticker
open
high
low
close
adjusted_close
volume
trading_value
number_of_trades
reference_price
ceiling_price
floor_price
adjustment_factor
```

Nếu có:
```text
foreign_buy_volume
foreign_sell_volume
foreign_buy_value
foreign_sell_value
proprietary_buy_value
proprietary_sell_value
```

## Feature tạo từ nhóm này

### Return / Momentum
```text
return_1d
return_5d
return_20d
return_60d
return_120d
momentum_20d
momentum_60d
distance_52w_high
```

### Volatility
```text
vol_5d
vol_20d
vol_60d
downside_volatility
ATR
high_low_range
```

### Liquidity
```text
avg_volume_20d
avg_value_20d
volume_zscore
turnover
amihud_illiquidity
```

### Technical
```text
RSI
MACD
bollinger_position
MA ratios
```

### Risk
```text
beta_60d
market_corr_60d
max_drawdown_20d
max_drawdown_60d
idiosyncratic_volatility
```

---

# 10. Index Data

Ít nhất:
- VNINDEX
- VN30

Nếu có:
- sector indices.

Schema:

```text
date
index_name
open
high
low
close
volume
trading_value
```

Feature:

```text
market_return_1d
market_return_20d
market_momentum_20d
market_vol_20d
market_vol_60d
market_drawdown
market_volume_zscore
```

---

# 11. Historical Universe

Schema:

```text
ticker
effective_from
effective_to
index_membership
listing_status
listing_date
delisting_date
```

Mục tiêu:
- tránh survivorship bias;
- xác định stock eligible tại từng thời điểm;
- backtest đúng historical universe.

Có thể tạo bảng daily:

```text
date
ticker
eligible
```

---

# 12. Sector Classification

Schema:

```text
ticker
sector
industry
effective_from
effective_to
```

Feature:

```text
sector_return_20d
sector_momentum
stock_minus_sector_momentum
sector_relative_strength
sector_volatility
```

---

# 13. Corporate Actions

Schema:

```text
ticker
announcement_date
ex_date
action_type
cash_dividend
stock_dividend
split_ratio
rights_ratio
issue_price
```

Dùng để:
- adjust price;
- adjust shares outstanding;
- tính return;
- tính market cap chính xác.

---

# 14. Financial Statements

Nên lưu ba bảng riêng.

## Income Statement

```text
ticker
fiscal_period
announcement_date
revenue
gross_profit
operating_profit
EBIT
EBITDA
interest_expense
pretax_income
net_income
EPS
```

## Balance Sheet

```text
ticker
fiscal_period
announcement_date
cash
current_assets
inventory
total_assets
short_term_debt
long_term_debt
total_debt
total_liabilities
equity
book_value
```

## Cash Flow

```text
ticker
fiscal_period
announcement_date
operating_cash_flow
investing_cash_flow
financing_cash_flow
capex
```

### Điều bắt buộc

Phải có **announcement_date** hoặc thời điểm dữ liệu thực sự có sẵn.

Không được merge fundamental chỉ bằng fiscal period.

---

# 15. Fundamental Features

## Quality
```text
ROE
ROA
gross_margin
operating_margin
net_margin
asset_turnover
cashflow_to_income
```

## Growth
```text
revenue_growth_yoy
eps_growth_yoy
net_income_growth
asset_growth
```

## Leverage
```text
debt_to_equity
debt_to_assets
interest_coverage
```

## Cash Flow
```text
OCF_to_assets
free_cash_flow
FCF_margin
```

---

# 16. Shares Outstanding / Free Float

Schema:

```text
ticker
date
shares_outstanding
free_float_shares
free_float_ratio
```

Dùng để tính:
- market cap;
- free-float market cap;
- turnover;
- size factor.

---

# 17. Valuation Data

Nếu vendor cung cấp:

```text
date
ticker
PE
PB
PS
EV_EBITDA
market_cap
enterprise_value
dividend_yield
```

Có thể tạo:

```text
earnings_yield
book_to_market
sales_to_price
FCF_yield
EBITDA_EV
```

---

# 18. Foreign Trading

Schema:

```text
date
ticker
foreign_buy_volume
foreign_sell_volume
foreign_buy_value
foreign_sell_value
foreign_ownership
foreign_room
```

Feature:

```text
foreign_net_value
foreign_net_volume
foreign_flow_ratio
foreign_flow_zscore
```

Ví dụ:

\[
ForeignFlowRatio =
rac{ForeignBuyValue-ForeignSellValue}{TradingValue}
\]

---

# 19. Proprietary Trading

Optional:

```text
date
ticker
prop_buy_value
prop_sell_value
prop_net_value
```

Có thể dùng như institutional-flow proxy.

---

# 20. Market Breadth

Raw hoặc tự tính từ universe:

```text
date
advancing_stocks
declining_stocks
unchanged_stocks
new_highs
new_lows
up_volume
down_volume
```

Feature:

```text
advance_decline_ratio
breadth
percent_positive_stocks
percent_above_ma20
percent_above_ma50
percent_above_ma200
```

---

# 21. Cross-Sectional Market Features

Tính mỗi ngày từ stock universe:

```text
mean_stock_return
median_stock_return
cross_sectional_return_std
average_pairwise_correlation
cross_sectional_volatility
return_skewness
```

Đặc biệt quan trọng cho regime:
- breadth;
- dispersion;
- average correlation.

---

# 22. Interest Rate Data

Có thể gồm:

```text
date
overnight_rate
1m_rate
3m_rate
6m_rate
12m_rate
gov_bond_1y
gov_bond_5y
gov_bond_10y
```

Feature:

```text
rate_level
rate_change
yield_curve_slope
rate_volatility
```

---

# 23. FX Data

Ít nhất:

```text
date
USDVND
```

Có thể thêm:
```text
DXY
CNYVND
```

Feature:
```text
fx_return
fx_momentum
fx_volatility
```

---

# 24. Macro Data

Optional extension:

```text
period
release_date
CPI
core_CPI
GDP
PMI
industrial_production
retail_sales
credit_growth
M2_growth
```

Nguyên tắc:
- dùng theo **release_date**;
- không forward-fill dữ liệu trước ngày công bố.

---

# 25. Commodity Data

Optional:

```text
Brent
WTI
Gold
Copper
Iron Ore
Coal
Natural Gas
```

Feature:
```text
commodity_return
commodity_momentum
commodity_volatility
```

---

# 26. Bid-Ask / Order Book

Chỉ cần nếu muốn transaction-cost model nâng cao.

```text
date
ticker
best_bid
best_ask
bid_volume
ask_volume
spread
```

Spread:

\[
Spread =
rac{Ask-Bid}{(Ask+Bid)/2}
\]

---

# 27. Data Priority

## Priority A — Bắt buộc
- Adjusted OHLCV
- Trading Value
- VNINDEX / VN30
- Historical Universe
- Sector Mapping
- Corporate Actions

## Priority B — Rất nên có
- Financial Statements
- Announcement Date
- Shares Outstanding
- Market Cap
- Valuation
- Foreign Flow

## Priority C — Nâng regime
- Market Breadth
- Average Correlation
- Dispersion
- Interest Rate
- USD/VND

## Priority D — Nice-to-have
- Commodities
- Proprietary Trading
- Order Book
- Bid-Ask Spread

---

# 28. Storage Architecture

```text
data/
|
|-- raw/
|   |-- market/
|   |   |-- stock_daily.parquet
|   |   `-- index_daily.parquet
|   |-- universe/
|   |   |-- historical_membership.parquet
|   |   `-- sector_mapping.parquet
|   |-- corporate_actions/
|   |   `-- actions.parquet
|   |-- fundamentals/
|   |   |-- income_statement.parquet
|   |   |-- balance_sheet.parquet
|   |   `-- cashflow.parquet
|   |-- valuation/
|   |   `-- valuation.parquet
|   |-- ownership/
|   |   |-- shares_outstanding.parquet
|   |   |-- foreign_flow.parquet
|   |   `-- proprietary_flow.parquet
|   |-- macro/
|   |   |-- rates.parquet
|   |   |-- fx.parquet
|   |   |-- macro.parquet
|   |   `-- commodities.parquet
|   `-- microstructure/
|       `-- bid_ask.parquet
|
|-- processed/
|   |-- stock_features.parquet
|   |-- market_features.parquet
|   |-- fundamental_features.parquet
|   |-- regime_dataset.parquet
|   `-- modeling_dataset.parquet
|
|-- backtest/
|   |-- predictions.parquet
|   |-- rankings.parquet
|   |-- weights.parquet
|   |-- returns.parquet
|   `-- trades.parquet
|
`-- outputs/
```

Khuyến nghị dùng Parquet + DuckDB.

---

# 29. Modeling Dataset

Một row = một stock tại một rebalance date.

```text
date
ticker
sector

regime
prob_bull
prob_neutral
prob_bear

mom_5d
mom_20d
mom_60d
mom_120d

vol_20d
vol_60d

beta_60d
corr_market_60d

drawdown_20d
drawdown_60d

volume_zscore
turnover
amihud

rsi
macd

roe
roa
gross_margin

revenue_growth
eps_growth

earnings_yield
book_to_market

debt_to_equity

foreign_flow_ratio

sector_momentum

future_return_5d
future_return_20d

target_rank
target_class
```

---

# 30. Point-in-Time Merge

Mọi dữ liệu cần join theo:

> latest information actually available at time t.

Ví dụ fundamental:

```text
fiscal_period = 2024Q4
announcement_date = 2025-03-15
```

Không được dùng số liệu này cho observation trước 2025-03-15.

Có thể dùng `merge_asof` trên announcement_date.

---

# 31. Cross-Sectional Normalization

Tại mỗi date:

\[
z_{i,t}
=
rac{x_{i,t}-\mu_t}{\sigma_t}
\]

Phù hợp với factor ranking.

Có thể winsorize cross-sectional trước khi z-score.

---

# 32. Target Engineering

## Regression
\[
Y_{i,t}=FutureReturn_{i,t+h}
\]

## Classification
```text
1 = stock thuộc Top 30% future return
0 = còn lại
```

## Ranking
Mô hình tối ưu thứ tự cổ phiếu theo future return.

### Khuyến nghị
Ưu tiên ranking / regression rồi đánh giá bằng Spearman Rank IC.

---

# 33. Regime Dataset

```text
date
market_return
market_momentum
market_volatility
market_drawdown
breadth
avg_correlation
dispersion
market_volume
rate_change
USDVND_return
```

---

# 34. Regime Detection Models

## K-Means
Baseline đơn giản.

## Gaussian Mixture Model
Model chính khuyến nghị:
- probabilistic;
- cho regime probability;
- linh hoạt hơn K-Means.

## Hidden Markov Model
Extension quan trọng:
- có temporal persistence;
- có transition matrix;
- phù hợp regime switching.

Khuyến nghị thử 2, 3, 4 regimes và lựa chọn bằng:
- Silhouette;
- Davies-Bouldin;
- BIC/AIC;
- stability;
- economic interpretability.

---

# 35. ML Architecture

## Model A — Global
```text
Stock Features -> ML -> Prediction
```

## Model B — Regime as Feature
```text
Stock Features + Regime -> ML -> Prediction
```

Tốt hơn hard label nếu dùng regime probabilities:
```text
prob_bull
prob_neutral
prob_bear
```

## Model C — Separate Models
```text
Bull -> Model A
Neutral -> Model B
Bear -> Model C
```

Separate models có nguy cơ overfit do sample nhỏ.

---

# 36. Candidate Models

Baseline:
```text
Linear Regression
Logistic Regression
```

Main:
```text
Random Forest
XGBoost
LightGBM
```

Optional:
```text
Elastic Net
CatBoost
```

Không cần Deep Learning cho phiên bản này.

---

# 37. Validation

Không dùng random split.

Phải dùng time-based walk-forward.

Ví dụ expanding:

```text
Train 2015-2019 -> Test 2020
Train 2015-2020 -> Test 2021
Train 2015-2021 -> Test 2022
...
```

Hoặc rolling:

```text
Train previous 5 years
Test next 6 months
```

Nên thử cả expanding và rolling ở robustness section.

---

# 38. Regime Leakage Control

Nếu regime được dùng tại time t:
- regime model chỉ được fit trên training history;
- test regime phải được assign bằng model đã fit;
- không fit clustering trên full history rồi sử dụng label đó cho toàn bộ backtest.

Đây là lỗi rất dễ làm invalid project.

---

# 39. ML Metrics

Regression:
```text
MAE
RMSE
R2
Spearman Rank IC
```

Classification:
```text
Precision
Recall
F1
ROC-AUC
PR-AUC
```

Stock selection:
```text
Rank IC
IC Information Ratio
Precision@K
Top-Decile Return
```

Rank IC:

\[
IC_t =
Corr(Rank(\hat{Y}_{i,t}), Rank(Y_{i,t}))
\]

---

# 40. Explainable AI

Sử dụng SHAP.

## Global
Mean absolute SHAP toàn dataset.

## By Regime
So sánh feature importance giữa Bull / Neutral / Bear.

## Local
Giải thích một stock cụ thể.

Ví dụ:

```text
FPT
Score = 0.81

Momentum_20d      +0.12
Revenue Growth    +0.08
Bull Probability  +0.06
Volatility_20d    -0.04
```

---

# 41. Feature Stability Extension

Ba lớp:

## Distribution Drift
```text
PSI
KS statistic
```

## Predictive Power Drift
```text
IC by year
IC by regime
```

## Importance Drift
```text
SHAP by year
SHAP by regime
```

---

# 42. Portfolio Construction

Mỗi rebalance:

```text
1. Generate predictions
2. Rank stocks
3. Select Top-K
4. Compute weights
5. Execute with lag
6. Hold until next rebalance
```

Test:
```text
Top 5
Top 10
Top 20%
```

---

# 43. Portfolio Weighting

## Equal Weight
\[
w_i = 1/N
\]

## Inverse Volatility
\[
w_i \propto 1/\sigma_i
\]

## Minimum Variance
\[
\min_w w^T\Sigma w
\]

subject to:
```text
sum(w) = 1
w >= 0
optional max_weight <= 20%
```

---

# 44. Regime-Aware Exposure

Extension riêng:

```text
Bull    100% equity
Neutral 70%
Bear    40%
```

Phần còn lại cash.

Cần benchmark riêng để tách alpha stock selection khỏi market timing.

---

# 45. Benchmark Design

Ít nhất:
```text
VNINDEX
VN30
Equal Weight Universe
Global ML Portfolio
Regime-Aware ML Portfolio
```

Nếu dùng regime exposure:
```text
Global ML + same exposure rule
```

để attribution công bằng.

---

# 46. Backtest Engine

Cần lưu:
```text
signal_date
execution_date
rebalance_date
ticker
target_weight
executed_weight
turnover
transaction_cost
portfolio_return
```

Nên dùng:
```text
signal at t
execute at t+1
```

hoặc định nghĩa execution assumption rõ ràng.

---

# 47. Transaction Cost

Cơ bản:

\[
NetReturn_t =
GrossReturn_t - Turnover_t 	imes Cost
\]

Sensitivity:
```text
0 bps
5 bps
10 bps
20 bps
30 bps
50 bps
```

Nếu có spread và ADV:
```text
commission
+ half spread
+ market impact
```

---

# 48. Portfolio Metrics

```text
CAGR
Annualized Volatility
Sharpe Ratio
Sortino Ratio
Calmar Ratio
Maximum Drawdown
Hit Rate
Turnover
Worst Month
Rolling Sharpe
Rolling Volatility
```

---

# 49. Ablation Study

Rất nên có.

## Feature Ablation
```text
Price only
Price + Liquidity
Price + Liquidity + Fundamental
All Features
All Features + Regime
```

## Regime Ablation
```text
No Regime
Hard Regime Label
Regime Probabilities
Separate Regime Models
```

## Factor Group Ablation
```text
Momentum
Value
Quality
Liquidity
Risk
All
```

---

# 50. Robustness Tests

Test:
- Top-K;
- rebalance frequency;
- transaction cost;
- expanding vs rolling;
- number of regimes;
- feature set;
- hyperparameter neighborhood.

Performance chỉ tốt ở một hyperparameter rất hẹp là dấu hiệu đáng nghi.

---

# 51. Mapping Raw Data -> Feature -> Use Case

| Raw Data | Derived Feature | Main Use |
|---|---|---|
| OHLC | Return | Stock model |
| OHLC | Momentum | Stock model |
| OHLC | Volatility | Stock + Regime |
| Volume | Turnover | Liquidity |
| Trading Value | Amihud | Liquidity |
| VNINDEX | Market return | Regime |
| VNINDEX | Market vol | Regime |
| Universe | Breadth | Regime |
| Stock returns | Avg correlation | Regime |
| Stock returns | Dispersion | Regime |
| Financial statements | ROE | Quality |
| Financial statements | Growth | Growth |
| Valuation | Earnings yield | Value |
| Market cap | Size | Factor |
| Foreign trading | Net flow | Flow |
| Sector | Relative momentum | Stock model |
| Rates | Rate change | Regime |
| USDVND | FX return | Regime |
| Bid-Ask | Spread | Cost model |

---

# 52. Mapping Extension -> Required Data

## Extension 1 — Fundamental Factors
Cần:
- income statement;
- balance sheet;
- cash flow;
- announcement date;
- shares outstanding.

## Extension 2 — HMM
Cần:
- market return;
- market vol;
- drawdown;
- breadth;
- correlation;
- dispersion.

## Extension 3 — Separate Regime Models
Không cần raw mới.

## Extension 4 — Inverse Vol / Minimum Variance
Cần adjusted return history.

## Extension 5 — Transaction Cost
Cần turnover; tốt hơn nếu có trading value, volume, spread.

## Extension 6 — Dashboard
Không cần raw mới.

## Extension 7 — Feature Stability
Cần timestamped features, predictions, realized outcomes, SHAP.

---

# 53. Data Leakage Checklist

- [ ] Adjusted price đúng
- [ ] Historical universe đúng
- [ ] Fundamental dùng announcement date
- [ ] Không random split
- [ ] Scaler fit train only
- [ ] Regime model fit train only
- [ ] Hyperparameter không dùng test
- [ ] Execution lag rõ
- [ ] Transaction cost có tính
- [ ] Test period không dùng để chọn model

---

# 54. Bias cần kiểm soát

## Look-Ahead Bias
Dùng thông tin tương lai.

## Survivorship Bias
Chỉ dùng stocks còn tồn tại hiện tại.

## Selection Bias
Chọn universe bằng future information.

## Data Snooping
Thử quá nhiều strategy rồi chọn cái đẹp nhất.

## Overfitting
Tối ưu model quá mạnh trên historical sample.

---

# 55. Data Quality Checks

Tự động kiểm tra:
```text
duplicate ticker/date
missing dates
negative volume
zero trading value
extreme returns
price discontinuity
invalid adjustment
invalid corporate action
```

Fundamental:
```text
duplicate quarter
announcement_date < fiscal_end
unexpected accounting sign
missing statements
```

---

# 56. Research Experiment Design

## Experiment A
Global ML.

## Experiment B
Regime as feature.

## Experiment C
Separate models by regime.

## Experiment D
Global ML portfolio.

## Experiment E
Regime-Aware portfolio.

## Experiment F
Regime + inverse volatility.

## Experiment G
Regime + transaction cost.

## Experiment H
Feature stability.

---

# 57. Result Tables

## Regime Table

| Regime | Mean Return | Volatility | Drawdown | Breadth | Correlation |
|---|---:|---:|---:|---:|---:|
| R1 | | | | | |
| R2 | | | | | |
| R3 | | | | | |

## ML Table

| Model | Rank IC | IC IR | Precision@K | RMSE/AUC |
|---|---:|---:|---:|---:|
| Linear | | | | |
| RF | | | | |
| Global XGB | | | | |
| Regime XGB | | | | |

## Portfolio Table

| Strategy | CAGR | Vol | Sharpe | Sortino | MaxDD | Turnover |
|---|---:|---:|---:|---:|---:|---:|
| VNINDEX | | | | | | |
| Equal Weight | | | | | | |
| Global ML | | | | | | |
| Regime-Aware | | | | | | |
| Regime + InvVol | | | | | | |

---

# 58. Visualization Checklist

## EDA
1. VN-Index price history
2. Return distribution
3. Rolling volatility
4. Market drawdown
5. Trading value
6. Missingness
7. Feature distributions
8. Correlation matrix

## Regime
9. VN-Index colored by regime
10. Regime timeline
11. Return by regime
12. Volatility by regime
13. Breadth by regime
14. Correlation by regime

## ML/XAI
15. IC time series
16. Precision@K
17. SHAP summary
18. SHAP by regime
19. SHAP local

## Portfolio
20. Cumulative NAV
21. Drawdown
22. Rolling Sharpe
23. Turnover
24. Sector exposure
25. Annual performance

---

# 59. Dashboard Extension

Streamlit pages:

## Page 1 — Regime Monitor
- index;
- regime;
- probability;
- volatility.

## Page 2 — Stock Ranking
- rank;
- ticker;
- score;
- sector.

## Page 3 — Explainability
- SHAP global;
- SHAP local.

## Page 4 — Portfolio
- holdings;
- weights;
- NAV;
- drawdown.

## Page 5 — Diagnostics
- IC;
- turnover;
- feature drift;
- regime performance.

---

# 60. Project Structure

```text
project/
|
|-- config/
|   `-- config.yaml
|-- data/
|-- notebooks/
|   |-- 01_data_audit.ipynb
|   |-- 02_eda.ipynb
|   |-- 03_feature_engineering.ipynb
|   |-- 04_regime_detection.ipynb
|   |-- 05_global_model.ipynb
|   |-- 06_regime_model.ipynb
|   |-- 07_explainability.ipynb
|   |-- 08_portfolio.ipynb
|   |-- 09_backtest.ipynb
|   `-- 10_stability.ipynb
|-- src/
|   |-- data_loader.py
|   |-- cleaning.py
|   |-- features.py
|   |-- fundamentals.py
|   |-- regime.py
|   |-- models.py
|   |-- explainability.py
|   |-- portfolio.py
|   |-- backtest.py
|   |-- costs.py
|   `-- metrics.py
|-- tests/
|-- outputs/
|-- dashboard/
|   `-- app.py
|-- requirements.txt
`-- README.md
```

---

# 61. Config Example

```yaml
universe: VN30
start_date: 2015-01-01
rebalance_frequency: monthly
prediction_horizon: 20
top_k: 5
transaction_cost_bps: 20
regime_model: gmm
n_regimes: 3
ml_model: xgboost
```

Không hard-code nghiên cứu trong notebook.

---

# 62. Reproducibility

Cần lưu:
```text
random_seed
package_versions
config
model_version
data_snapshot
experiment_id
```

Prediction output nên có:
```text
date
ticker
model_version
prediction
rank
regime
actual_return
split_id
```

---

# 63. Unit Tests nên có

```text
test_no_future_fundamental_data()
test_no_future_return_in_features()
test_universe_membership()
test_weights_sum_to_one()
test_adjusted_return()
test_transaction_cost()
test_regime_train_only()
```

---

# 64. MVP

Nếu cần rút scope:

```text
VN30 historical universe
+
Adjusted OHLCV
+
VNINDEX
+
Momentum / Vol / Liquidity / Risk
+
GMM 3 regimes
+
Random Forest / XGBoost
+
SHAP
+
Top-K Equal Weight
+
Walk-Forward
+
Transaction Cost
```

---

# 65. Full Version

Phiên bản mục tiêu:

```text
Historical Dynamic Universe
+
Technical
+
Liquidity
+
Risk
+
Fundamental
+
Valuation
+
Foreign Flow
+
Sector Relative Features
+
Breadth
+
Correlation
+
Macro / FX / Rates
        |
        v
KMeans / GMM / HMM
        |
        v
Global / Regime-Feature / Separate-Regime Models
        |
        v
SHAP + Feature Stability
        |
        v
Top-K / Equal Weight / Inverse Vol / Min Variance
        |
        v
Regime Exposure
        |
        v
Transaction Cost
        |
        v
Walk-Forward
        |
        v
Robustness + Dashboard
```

---

# 66. Roadmap triển khai

## Phase 1 — Data Infrastructure
- price;
- universe;
- corporate actions;
- index;
- sector.

## Phase 2 — Core Features
- momentum;
- volatility;
- liquidity;
- risk.

## Phase 3 — Core Research
- GMM;
- Global ML;
- Regime-as-feature;
- walk-forward;
- Top-K backtest.

## Phase 4 — Fundamentals
- financial statements;
- valuation;
- point-in-time merge.

## Phase 5 — Advanced Regime
- HMM;
- regime probabilities;
- separate models.

## Phase 6 — Portfolio Extensions
- inverse vol;
- min variance;
- regime exposure.

## Phase 7 — Robustness
- transaction cost;
- ablation;
- feature stability.

## Phase 8 — Productization
- dashboard;
- report;
- slides.

---

# 67. Những việc không nên làm quá sớm

Không nên bắt đầu bằng:
- HMM;
- dashboard;
- massive hyperparameter tuning;
- minimum variance optimization;
- macro;
- hàng trăm technical indicators.

Trước tiên phải hoàn thành:

```text
clean point-in-time data
+
leakage-free walk-forward baseline
```

---

# 68. Các rủi ro lớn nhất

1. Không có historical universe.
2. Không có point-in-time fundamentals.
3. Adjusted price sai.
4. Regime leakage.
5. Separate models thiếu sample.
6. Turnover quá cao.
7. Model overfit.
8. Scope quá lớn.

Cách giảm rủi ro:
- data audit trước;
- build MVP trước;
- walk-forward sớm;
- thêm extension từng lớp;
- mỗi extension phải có baseline;
- không thêm feature nếu chưa biết hypothesis nào cần kiểm tra.

---

# 69. Data Collection Checklist

## Market
- [ ] Stock OHLC
- [ ] Adjusted Close
- [ ] Volume
- [ ] Trading Value
- [ ] VNINDEX
- [ ] VN30

## Universe
- [ ] Historical VN30/VN100 membership
- [ ] Listing dates
- [ ] Delisting dates
- [ ] Sector mapping

## Corporate Actions
- [ ] Dividends
- [ ] Splits
- [ ] Rights
- [ ] Stock dividends

## Fundamentals
- [ ] Income Statement
- [ ] Balance Sheet
- [ ] Cash Flow
- [ ] Announcement Date

## Valuation
- [ ] Market Cap
- [ ] PE
- [ ] PB
- [ ] EV/EBITDA

## Ownership / Flow
- [ ] Shares Outstanding
- [ ] Free Float
- [ ] Foreign Flow
- [ ] Optional Proprietary Flow

## Market State
- [ ] Breadth
- [ ] Dispersion
- [ ] Average Correlation

## Macro
- [ ] Interest Rate
- [ ] USD/VND
- [ ] CPI
- [ ] Optional commodities

---

# 70. Raw Data tối thiểu để bắt đầu code ngay

Chỉ cần 5 nhóm:

```text
stock_daily
index_daily
historical_universe
sector_mapping
corporate_actions
```

Sau khi baseline chạy ổn mới thêm:

```text
financial_statements
announcement_dates
shares_outstanding
valuation
foreign_flow
rates
fx
```

---

# 71. Nguyên tắc quản lý Raw Data

Raw data nên:
- immutable;
- không bị ghi đè bởi processed data;
- lưu source;
- lưu download timestamp;
- lưu schema version.

Metadata:

```text
source
downloaded_at
dataset_version
schema_version
```

---

# 72. Data Lineage

Mỗi output cần truy ngược được:

```text
raw
-> cleaned
-> features
-> model
-> prediction
-> portfolio
-> metric
```

Đây là yêu cầu quan trọng khi debug và viết báo cáo.

---

# 73. Research Story cho thuyết trình

```text
Markets change
    |
    v
Factor relationships change
    |
    v
One global model may be unstable
    |
    v
Detect regimes
    |
    v
Condition model on regime
    |
    v
Explain what changes
    |
    v
Construct portfolio
    |
    v
Test out-of-sample
```

Điểm mạnh của project không phải “AI dự đoán giá” mà là:

> kiểm tra có hệ thống xem việc thêm regime information có tạo incremental value trong stock selection và portfolio construction hay không.

---

# 74. Tiêu chí project thành công

Project vẫn được xem là thành công kể cả khi Regime-Aware không outperform benchmark, nếu:

- data pipeline đúng;
- point-in-time logic đúng;
- không leakage;
- regime có interpretation;
- model comparison rõ;
- SHAP có insight;
- backtest đúng;
- transaction cost được tính;
- robustness được kiểm tra;
- kết luận trung thực.

Không được giả định trước kết quả.

---

# 75. Kết luận

Nếu làm toàn bộ extension, đây là một **quant research framework hoàn chỉnh** chứ không chỉ là bài Machine Learning.

Chuỗi logic quan trọng nhất:

```text
Correct Data
    ->
Point-in-Time Features
    ->
Regime Detection
    ->
Stock Ranking
    ->
Explainability
    ->
Portfolio Construction
    ->
Out-of-Sample Backtesting
    ->
Transaction Costs
    ->
Robustness
    ->
Economic Interpretation
```

Ba ưu tiên lớn nhất:

1. **Data correctness** — adjusted price, historical universe, announcement date.
2. **Time-consistent validation** — walk-forward, không random split.
3. **Research attribution** — phải biết performance đến từ feature, ML, regime, weighting hay market timing.

Nếu ba phần này làm chắc, project có thể đạt chất lượng cao cả về môn học lẫn portfolio Quant Research cá nhân.

---

# 76. Final Implementation Roadmap

```text
01. Acquire Core Raw Data
02. Audit Data Quality
03. Build Historical Universe
04. Adjust Prices
05. Build Stock Features
06. Build Market Features
07. Create Targets
08. Build Global Baseline
09. Build GMM Regime Model
10. Build Regime-Aware Model
11. Implement Walk-Forward
12. Build Top-K Portfolio
13. Add Transaction Cost
14. Add SHAP
15. Add Fundamentals
16. Add HMM
17. Build Separate Regime Models
18. Add Inverse Volatility
19. Add Minimum Variance
20. Add Feature Stability
21. Run Ablation Studies
22. Run Robustness Tests
23. Build Dashboard
24. Write Final Report
```

---

## Gợi ý sử dụng tài liệu

Tài liệu này có thể làm:
- Project Specification;
- Data Collection Checklist;
- Technical Design Document;
- Research Methodology Draft;
- Task Breakdown cho nhóm;
- khung báo cáo cuối kỳ;
- nền tảng portfolio Quant Research.

Trước khi code, nên đọc kỹ nhất các phần:
- Historical Universe;
- Fundamental Announcement Date;
- Point-in-Time Merge;
- Regime Leakage;
- Walk-Forward Validation;
- Transaction Cost;
- Data Leakage Checklist.
