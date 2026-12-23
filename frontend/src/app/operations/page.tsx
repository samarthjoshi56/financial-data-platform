"use client";
import { useState } from "react";
import { UploadCloud, Play, AlertTriangle, CheckCircle2, FileText, RefreshCw } from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
type FeedResult = { batch_ref:string; source_name:string; status:string; rows_received:number; rows_accepted:number; rows_rejected:number; duplicate_submission?:boolean };
type Recon = { batch_ref:string; status:string; processor_count?:number; ledger_count?:number; matched_count?:number; exception_count?:number; exceptions:Array<{id:number|null;transaction_ref:string;exception_type:string;processor_amount:number|null;ledger_amount:number|null}> };
export default function OperationsPage(){
 const [batch,setBatch]=useState("demo-001");
 const [processor,setProcessor]=useState<File|null>(null);
 const [ledger,setLedger]=useState<File|null>(null);
 const [feeds,setFeeds]=useState<FeedResult[]>([]);
 const [recon,setRecon]=useState<Recon|null>(null);
 const [busy,setBusy]=useState("");
 const [error,setError]=useState("");
 async function upload(source:"processor"|"ledger",file:File|null){
  if(!file){setError("Select the "+source+" CSV file first.");return;}
  setBusy(source);setError("");setRecon(null);
  try{
   const form=new FormData();form.append("file",file);
   const response=await fetch(`${API}/api/v1/feeds/${source}?batch_ref=${encodeURIComponent(batch)}`,{method:"POST",body:form});
   const body=await response.json();if(!response.ok)throw new Error(body.detail||"Upload failed");
   setFeeds(old=>[...old.filter(x=>!(x.source_name===source&&x.batch_ref===batch)),body]);
  }catch(e){setError(e instanceof Error?e.message:"Upload failed");}finally{setBusy("");}
 }
 async function resolve(id:number){\n  const note=window.prompt("Resolution note (required):"); if(!note||note.trim().length<3)return;\n  setBusy("resolve");setError("");\n  try{const response=await fetch(`${API}/api/v1/exceptions/${id}/resolve`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({note})});const body=await response.json();if(!response.ok)throw new Error(body.detail||"Could not resolve exception");await reconcile();}\n  catch(e){setError(e instanceof Error?e.message:"Could not resolve exception");}finally{setBusy("");}\n }\n async function reconcile(){
  setBusy("reconcile");setError("");
  try{
   const response=await fetch(`${API}/api/v1/reconciliation/run?batch_ref=${encodeURIComponent(batch)}`,{method:"POST"});
   const body=await response.json();if(!response.ok)throw new Error(body.detail||"Reconciliation failed");
   setRecon(body);
  }catch(e){setError(e instanceof Error?e.message:"Reconciliation failed");}finally{setBusy("");}
 }
 const money=(n:number|null)=>n===null?"—":new Intl.NumberFormat("en-US",{style:"currency",currency:"USD"}).format(n);
 return <main className="min-h-screen bg-[#f5f5f7] px-5 py-10 text-[#1d1d1f] md:px-10">
  <div className="mx-auto max-w-6xl">
   <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
    <div><p className="mb-2 text-xs font-semibold uppercase tracking-[.16em] text-[#777]">Financial data platform / operations</p><h1 className="text-3xl font-semibold tracking-tight">Feed reconciliation</h1><p className="mt-2 text-sm text-[#6e6e73]">Load independent source files. Compare the processor with the internal settlement ledger.</p></div>
    <a href="/" className="rounded-full border border-[#d2d2d7] bg-white px-4 py-2 text-sm">Back to overview</a>
   </div>
   <section className="mb-6 rounded-2xl border border-[#e5e5e7] bg-white p-5 shadow-sm">
    <label className="mb-2 block text-sm font-medium">Batch reference</label>
    <input value={batch} onChange={e=>setBatch(e.target.value)} maxLength={80} className="w-full max-w-sm rounded-xl border border-[#d2d2d7] px-3 py-2 text-sm outline-none focus:border-[#0071e3]"/>
    <p className="mt-2 text-xs text-[#86868b]">Use the same reference for both source files.</p>
   </section>
   <section className="grid gap-5 md:grid-cols-2">
    {(["processor","ledger"] as const).map(source=><div key={source} className="rounded-2xl border border-[#e5e5e7] bg-white p-5 shadow-sm">
     <div className="mb-4 flex items-center gap-3"><div className="rounded-xl bg-[#f5f5f7] p-3"><FileText size={20}/></div><div><h2 className="font-semibold capitalize">{source} feed</h2><p className="text-xs text-[#86868b]">{source==="processor"?"External payment processor records":"Internal settlement ledger records"}</p></div></div>
     <label className="flex min-h-32 cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-[#c7c7cc] bg-[#fafafa] px-4 text-center">
      <UploadCloud size={22} className="mb-2 text-[#6e6e73]"/><span className="text-sm font-medium">{source==="processor"?(processor?.name||"Choose processor CSV"):(ledger?.name||"Choose ledger CSV")}</span><span className="mt-1 text-xs text-[#86868b]">CSV only · max 10 MB</span>
      <input type="file" accept=".csv,text/csv" className="hidden" onChange={e=>source==="processor"?setProcessor(e.target.files?.[0]||null):setLedger(e.target.files?.[0]||null)}/>
     </label>
     <button onClick={()=>upload(source,source==="processor"?processor:ledger)} disabled={!!busy||!batch.trim()} className="mt-4 flex w-full items-center justify-center gap-2 rounded-full bg-[#0071e3] px-4 py-2.5 text-sm font-medium text-white disabled:opacity-40"><UploadCloud size={15}/>{busy===source?"Uploading…":"Upload "+source+" feed"}</button>
     {feeds.filter(x=>x.source_name===source&&x.batch_ref===batch).map(x=><p key={x.source_name} className="mt-3 text-xs text-[#267a42]">{x.rows_accepted} accepted · {x.rows_rejected} rejected · {x.status}</p>)}
    </div>)}
   </section>
   <section className="mt-5 rounded-2xl border border-[#e5e5e7] bg-white p-5 shadow-sm">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-semibold">Run reconciliation</h2><p className="mt-1 text-sm text-[#6e6e73]">Match by transaction reference, currency, and amount. Default amount tolerance: $0.01.</p></div><button onClick={reconcile} disabled={!!busy||!batch.trim()} className="flex items-center gap-2 rounded-full bg-[#1d1d1f] px-5 py-2.5 text-sm font-medium text-white disabled:opacity-40"><Play size={14}/>{busy==="reconcile"?"Comparing…":"Run comparison"}</button></div>
    {error&&<p className="mt-4 rounded-xl bg-red-50 p-3 text-sm text-red-700"><AlertTriangle size={15} className="mr-2 inline"/>{error}</p>}
   </section>
   {recon&&<section className="mt-5 rounded-2xl border border-[#e5e5e7] bg-white p-5 shadow-sm">
    <div className="mb-5 flex items-center gap-2"><CheckCircle2 size={19} className={recon.status==="matched"?"text-green-600":"text-amber-600"}/><h2 className="font-semibold">Result: {recon.status.replaceAll("_"," ")}</h2></div>
    {recon.status==="awaiting_both_feeds"?<p className="text-sm text-[#6e6e73]">Upload both feeds with this batch reference before comparison.</p>:<div className="mb-5 grid grid-cols-2 gap-3 md:grid-cols-4">{[["Processor rows",recon.processor_count],["Ledger rows",recon.ledger_count],["Matched",recon.matched_count],["Exceptions",recon.exception_count]].map(([label,value])=><div key={String(label)} className="rounded-xl bg-[#f5f5f7] p-4"><p className="text-xs text-[#6e6e73]">{label}</p><p className="mt-1 text-2xl font-semibold">{value??0}</p></div>)}</div>}
    {!!recon.exceptions?.length&&<div className="overflow-x-auto"><table className="w-full min-w-[620px] text-left text-sm"><thead className="border-b text-xs text-[#86868b]"><tr><th className="py-3">Transaction</th><th>Exception</th><th>Processor</th><th>Ledger</th><th>Action</th></tr></thead><tbody>{recon.exceptions.map(row=><tr key={row.transaction_ref+row.exception_type} className="border-b last:border-0"><td className="py-3 font-medium">{row.transaction_ref}</td><td><span className="rounded-full bg-amber-50 px-2.5 py-1 text-xs text-amber-800">{row.exception_type.replaceAll("_"," ")}</span></td><td>{money(row.processor_amount)}</td><td>{money(row.ledger_amount)}</td><td>{row.id!==null&&<button onClick={()=>resolve(row.id!)} className="rounded-full border border-[#d2d2d7] px-3 py-1 text-xs">Resolve</button>}</td></tr>)}</tbody></table></div>}
   </section>}
   <p className="mt-8 text-xs text-[#86868b]">Synthetic demonstration data only. Do not upload real payment card or customer data.</p>
  </div>
 </main>;
}
