import React,{useEffect,useState} from "react";
import {get} from "./api";
export const money = n => n == null ? "—" : new Intl.NumberFormat("en-GB",{style:"currency",currency:"GBP",maximumFractionDigits:2}).format(n);
export const num = n => n == null ? "—" : Number(n).toLocaleString("en-GB");
export function useData(path,params={}) {
  const [data,setData]=useState(null), [error,setError]=useState("");
  const key=JSON.stringify(params);
  useEffect(()=>{let active=true;setData(null);setError("");get(path,JSON.parse(key)).then(d=>{if(active)setData(d)}).catch(e=>{if(active)setError(e.message)});return()=>{active=false}},[path,key]);
  return {data,error};
}
export function Status({data,error,children}) {
  if(error)return <div className="notice error">{error}. Check the FastAPI server.</div>;
  if(data===null)return <div className="notice">Loading historical data…</div>;
  return children;
}
export function KPI({label,value,sub}) {return <article className="kpi"><span>{label}</span><strong>{value}</strong>{sub&&<small>{sub}</small>}</article>}
export function Table({rows,columns}) {
  if(!rows?.length)return <p className="notice">No matching records.</p>;
  return <div className="table-wrap"><table><thead><tr>{columns.map(c=><th key={c.key}>{c.label}</th>)}</tr></thead>
  <tbody>{rows.map((row,i)=><tr key={i}>{columns.map(c=><td key={c.key}>{c.format?c.format(row[c.key]):(row[c.key]??"—")}</td>)}</tr>)}</tbody></table></div>
}
export function Search({value,onChange,placeholder="Search..."}){return <input className="search" value={value} onChange={e=>onChange(e.target.value)} placeholder={placeholder} aria-label={placeholder}/>}
export function Panel({title,children}){return <section className="panel"><h2>{title}</h2>{children}</section>}
