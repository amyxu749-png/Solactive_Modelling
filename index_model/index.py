import pandas as pd
import datetime as dt


class IndexModel:
    def __init__(self) -> None:
        df = pd.read_csv("data_sources/stock_prices.csv")
        df["Date"] = pd.to_datetime(df["Date"], dayfirst=True)
        df = df.set_index("Date")

        # Only calculate on Business days in Calendar
        full_calendar = pd.date_range(start=df.index.min(), end=df.index.max(), freq="B")
        df = df.reindex(full_calendar).ffill()
        self.prices = df
        self.index_series = None

    def calc_index_level(self, start_date: dt.date, end_date: dt.date) -> None:
        df = self.prices.copy()
        start_date = pd.to_datetime(start_date)
        end_date = pd.to_datetime(end_date)

        dates = df.index
        index_level = 100.0
        values = []
        stocks = df.columns

        weights = {s: 1 / len(stocks) for s in stocks}
        prev_weights = weights.copy()
        pending_weights = None

        for i in range(1, len(dates)):
            date = dates[i]
            prev_date = dates[i - 1]

            if date > end_date:
                break
            
            # Compute return using previous day's weights
            if date >= start_date:
                if len(values) == 0:
                    values.append(index_level)
                else:
                    daily_ret = 0.0
                    for s, w in prev_weights.items():
                        daily_ret += w * (df.loc[date, s] / df.loc[prev_date, s] - 1)
                    index_level *= (1 + daily_ret)
                    values.append(index_level)

            # Find First Business Day of month
            prev_month = prev_date.month
            curr_month = date.month

            if curr_month != prev_month:
                # Last business day of previous month
                prev_month_dates = dates[dates < date]
                prev_month_end = prev_month_dates.max()
                snapshot = df.loc[prev_month_end]
                top3 = snapshot.sort_values(ascending=False).head(3).index.tolist()
                pending_weights = {top3[0]: 0.5, top3[1]: 0.25, top3[2]: 0.25}
           
            # Apply after close of 1st business day of the month
            if pending_weights is not None:
                weights = pending_weights
                pending_weights = None
            prev_weights = weights.copy()

        result_dates = dates[(dates >= start_date) & (dates <= end_date)][:len(values)]
        self.index_series = pd.Series(values, index=result_dates)

    def export_values(self, file_name: str) -> None:
        out = self.index_series.reset_index()
        out.columns = ["Date", "index_level"]
        out["Date"] = out["Date"].dt.strftime("%d/%m/%Y")
        out.to_csv(file_name, index=False)