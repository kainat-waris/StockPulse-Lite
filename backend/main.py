"""Run from project root: python -m uvicorn backend.main:app --reload"""
from pathlib import Path
import json
from datetime import date
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import pandas as pd
from backend import analytics as a
from backend.assistant import answer

ROOT=Path(__file__).resolve().parents[1]
app=FastAPI(title="StockPulse Lite API",version="1.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],allow_methods=["GET","POST"],allow_headers=["*"])

def data(start,end,country):
    if start and end and start>end: raise HTTPException(400,"Start date must precede end date")
    return a.filter_data(start,end,country)
@app.get("/health")
def health(): return {"status":"ok"}
@app.get("/overview")
def overview(start:date|None=None,end:date|None=None,country:str|None=None): return a.overview(data(start,end,country))
@app.get("/trends")
def trends(start:date|None=None,end:date|None=None,country:str|None=None): return a.records(a.trends(data(start,end,country)))
@app.get("/products")
def products(start:date|None=None,end:date|None=None,country:str|None=None): return a.records(a.products(data(start,end,country)))
@app.get("/countries")
def countries(start:date|None=None,end:date|None=None,country:str|None=None): return a.records(a.countries(data(start,end,country)))
@app.get("/country-options")
def country_options(): return sorted(a.load_data().country.dropna().unique().tolist())
@app.get("/customers")
def customers(start:date|None=None,end:date|None=None,country:str|None=None):
    df=data(start,end,country)
    return {"summary":a.overview(df),"distribution":a.records(a.order_value_distribution(df)),"customers":a.records(a.customers(df))}
@app.get("/watchlist")
def watchlist(end:date|None=None,country:str|None=None):
    return a.records(a.watchlist(data(None,end,country),end))
@app.get("/transactions")
def transactions(start:date|None=None,end:date|None=None,country:str|None=None,search:str="",page:int=Query(1,ge=1),limit:int=Query(50,ge=1,le=100)):
    df=data(start,end,country)
    if search:
        match=df.invoice_id.str.contains(search,case=False,regex=False,na=False)|df.product_id.str.contains(search,case=False,regex=False,na=False)|df.display_name.str.contains(search,case=False,regex=False,na=False)
        df=df[match]
    df=df.sort_values("transaction_datetime",ascending=False)
    return {"total":len(df),"rows":a.records(df.iloc[(page-1)*limit:page*limit])}
@app.get("/forecast")
def forecast(product_id:str|None=None):
    f=pd.read_csv(ROOT/"models/forecast.csv",dtype={"product_id":"string"})
    if product_id: f=f[f.product_id.eq(product_id)]
    return {"metrics":json.loads((ROOT/"models/metrics.json").read_text()),"forecasts":a.records(f.sort_values("prediction",ascending=False))}
@app.get("/quality")
def quality(): return json.loads((ROOT/"reports/cleaning_summary.json").read_text())
@app.get("/export")
def export(start:date|None=None,end:date|None=None,country:str|None=None):
    csv=a.products(data(start,end,country)).to_csv(index=False)
    return StreamingResponse(iter([csv]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=product_performance.csv"})
class Question(BaseModel):
    question:str
    start:date|None=None
    end:date|None=None
    country:str|None=None
@app.post("/assistant")
def assistant(q:Question):
    if q.start and q.end and q.start>q.end: raise HTTPException(400,"Invalid date range")
    return answer(q.question,q.start,q.end,q.country)
