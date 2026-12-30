const { NEXUS_API_KEY, NEXUS_GAME_DOMAIN, NEXUS_MOD_ID, NEXUS_FILE_ID, EXPECTED_PAGE_NAME, EXPECTED_FILE_NAME, EXPECTED_MAIN_NAME, UPLOAD_MODE, MOD_FILE_CATEGORY }=process.env;
function check(ok,msg){if(!ok)throw new Error(msg);}
check(NEXUS_API_KEY && NEXUS_GAME_DOMAIN==="dragonquestbuilders2","Missing API key or wrong game");
check(/^[1-9][0-9]*$/.test(NEXUS_MOD_ID||"") && !["8","9"].includes(NEXUS_MOD_ID),"Invalid translation page");
check(EXPECTED_PAGE_NAME && EXPECTED_FILE_NAME && EXPECTED_MAIN_NAME,"Missing exact Nexus group/page names");
check(["first","update"].includes(UPLOAD_MODE),"Unsupported publication mode");
check(UPLOAD_MODE==="first"?!NEXUS_FILE_ID:/^[1-9][0-9]*$/.test(NEXUS_FILE_ID||""),"First/update mode does not match file ID configuration");
async function get(route) {
  const r=await fetch("https://api.nexusmods.com/v3"+route,{headers:{apikey:NEXUS_API_KEY,"User-Agent":"AcTePuKc/DQB2-Bulgarian-Localization"},redirect:"error"});
  check(r.ok,"Nexus preflight HTTP "+r.status);
  return (await r.json()).data;
}
const page=await get("/games/dragonquestbuilders2/mods/"+encodeURIComponent(NEXUS_MOD_ID));
check(page?.id && String(page.game_scoped_id)===NEXUS_MOD_ID && page.name===EXPECTED_PAGE_NAME,"Nexus page ID/name mismatch");
const data=await get("/mods/"+encodeURIComponent(page.id)+"/files");
check(Array.isArray(data?.mod_files),"Unknown Nexus file list format");
const groups=data.mod_files;
if(UPLOAD_MODE==="first"){
  check(!groups.some(f=>f.name===EXPECTED_FILE_NAME),"File group exists; configure its permanent ID instead");
  check(MOD_FILE_CATEGORY==="main"?groups.length===0:groups.some(f=>f.name===EXPECTED_MAIN_NAME),"Existing main group is not verified");
} else {
  const group=groups.find(f=>String(f.id)===NEXUS_FILE_ID);
  check(group && group.name===EXPECTED_FILE_NAME,"File-group ID/name mismatch");
}
console.log("Nexus page and file group verified.");
