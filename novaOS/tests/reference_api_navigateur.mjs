/* Offline browser acceptance. Node built-ins and an already installed Chromium. */
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {once} from "node:events";
import {mkdtemp, rm} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {setTimeout as sleep} from "node:timers/promises";

const binary = process.env.CHROMIUM;
const tmp = process.env.NOVAOS_TMPDIR;
if (!binary || !tmp) throw Error("CHROMIUM et NOVAOS_TMPDIR requis");
const directory = fileURLToPath(new URL("../docs/api-publiques/reference/", import.meta.url));
const profile = await mkdtemp(path.join(tmp, "api-chromium-"));
const browser = spawn(binary, [
  "--headless", "--disable-background-networking", "--disable-component-update", "--no-first-run",
  "--no-default-browser-check", "--disable-sync", "--disable-extensions", "--remote-debugging-pipe",
  "--user-data-dir=" + profile, "about:blank"
], {stdio: ["ignore","ignore","ignore","pipe","pipe"]});
const done = once(browser,"exit");
let input = "", sequence = 0, session;
const calls = new Map(), remote = new Set(), failures = [];
function command(method, params = {}, sessionId) {
  const id = ++sequence;
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => { calls.delete(id); reject(Error("timeout " + method)); }, 12000);
    calls.set(id, reply => {
      clearTimeout(timeout);
      if (reply.error) reject(Error(JSON.stringify(reply.error)));
      else resolve(reply.result);
    });
    browser.stdio[3].write(JSON.stringify({id,method,params,sessionId}) + "\0");
  });
}
browser.stdio[4].setEncoding("utf8");
browser.stdio[4].on("data", chunk => {
  input += chunk;
  for (;;) {
    const p = input.indexOf("\0");
    if (p < 0) break;
    const msg = JSON.parse(input.slice(0,p));
    input = input.slice(p+1);
    if (msg.id) { calls.get(msg.id)?.(msg); calls.delete(msg.id); }
    if (msg.sessionId !== session) continue;
    if (msg.method === "Network.requestWillBeSent" && /^https?:/.test(msg.params.request.url))
      remote.add(msg.params.request.url);
    if (msg.method === "Runtime.exceptionThrown")
      failures.push(msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text);
  }
});
const run = (method, params) => command(method, params, session);
async function evaluate(expression) {
  const response = await run("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
  if (response.exceptionDetails) throw Error(response.exceptionDetails.exception?.description);
  return response.result.value;
}
async function expect(expression) {
  for (let i=0; i<(online ? 1200 : 240); i++) {
    if (await evaluate(expression)) return;
    await sleep(50);
  }
  throw Error("condition non satisfaite : " + expression);
}
// The production check only reads the public documentation and never submits data.
const online = process.argv.includes("--public");
const origin = "https://docs.novaos.fr";
const base = online ? origin+"/" : pathToFileURL(path.join(directory,"index.html")).href;
const publicOrLocal = filename => new URL(filename,base).href;
try {
  const {targetId} = await command("Target.createTarget",{url:"about:blank"});
  ({sessionId:session} = await command("Target.attachToTarget",{targetId,flatten:true}));
  await run("Network.enable");
  if (!online) await run("Network.emulateNetworkConditions",{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
  await run("Runtime.enable");
  await run("Page.navigate",{url:base});
  await expect("document.querySelectorAll('#results li').length===48 && window.NOVA_CORPUS?.total > 0");
  const initial=await evaluate("NOVA_INDEX.entries.length");
  const combined=await evaluate("NOVA_CORPUS.total");
  const observations=await evaluate("NOVA_CORPUS.totalObservations");
  const totalCorrect=lang=>"document.getElementById('total')?.textContent==="+JSON.stringify(
    combined.toLocaleString(lang)+" "+(lang==="fr"?"identifiants":"identifiers")+" · "+observations.toLocaleString(lang)+" observations");
  await expect(totalCorrect("fr"));
  assert.equal(await evaluate("document.forms.length"),1);
  assert.equal(await evaluate("location.pathname"),new URL(base).pathname);
  await evaluate("document.getElementById('next').click()");
  await expect("location.hash.includes('page=2') && !document.getElementById('prev').disabled");
  await run("Page.navigate",{url:publicOrLocal("index.en.html")});
  await expect(totalCorrect("en"));
  await run("Page.navigate",{url:base+"#reference"});
  await expect("document.getElementById('searchForm') && document.querySelectorAll('#results li').length===48");
  const oldFilter=new URLSearchParams({system:"POSIX",component:"POSIX.1",module:"unistd.h",version:"POSIX.1 · 2017",
    domain:"System, processes and source ABI",q:"posix.read",letter:"R"});
  await run("Page.navigate",{url:base+"#"+oldFilter});
  await expect("document.querySelector('#results a')?.textContent==='read'");
  await evaluate("document.querySelector('#results a').click()");
  await expect("document.getElementById('observation')?.selectedOptions[0]?.textContent.includes('2017') && document.getElementById('fields').innerText.includes('ssize_t read(')");
  await evaluate("document.getElementById('language').click()");
  await expect("document.documentElement.lang==='en' && document.getElementById('fields')?.innerText.includes('ssize_t read(')");
  await evaluate("document.getElementById('back').click()");
  await expect("document.getElementById('q').value==='posix.read' && document.getElementById('edition').value.includes('2017') && document.getElementById('component').value==='POSIX.1'");
  await run("Page.navigate",{url:base+"#id=nova.process.self"});
  await expect("document.getElementById('fields')?.innerText.includes('fn current_process_id()') && document.getElementById('fields')?.innerText.includes('Obtenir le PID')");
  await run("Page.navigate",{url:base+"#id=node.fs.rmdir.option.recursive"});
  await expect("document.getElementById('fields')?.innerText.includes('25.0.0') && [...document.querySelectorAll('#fields a')].some(a=>a.textContent==='node.fs.rm')");
  await evaluate("document.getElementById('observation').value='2';document.getElementById('observation').dispatchEvent(new Event('change'))");
  await expect("document.getElementById('fields').innerText.includes('documentation-deprecation')");
  await run("Page.navigate",{url:base+"#id=api.inconnue"});
  await expect("document.getElementById('error')?.textContent.includes('inconnu')");
  for (const [page, label] of [["index.html", "sans fiche historique"], ["index.en.html", "no corresponding historical card"]]) {
    await run("Page.navigate",{url:publicOrLocal(page)+"#id=nova.ipc.flux_tcp.ACCEPT"});
    await expect("document.getElementById('fields')?.innerText.includes("+JSON.stringify(label)+")");
    const href = await evaluate("[...document.querySelectorAll('#fields a')].find(a=>a.textContent==='nova.network.tcp-accept')?.href");
    assert.equal(href,"https://github.com/NaviStorm/NovaOS/blob/accf28479ba381577ac6ab9e572b28e95fdbc26c/novaOS/docs/api-publiques/registre.csv#L226");
  }
  const full=publicOrLocal("catalogue.fr.html");
  const lookup=new URLSearchParams({provider:"SQLite",q:"sqlite3_libversion_number"});
  await run("Page.navigate",{url:full+"#"+lookup});
  await expect("document.querySelector('#results a')?.textContent==='sqlite3_libversion_number'");
  await evaluate("[...document.querySelectorAll('#results li')].find(li=>li.dataset.kind==='c.func').querySelector('a').click()");
  await expect("document.getElementById('facts')?.innerText.includes('version numérique')");
  const stable=await evaluate("new URLSearchParams(location.hash.slice(1)).get('id')");
  await evaluate("document.getElementById('language').click()");
  await expect("document.documentElement.lang==='en' && document.getElementById('facts')?.innerText.includes('numeric version')");
  await run("Page.navigate",{url:base+"#"+new URLSearchParams({id:stable})});
  await expect("document.getElementById('facts')?.innerText.includes('sqlite3_libversion_number')");
  await run("Page.navigate",{url:full+"#"+new URLSearchParams({provider:"Khronos",module:"Vulkan",edition:"1.4.363",q:"vkCreateInstance"})});
  await expect("document.querySelector('#results a')?.textContent==='vkCreateInstance'");
  await evaluate("document.querySelector('#results a').click()");
  await expect("document.querySelector('#observation')?.selectedOptions[0]?.textContent.includes('1.4.363') && document.getElementById('facts')?.innerText.includes('VK_ERROR_OUT_OF_HOST_MEMORY')");
  await run("Page.navigate",{url:full+"#"+new URLSearchParams({provider:"SQLite",q:"<img onerror=test>"})});
  await expect("document.querySelector('#count')?.textContent==='0 identifiants' && !document.querySelector('#results img')");
  await run("Page.navigate",{url:publicOrLocal("catalogue.en.html")+"#id=nova.process.self"});
  await expect("document.documentElement.lang==='en' && document.getElementById('fields')?.innerText.includes('fn current_process_id()')");
  await run("Page.navigate",{url:base+"#provider=SQLite"});
  await expect("document.querySelectorAll('#results li').length>0 && document.getElementById('provider').value==='SQLite'");
  await evaluate("document.getElementById('q').value='sqlite3_libversion_number';document.getElementById('searchForm').requestSubmit()");
  await expect("location.hash.includes('q=sqlite3_libversion_number') && document.querySelector('#count')?.textContent==='2 identifiants'");
  await evaluate("const a=document.getElementById('arch');a.value='aarch64-linux-gnu';a.dispatchEvent(new Event('change',{bubbles:true}))");
  await expect("location.hash.includes('arch=aarch64-linux-gnu') && document.querySelector('#count')?.textContent==='2 identifiants'");
  await evaluate("[...document.querySelectorAll('#results li')].find(li=>li.dataset.kind==='c.func').querySelector('a').click()");
  await expect("document.getElementById('observation')?.selectedOptions[0]?.textContent.includes('aarch64-linux-gnu')");
  await evaluate("document.getElementById('back').click()");
  await expect("document.getElementById('arch').value==='aarch64-linux-gnu' && !document.getElementById('browse').hidden");
  await evaluate("document.getElementById('reset').click()");
  await expect("document.getElementById('q').value==='' && document.querySelectorAll('#results li').length===48");
  assert.deepEqual([...remote].filter(url=>!online || new URL(url).origin!==origin),[]);
  assert.deepEqual(failures,[]);
  console.log(JSON.stringify({browser:(await command("Browser.getVersion")).product,historical:initial,combined,
    observations,network:online?"public HTTPS":"offline",httpRequests:remote.size,javascriptErrors:failures.length,
    tested:["pagination","alphabet","search","system/component/module/domain/edition on one observation",
            "FR/EN deep link","return to filtered results","example","withdrawal/replacement",
            "historical edition","unknown ID","literal markup","combined root","SQLite FR/EN","stable combined ID","Vulkan edition and errors","unified filtered search","architecture and observation","reset"]}));
} finally {
  if (browser.exitCode === null && !browser.signalCode) browser.kill("SIGTERM");
  await done;
  await rm(profile,{recursive:true,force:true,maxRetries:4,retryDelay:100});
}
