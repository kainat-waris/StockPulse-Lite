"""One-month-ahead product NET revenue forecast; chronological holdout."""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from backend.analytics import load_data

ROOT = Path(__file__).resolve().parent
FEATURES = ["lag_1","lag_2","rolling_mean_3","month_number","time_index"]
def train():
    df = load_data()
    df = df[df.transaction_type.isin(["merchandise_sale","merchandise_return"]) & ~df.is_incomplete_month].copy()
    df["month"] = df.transaction_datetime.dt.to_period("M")
    months = pd.period_range(df.month.min(),df.month.max(),freq="M")
    revenue = df.groupby(["product_id","month"]).net_revenue.sum().unstack("month").reindex(columns=months)
    # Grid contains only months from first observed SALE, not before product introduction.
    first_sale = df[df.transaction_type.eq("merchandise_sale")].groupby("product_id").month.min()
    rows = []
    for product_id, values in revenue.iterrows():
        if product_id not in first_sale.index: continue
        series = values.loc[first_sale[product_id]:].fillna(0)
        frame = pd.DataFrame({"product_id":product_id,"month":series.index,"target":series.values})
        frame["lag_1"] = frame.target.shift(1)
        frame["lag_2"] = frame.target.shift(2)
        frame["rolling_mean_3"] = frame.target.shift(1).rolling(3).mean()
        frame["month_number"] = frame.month.dt.month
        frame["time_index"] = (frame.month.dt.year-2009)*12+frame.month.dt.month-12
        rows.append(frame)
    features = pd.concat(rows,ignore_index=True).dropna(subset=FEATURES)
    # Last four full months are held out, all earlier rows train the model.
    cutoff = months[-4]
    training = features[features.month<cutoff]
    test = features[features.month>=cutoff].copy()
    model=LinearRegression()
    model.fit(training[FEATURES],training.target)
    test["prediction"]=model.predict(test[FEATURES])
    test["baseline"]=test.lag_1
    def score(pred):
        return {"MAE":round(float(mean_absolute_error(test.target,pred)),2),"RMSE":round(float(np.sqrt(mean_squared_error(test.target,pred))),2),"R2":round(float(r2_score(test.target,pred)),4)}
    errors = (test.target-test.prediction).abs()
    error90 = float(errors.quantile(.90))
    metrics={"model":score(test.prediction),"baseline":score(test.baseline),"train_rows":len(training),"test_rows":len(test),"first_test_month":str(cutoff),"last_test_month":str(months[-1]),"target":"monthly net merchandise revenue","absolute_error_p90":round(error90,2),"note":"One-step walk-forward evaluation using actual prior-month data. Missing observed months after first sale are recorded zero sales, not proof of availability. Error band is a heuristic, not a calibrated prediction interval."}
    next_month=months[-1]+1
    latest=[]
    for product_id,values in revenue.iterrows():
        if product_id not in first_sale.index or first_sale[product_id]>months[-3]: continue
        series=values.loc[first_sale[product_id]:].fillna(0)
        if len(series)<3: continue
        latest.append({"product_id":product_id,"lag_1":series.iloc[-1],"lag_2":series.iloc[-2],"rolling_mean_3":series.iloc[-3:].mean(),"month_number":next_month.month,"time_index":(next_month.year-2009)*12+next_month.month-12})
    future=pd.DataFrame(latest)
    future["prediction"]=model.predict(future[FEATURES])
    future["baseline"]=future.lag_1
    future["lower_heuristic"]=future.prediction-error90
    future["upper_heuristic"]=future.prediction+error90
    future["month"]=str(next_month)
    names=df.groupby("product_id").display_name.first()
    future["product_name"]=future.product_id.map(names)
    future.round(2).to_csv(ROOT/"models/forecast.csv",index=False)
    test.assign(month=test.month.astype(str)).to_csv(ROOT/"models/test_predictions.csv",index=False)
    features.assign(month=features.month.astype(str)).to_parquet(ROOT/"models/monthly_features.parquet",index=False)
    joblib.dump(model,ROOT/"models/linear_regression.joblib")
    (ROOT/"models/metrics.json").write_text(json.dumps(metrics,indent=2))
    print(json.dumps(metrics,indent=2))
    return metrics
if __name__=="__main__": train()
