import pandas as pd
import numpy as np
import datetime as dt


class IndexModel:
    def __init__(self) -> None:
        df = pd.read_csv("data_sources/stock_prices.csv")
        df["Date"] = pd.to_datetime(df["Date"], dayfirst=True)
        df = df.sort_values("Date").set_index("Date")
        self.prices = df
        self.index_series = None

    def calc_index_level(self, start_date: dt.date, end_date: dt.date):
        prices = self.prices.copy()
        start_date = pd.to_datetime(start_date)
        end_date = pd.to_datetime(end_date)

        # find daily return
        rets = prices.pct_change().fillna(0.0)
        dates = prices.index
        stocks = prices.columns
        n = len(stocks)

        weights = np.ones(n) / n
        index_level = 100.0
        values = []
        out_dates = []
        seen_month = set()

        for i in range(1, len(dates)):
            date = dates[i]
            if date > end_date:
                break

            # apply return
            if date >= start_date:
                r = rets.iloc[i].values
                index_level *= (1 + np.dot(weights, r))
                values.append(index_level)
                out_dates.append(date)

            # rebalance ONLY on first trading day of each month
            month_key = (date.year, date.month)

            if month_key not in seen_month:
                seen_month.add(month_key)

                # use from last trading day of previous month
                prev_month_data = prices[prices.index < date]
                snapshot = prev_month_data.iloc[-1]
                top3 = snapshot.nlargest(3).index

                w = np.zeros(n)
                col_index = {c: idx for idx, c in enumerate(stocks)}

                w[col_index[top3[0]]] = 0.5
                w[col_index[top3[1]]] = 0.25
                w[col_index[top3[2]]] = 0.25

                # Apply starting from second business day of the month
                if i + 1 < len(dates):
                    weights = w

        self.index_series = pd.Series(values, index=out_dates)
        return self.index_series

    def export_values(self, file_name: str) -> None:
        out = self.index_series.reset_index()
        out.columns = ["Date", "index_level"]
        out["Date"] = out["Date"].dt.strftime("%d/%m/%Y")
        out.to_csv(file_name, index=False)