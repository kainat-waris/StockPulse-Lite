import React,{useState} from "react";
import {createRoot} from "react-dom/client";
import {Overview,Trends,Products,Countries,Customers,Transactions,Forecast,Quality,Assistant} from "./pages";
import {useData} from "./components";
import "./style.css";
const pages={Overview,Trends,Products,Countries,Customers,Transactions,Forecast,Quality,Assistant};
function App(){
 const [page,setPage]=useState("Overview");
 const [filters,setFilters]=useState({start:"2009-12-01",end:"2011-12-09",country:""});
 const options=useData("/country-options");
 const Page=pages[page];
 function update(name,value){setFilters(prev=>({...prev,[name]:value}))}
 const invalid=filters.start>filters.end;
 return <div className="app"><aside><div className="brand"><span className="mark">SP</span><b>StockPulse Lite</b></div><small>RETAIL INTELLIGENCE</small><nav>{Object.keys(pages).map(name=><button key={name} className={page===name?"active":""} onClick={()=>setPage(name)}>{name==="Quality"?"Data quality":name==="Assistant"?"Retail assistant":name}</button>)}</nav><div className="sidebar-note">Online Retail II<br/>2009–2011 · GBP</div></aside><main><header><div><h1>{page==="Quality"?"Data quality":page==="Assistant"?"Retail assistant":page}</h1><p>Historical merchandise performance</p></div></header>{!["Forecast","Quality"].includes(page)&&<div className="filterbar"><label>From<input type="date" min="2009-12-01" max="2011-12-09" value={filters.start} onChange={e=>update("start",e.target.value)}/></label><label>To<input type="date" min="2009-12-01" max="2011-12-09" value={filters.end} onChange={e=>update("end",e.target.value)}/></label><label>Country<select value={filters.country} onChange={e=>update("country",e.target.value)}><option value="">All countries</option>{(options.data||[]).map(c=><option key={c}>{c}</option>)}</select></label><button onClick={()=>setFilters({start:"2009-12-01",end:"2011-12-09",country:""})}>Reset</button></div>}{invalid?<p className="error">Start date must precede end date.</p>:<Page key={page+JSON.stringify(filters)} filters={filters}/>}<footer>Merchandise revenue only · No cost or inventory balances in source data.</footer></main></div>
}
createRoot(document.getElementById("root")).render(<App/>);
