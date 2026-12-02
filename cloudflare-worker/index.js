const reply=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{"content-type":"application/json"}});
async function tg(env,method,data){
 const r=await fetch("https://api.telegram.org/bot"+env.BOT_TOKEN+"/"+method,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(data)});
 const j=await r.json(); if(!r.ok||!j.ok) throw new Error(JSON.stringify(j)); return j;
}
async function feedback(env,category,decision,video_id){
 if(!env.GITHUB_TOKEN||!env.GH_REPO)return false;
 const r=await fetch("https://api.github.com/repos/"+env.GH_REPO+"/dispatches",{method:"POST",headers:{"authorization":"Bearer "+env.GITHUB_TOKEN,"accept":"application/vnd.github+json","content-type":"application/json","x-github-api-version":"2022-11-28","user-agent":"LOLMOTION-Worker"},body:JSON.stringify({event_type:"lolmotion_feedback",client_payload:{category,decision,video_id}})});
 if(!r.ok)throw new Error("GitHub dispatch "+r.status+" "+await r.text()); return true;
}
export default {async fetch(request,env){
 const u=new URL(request.url);
 if(request.method==="GET"&&u.pathname==="/health")return reply({service:"LOLMOTION approval webhook",status:"ok"});
 if(request.method==="POST"&&u.pathname==="/generate-image"){
  const auth=request.headers.get("Authorization")||"";
  if(!env.BOT_TOKEN||auth!=="Bearer "+env.BOT_TOKEN)return reply({error:"unauthorized"},401);
  if(!env.AI)return reply({error:"Workers AI binding AI is not configured"},503);
  let body;try{body=await request.json()}catch{return reply({error:"invalid JSON"},400)}
  const prompt=String(body.prompt||"").trim();
  if(!prompt||prompt.length>10000)return reply({error:"prompt must contain 1-10000 characters"},400);
  try{
   const result=await env.AI.run("@cf/black-forest-labs/flux-1-schnell",{prompt,steps:4});
   if(!result||!result.image)return reply({error:"Workers AI returned no image"},502);
   return reply({image:result.image,model:"@cf/black-forest-labs/flux-1-schnell"});
  }catch(error){console.error("Workers AI image generation failed:",error);return reply({error:"image generation failed",detail:String(error).slice(0,500)},502)}
 }
 if(request.method!=="POST"||u.pathname!=="/telegram-webhook")return reply({error:"not found"},404);
 if(request.headers.get("X-Telegram-Bot-Api-Secret-Token")!==env.TELEGRAM_WEBHOOK_SECRET)return reply({error:"unauthorized"},401);
 const update=await request.json(),q=update.callback_query;if(!q)return reply({ok:true,ignored:true});
 const m=/^(approve|reject):([A-Za-z0-9_-]{1,40})$/.exec(q.data||"");
 if(!m){await tg(env,"answerCallbackQuery",{callback_query_id:q.id,text:"درخواست نامعتبر است"});return reply({ok:true,ignored:true});}
 const chat=String(q.message?.chat?.id||"");
 if(!env.OWNER_CHAT_ID||chat!==String(env.OWNER_CHAT_ID)){await tg(env,"answerCallbackQuery",{callback_query_id:q.id,text:"این دکمه برای مدیر صفحه نیست",show_alert:true});return reply({ok:true,ignored:true});}
 const decision=m[1],video_id=m[2],category=/دسته:\s*([a-z_]+)/i.exec(q.message?.caption||"")?.[1]||"unknown";
 const record={video_id,decision,category,decided_at:new Date().toISOString(),telegram_user_id:q.from?.id||null,chat_id:chat,message_id:q.message?.message_id||null};
 await env.APPROVALS.put(video_id,JSON.stringify(record));
 let synced=false;try{synced=await feedback(env,category,decision,video_id)}catch(e){console.error(e)}
 const label=decision==="approve"?"تأیید شد؛ آماده اتصال به انتشار TikTok":"رد شد؛ بازخورد ثبت شد";
 await tg(env,"answerCallbackQuery",{callback_query_id:q.id,text:label,show_alert:true});
 if(q.message?.message_id)await tg(env,"editMessageCaption",{chat_id:chat,message_id:q.message.message_id,caption:((q.message.caption||"LOLMOTION")+"\n\n"+(decision==="approve"?"✅ تأیید شد":"❌ رد شد")).slice(0,1024),reply_markup:{inline_keyboard:[]}});
 return reply({ok:true,feedback_synced:synced,...record});
}};
